"""Conservative person-specific status patterns for exploratory follow-up."""
import re
import lineup as base

RULES = {
    'out': r'\b(?:wird\b.{0,130}?\b(?:fehlen|nicht (?:mehr )?zur verfugung stehen|nicht mehr zum einsatz kommen)|fallt\b.{0,50}?\baus)\b',
    'doubtful': r'\b(?:ist (?:noch )?fraglich|einsatz (?:ist |bleibt )?offen)\b',
    'return': r'\b(?:wieder (?:im |ins |mit dem )?(?:mannschafts)?training|wieder (?:mit)?trainiert)\b',
    'start_promise': r'\b(?:wird (?:morgen )?(?:von beginn an spielen|in der startelf stehen)|spielt (?:morgen )?von anfang an)\b',
}


def extract(example):
    text = example['row']['text']
    norm = base.normalize(text)
    mentions = sorted((item['start'], item['end'], player) for player, items in example['evidence'].items() for item in items)
    signals = []
    for index, (start, end, player) in enumerate(mentions):
        limit = min(len(text), end + 220)
        if index + 1 < len(mentions):
            limit = min(limit, mentions[index + 1][0])
        context = norm[start:limit]
        prefix = norm[max(0, start-70):start]
        if re.search(r'\b(?:dementier\w*|bestreit\w*|falls|wenn|ob|gegner|gestern|damals)\b', prefix):
            continue
        for status, pattern in RULES.items():
            match = re.search(pattern, context)
            if match is None:
                continue
            evidence = context[:match.end()]
            intervening = text[end:start+match.start()]
            other_name = re.search(r'\b[A-ZÄÖÜ][a-zäöüß]+\s+[A-ZÄÖÜ][a-zäöüß]+\b', intervening)
            tail = context[match.end():]
            punctuation = re.search(r'[.?!]', tail)
            question = punctuation is not None and punctuation.group() == '?'
            negated = re.search(r'\b(?:nicht (?:\w+ ){0,2}fehlen|fallt nicht\b.{0,30}?\baus)', evidence)
            if other_name or question or negated or '?' in evidence or re.search(r'\b(?:gestern|damals|letzte woche|gegner|behauptet)\b', evidence):
                continue
            signals.append(dict(player_id=player, status=status, start=start, end=start+match.end(), text=text[start:start+match.end()]))
    return signals

"""Chronological, candidate-level starting XI experiment. See the research plan."""
import os
os.environ['OMP_NUM_THREADS'] = '2'
os.environ['OPENBLAS_NUM_THREADS'] = '2'
os.environ['VECLIB_MAXIMUM_THREADS'] = '2'
import csv
import hashlib
import json
import pickle
import re
import resource
import subprocess
import sys
import time
import unicodedata
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data' / 'raw' / 'pk_startelf_datensatz.csv'
RUN = ROOT / 'runs' / 'main'
RUN.mkdir(exist_ok=True)
CURRENT = ROOT / 'runs' / 'current'
if not CURRENT.exists():
    CURRENT.symlink_to('main', target_is_directory=True)
SEED = 61
HISTORY = ['last_start', 'rate3', 'rate10', 'history_count', 'days_since_start']
TEXT = ['mentions', 'mentioned', 'out', 'doubtful', 'return', 'start_promise', 'question_only', 'speaker_unknown']
# Fixed conservative rules. Ambiguous speaker or temporal references abstain.
PATTERNS = {
    'out': r'\b(f[aä]llt (?:morgen |am \w+ )?aus|wird (?:morgen )?fehlen|steht (?:morgen )?nicht zur verf[uü]gung|kann (?:morgen )?nicht spielen)\b',
    'doubtful': r'\b(ist (?:noch )?fraglich|einsatz ist (?:noch )?offen|m[uü]ssen (?:wir )?abwarten)\b',
    'return': r'\b(wieder (?:im |ins |mit dem )?(?:mannschafts)?training|wieder (?:mit)?trainiert)\b',
    'start_promise': r'\b(wird (?:morgen )?(?:von beginn an spielen|in der startelf stehen)|spielt morgen von anfang an)\b',
}

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def save_json(path, value):
    target = RUN / path
    temporary = target.with_suffix(target.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(target)

def write_csv(path, records):
    if not records:
        return
    target = RUN / path
    temporary = target.with_suffix('.tmp')
    with temporary.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    temporary.replace(target)

def log(message):
    line = datetime.now(timezone.utc).isoformat() + ' ' + message
    print(line, flush=True)
    with (RUN / 'progress.log').open('a') as stream:
        stream.write(line + '\n')

def parts(value):
    return [item.strip() for item in value.split(';') if item.strip()]

def canonical(value):
    return re.sub(r'\.0$', '', value.strip())

def block(row):
    return sum(row['pk_datum'] >= cutoff for cutoff in ['2023-07-01', '2024-07-01', '2025-07-01'])

def load():
    with SOURCE.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for field in ['club_id', 'game_id']:
            row[field] = canonical(row[field])
        row['ids'] = [canonical(item) for item in parts(row['startelf_ids'])]
        row['key'] = row['club_id'] + '/' + (row['game_id'] or row['pk_datum'])
    return sorted(rows, key=lambda row: (row['pk_datum'], row['club_id']))

def normalize(text):
    # One output character per input character preserves offsets.
    return ''.join(''.join(c for c in unicodedata.normalize('NFD', x.lower()) if not unicodedata.combining(c)) or x for x in text)

def text_features(text, names):
    norm = normalize(text)
    surnames = Counter(normalize(name.split()[-1]) for name in names.values())
    features, evidence = {}, {}
    alias_owners = {}
    for player, name in names.items():
        alias_owners[normalize(name)] = player
        surname = normalize(name.split()[-1])
        if surnames[surname] == 1:
            alias_owners[surname] = player
    all_names = list(re.finditer(r'(?<!\w)(?:' + '|'.join(re.escape(a) for a in sorted(alias_owners, key=len, reverse=True)) + r')(?!\w)', norm))
    for player, name in names.items():
        full = normalize(name)
        aliases = [full]
        surname = full.split()[-1]
        if surnames[surname] == 1:
            aliases.append(surname)
        matches = list(re.finditer(r'(?<!\w)(?:' + '|'.join(re.escape(a) for a in sorted(set(aliases), key=len, reverse=True)) + r')(?!\w)', norm))
        values = [len(matches), int(bool(matches)), 0, 0, 0, 0, 0, int(bool(matches))]
        excerpts = []
        for match in matches:
            # Sentence-local evidence avoids attaching status across dialogue turns.
            left = max(norm.rfind('.', 0, match.start()), norm.rfind('?', 0, match.start()), norm.rfind('!', 0, match.start())) + 1
            endings = [p for char in '.?!' if (p := norm.find(char, match.end())) >= 0]
            right = min(endings) + 1 if endings else len(text)
            sentence = norm[left:right]
            words = list(re.finditer(r'\S+', norm))
            before = [w.start() for w in words if w.end() <= match.start()]
            after = [w.end() for w in words if w.start() >= match.end()]
            lo = max(left, before[-30] if len(before) >= 30 else 0)
            hi = min(right, after[29] if len(after) >= 30 else len(text))
            context = norm[lo:hi]
            # Explicit answer marker or direct first-person coach statement required.
            coach = bool(re.search(r'\b(ja|also|wir|ich)\b', context)) and '?' not in sentence
            future = bool(re.search(r'\b(morgen|nachste[ns]? spiel|samstag|sonntag|freitag|dienstag|mittwoch|donnerstag|montag)\b', context))
            signals = []
            mentioned_people = {alias_owners[m.group()] for m in all_names if lo <= m.start() < hi}
            denied = bool(re.search(r'\b(dementier\w*|bestreit\w*|stimmt nicht|nicht richtig|kein\w* ausfall)\b', context))
            # Conservative abstention for multiple people, questions or denial.
            if coach and future and mentioned_people == {player} and not denied:
                for offset, (status, pattern) in enumerate(PATTERNS.items(), 2):
                    if re.search(pattern, context):
                        values[offset] = 1
                        signals.append(status)
                values[7] = 0
            excerpts.append({'start': match.start(), 'end': match.end(), 'context_start': lo, 'context_end': hi, 'text': text[lo:hi], 'signals': signals})
        if matches:
            values[6] = int(all('?' in norm[max(0, e['context_start']):e['context_end']] for e in excerpts))
        features[player] = values
        evidence[player] = excerpts
    return features, evidence

def build(row, available, text_override=None):
    history = sorted([r for r in available if r['club_id'] == row['club_id'] and r['spieldatum'] < row['pk_datum'] and r['ids']], key=lambda r: r['spieldatum'])[-10:]
    if not history:
        return None
    names = {}
    for previous in history:
        names.update(zip(previous['ids'], parts(previous['startelf'])))
    pool = sorted(set().union(*(set(r['ids']) for r in history)), key=int)
    text, evidence = text_features(row['text'] if text_override is None else text_override, names)
    matrix = []
    for player in pool:
        last_date = next(r['spieldatum'] for r in reversed(history) if player in r['ids'])
        hist = [int(player in history[-1]['ids']), np.mean([player in r['ids'] for r in history[-3:]]), np.mean([player in r['ids'] for r in history]), len(history), (date.fromisoformat(row['pk_datum']) - date.fromisoformat(last_date)).days]
        matrix.append(hist + text[player])
    return {'row': row, 'pool': pool, 'x': np.array(matrix, dtype=float), 'last': history[-1]['ids'], 'history': [r['key'] for r in history], 'last_date': history[-1]['spieldatum'], 'evidence': evidence}

def dataset(rows, cutoff):
    examples = []
    for row in rows:
        if row['pk_datum'] < cutoff and row['spieldatum'] < cutoff and row['ids']:
            example = build(row, rows)
            if example:
                examples.append(example)
    return examples

def columns(variant):
    return {'B': list(range(5)), 'C': list(range(5, 13)), 'D': list(range(13)), 'D_mentions': list(range(7))}[variant]

def fit_models(examples):
    x = np.concatenate([e['x'] for e in examples])
    y = np.concatenate([[int(p in e['row']['ids']) for p in e['pool']] for e in examples])
    weights = np.concatenate([np.full(len(e['pool']), 1 / len(e['pool'])) for e in examples])
    weights /= weights.mean()
    models = {}
    for variant in ['B', 'C', 'D', 'D_mentions']:
        selected = columns(variant)
        continuous = [i for i, original in enumerate(selected) if original in [1, 2, 3, 4, 5]]
        values = x[:, selected].copy()
        scaler = StandardScaler().fit(values[:, continuous])
        values[:, continuous] = scaler.transform(values[:, continuous])
        model = LogisticRegression(C=1., solver='lbfgs', max_iter=1000).fit(values, y, sample_weight=weights)
        assert model.n_iter_[0] < 1000
        models[variant] = (scaler, model, continuous)
    return models

def predict(example, models):
    scores = {'A': np.array([float(p in example['last']) for p in example['pool']])}
    for variant, (scaler, model, continuous) in models.items():
        values = example['x'][:, columns(variant)].copy()
        values[:, continuous] = scaler.transform(values[:, continuous])
        scores[variant] = model.predict_proba(values)[:, 1]
    return scores

def prediction_records(example, scores, fold):
    records = []
    row = example['row']
    for variant, values in scores.items():
        order = sorted(range(len(values)), key=lambda i: (-values[i], int(example['pool'][i])))
        for rank, index in enumerate(order, 1):
            records.append({'key': row['key'], 'club': row['verein'], 'pk_date': row['pk_datum'], 'game_date': row['spieldatum'], 'fold': fold, 'variant': variant, 'player_id': example['pool'][index], 'score': float(values[index]), 'rank': rank, 'selected': rank <= 11, 'history': ';'.join(example['history']), 'last_history_date': example['last_date']})
    return records

def evaluate(records, rows):
    lookup = {row['key']: row for row in rows}
    groups = {}
    for record in records:
        groups.setdefault((record['key'], record['variant']), []).append(record)
    results = []
    for (key, variant), items in groups.items():
        target = set(lookup[key]['ids'])
        if not target:
            continue
        selected = {r['player_id'] for r in items if r['selected']}
        pool = {r['player_id'] for r in items}
        assert len(selected) == 11 and selected <= pool
        hits = len(selected & target)
        assert hits <= len(pool & target)
        results.append({'key': key, 'club': items[0]['club'], 'fold': items[0]['fold'], 'variant': variant, 'hits': hits, 'ceiling': len(pool & target), 'brier': np.mean([(r['score'] - int(r['player_id'] in target)) ** 2 for r in items])})
    return results

def summary(results):
    records = []
    for variant in sorted({r['variant'] for r in results}):
        subset = [r for r in results if r['variant'] == variant]
        records.append({'variant': variant, 'n': len(subset), 'mean_hits': float(np.mean([r['hits'] for r in subset])), 'at_least9': float(np.mean([r['hits'] >= 9 for r in subset])), 'exact11': float(np.mean([r['hits'] == 11 for r in subset])), 'brier': float(np.mean([r['brier'] for r in subset])), 'ceiling': float(np.mean([r['ceiling'] for r in subset]))})
    return records

def audit(rows):
    assert len(rows) == 245 and sum(bool(r['ids']) for r in rows) == 244
    assert len({r['game_id'] for r in rows if r['ids']}) == 239
    for row in rows:
        assert (date.fromisoformat(row['spieldatum']) - date.fromisoformat(row['pk_datum'])).days == int(row['tage_pk_bis_spiel'])
        if row['ids']:
            assert len(row['ids']) == len(set(row['ids'])) == 11
            assert all(len(parts(row[field])) == 11 for field in ['startelf', 'startelf_positionen', 'startelf_nummern'])
    manifests = [{'key': r['key'], 'club_id': r['club_id'], 'game_id': r['game_id'], 'pk_date': r['pk_datum'], 'game_date': r['spieldatum'], 'block': block(r), 'labelled': bool(r['ids'])} for r in rows]
    write_csv('splits.csv', manifests)
    checks = []
    for fold, expected in enumerate([(27, 223), (72, 591), (89, 691)]):
        examples = [build(r, rows) for r in rows if block(r) == fold]
        examples = [e for e in examples if e]
        actual = (len(examples), sum(len(set(e['last']) & set(e['row']['ids'])) for e in examples))
        assert actual == expected, (actual, expected)
        checks.append({'block': fold, 'n': actual[0], 'hits': actual[1]})
    test = next(r for r in rows if r['game_id'] == '3839132' and r['club_id'] == '16')
    example = build(test, rows)
    assert len(example['pool']) == 11 and len(set(example['last']) & set(test['ids'])) == 7
    split_checks = []
    for cutoff in ['2023-07-01', '2024-07-01', '2025-07-01']:
        train = [r for r in rows if r['pk_datum'] < cutoff]
        future = [r for r in rows if r['pk_datum'] >= cutoff]
        assert max(r['spieldatum'] for r in train) < min(r['pk_datum'] for r in future)
        assert not ({r['game_id'] for r in train} & {r['game_id'] for r in future if r['game_id']})
        split_checks.append({'cutoff': cutoff, 'train': len(train), 'last_train_game': max(r['spieldatum'] for r in train), 'first_validation_pk': min(r['pk_datum'] for r in future)})
    save_json('audit.json', {'source_hash': digest(SOURCE), 'checks': checks, 'split_checks': split_checks, 'duplicate_texts': 245-len({r['text'] for r in rows}), 'missing_sources': sum(not r['quelle'] for r in rows)})
    rng = np.random.default_rng(SEED)
    sample = []
    for club in sorted({r['verein'] for r in rows}):
        candidates = [r for r in rows if r['verein'] == club and block(r) in [1, 2] and build(r, rows)]
        held = list(rng.choice(len(candidates), 4, replace=False))
        held_keys = {candidates[i]['key'] for i in held}
        remaining = [r for r in rows if r['verein'] == club and block(r) < 3 and r['key'] not in held_keys]
        for role, selected in [('pruefung', [candidates[i] for i in held]), ('entwicklung', [remaining[i] for i in rng.choice(len(remaining), 4, replace=False)])]:
            sample.extend({'key': r['key'], 'role': role, 'club': club, 'text': r['text'], 'annotation': ''} for r in selected)
    write_csv('annotation_sample.csv', sample)
    log('Audit complete; reference values confirmed')

def pilot(rows):
    start = time.monotonic()
    models = fit_models(dataset(rows, '2023-07-01'))
    examples = [build(r, rows) for r in rows if block(r) == 1]
    examples = [e for e in examples if e][:5]
    for e in examples:
        safe = {k: v for k, v in e['row'].items() if k in ['key', 'club_id', 'game_id', 'verein', 'trainer', 'text', 'pk_datum', 'spieldatum']}
        alternatives = [build(safe, rows), build(safe, [r for r in rows if r['spieldatum'] < safe['pk_datum']])]
        for other in alternatives:
            assert e['pool'] == other['pool'] and np.array_equal(e['x'], other['x'])
            for variant, score in predict(e, models).items():
                assert np.allclose(score, predict(other, models)[variant], atol=1e-12)
    result = {'seconds': time.monotonic()-start, 'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'n_pilot': 5, 'leak_checks': 'passed', 'python': sys.version, 'sklearn': sklearn.__version__}
    save_json('pilot.json', result)
    log('Pilot complete; both leakage checks passed')

def develop(rows):
    predictions = []
    for fold, cutoff in [(1, '2023-07-01'), (2, '2024-07-01')]:
        models = fit_models(dataset(rows, cutoff))
        for row in rows:
            if block(row) != fold:
                continue
            example = build(row, rows)
            if not example:
                continue
            scores = predict(example, models)
            prior = [r for r in rows if r['trainer'] == row['trainer'] and r['pk_datum'] < row['pk_datum']]
            if prior:
                shifted = build(row, rows, prior[-1]['text'])
                scores['D_previous_text'] = predict(shifted, models)['D']
            predictions.extend(prediction_records(example, scores, fold))
        log(f'Validation {fold} complete')
    write_csv('dev_predictions.csv', predictions)
    results = evaluate(predictions, rows)
    metrics = []
    for fold in [1, 2]:
        for club in sorted({r['club'] for r in results if r['fold'] == fold}):
            metrics.extend(dict(fold=fold, club=club, **r) for r in summary([r for r in results if r['fold'] == fold and r['club'] == club]))
    write_csv('dev_metrics.csv', metrics)

def freeze(rows):
    if (RUN / 'freeze.json').exists():
        raise RuntimeError('Freeze already exists. Use the existing frozen state.')
    for file in ['audit.json', 'pilot.json', 'dev_metrics.csv', 'encoder_decision.json']:
        assert (RUN / file).exists(), file
    models = fit_models(dataset(rows, '2025-07-01'))
    (RUN / 'models.pkl').write_bytes(pickle.dumps(models))
    save_json('freeze.json', {'created_utc': datetime.now(timezone.utc).isoformat(), 'source_hash': digest(SOURCE), 'code_hash': digest(__file__), 'models_hash': digest(RUN / 'models.pkl'), 'splits_hash': digest(RUN / 'splits.csv'), 'seed': SEED, 'primary': 'D-B', 'blocks': [2, 4, 6], 'bootstrap_n': 5000, 'practical_threshold': 0.5, 'rules': PATTERNS, 'history_features': HISTORY, 'text_features': TEXT, 'exclusions': [], 'human_annotation': 'pending', 'speaker_extraction': 'conservative heuristic, unvalidated', 'software': {'python': sys.version, 'numpy': np.__version__, 'sklearn': sklearn.__version__}})
    log('Models and protocol frozen')

def final(rows):
    frozen = json.loads((RUN / 'freeze.json').read_text())
    assert frozen['source_hash'] == digest(SOURCE)
    if frozen['code_hash'] != digest(__file__):
        # Reorganized code may replay a completed historical run, but cannot add
        # predictions to an incomplete run frozen with another source version.
        import zipfile
        with zipfile.ZipFile(ROOT / 'docs/provenance/historical_sources.zip') as archive:
            archived = archive.read('runs/main/source/startelf.py')
        assert hashlib.sha256(archived).hexdigest() == frozen['code_hash']
        checkpoint_records = json.loads((RUN / 'final_checkpoint.json').read_text())
        expected = {r['key'] for r in rows if block(r) == 3}
        assert {r['key'] for r in checkpoint_records} == expected, 'Changed source cannot extend an incomplete historical run; create a separate experiment.'
    assert frozen['models_hash'] == digest(RUN / 'models.pkl')
    models = pickle.loads((RUN / 'models.pkl').read_bytes())
    checkpoint = RUN / 'final_checkpoint.json'
    records = json.loads(checkpoint.read_text()) if checkpoint.exists() else []
    done = {r['key'] for r in records}
    for row in rows:
        if block(row) != 3 or row['key'] in done:
            continue
        available = [r for r in rows if r['spieldatum'] < row['pk_datum']]
        example = build(row, available)
        assert example
        records.extend(prediction_records(example, predict(example, models), 3))
        save_json('final_checkpoint.json', records)
        log('Prediction saved ' + row['key'])
    write_csv('final_predictions.csv', records)
    save_json('complete.json', {'prediction_hash': digest(RUN / 'final_predictions.csv'), 'games': len({r['key'] for r in records}), 'freeze_hash': digest(RUN / 'freeze.json')})

def report(rows):
    assert (RUN / 'complete.json').exists()
    predictions = json.loads((RUN / 'final_checkpoint.json').read_text())
    results = evaluate(predictions, rows)
    write_csv('per_game.csv', results)
    metrics = summary(results)
    write_csv('metrics.csv', metrics)
    pairs = {variant: {r['key']: r['hits'] for r in results if r['variant'] == variant} for variant in ['A', 'B', 'D']}
    keys = list(pairs['D'])
    for key in keys:
        selected = {}
        for variant in ['A', 'B', 'D']:
            selected[variant] = {r['player_id'] for r in predictions if r['key'] == key and r['variant'] == variant and r['selected']}
        target = set(next(r['ids'] for r in rows if r['key'] == key))
        for baseline in ['A', 'B']:
            gained = len((selected['D'] - selected[baseline]) & target)
            lost = len((selected[baseline] - selected['D']) & target)
            assert gained - lost == pairs['D'][key] - pairs[baseline][key]
    delta = np.array([pairs['D'][k] - pairs['B'][k] for k in keys])
    intervals = {}
    for length in [2, 4, 6]:
        rng = np.random.default_rng(SEED)
        starts = rng.integers(0, len(delta)-length+1, size=(5000, int(np.ceil(len(delta)/length))))
        indices = (starts[:, :, None] + np.arange(length)).reshape(5000, -1)[:, :len(delta)]
        intervals[str(length)] = np.quantile(delta[indices].mean(axis=1), [.025, .975]).tolist()
    statistics = {'mean_D_minus_B': float(delta.mean()), 'intervals': intervals, 'wins': int(sum(delta>0)), 'ties': int(sum(delta==0)), 'losses': int(sum(delta<0)), 'mean_D_minus_A': float(np.mean([pairs['D'][k]-pairs['A'][k] for k in keys]))}
    save_json('comparison.json', statistics)
    calibration = []
    labels = {r['key']: set(r['ids']) for r in rows}
    for variant in ['B', 'C', 'D']:
        for low in np.arange(0., 1., .1):
            selected = [r for r in predictions if r['variant'] == variant and labels[r['key']] and low <= r['score'] < low+.1]
            if selected:
                calibration.append({'variant': variant, 'lower': low, 'n': len(selected), 'mean_score': np.mean([r['score'] for r in selected]), 'start_frequency': np.mean([r['player_id'] in labels[r['key']] for r in selected])})
    write_csv('calibration.csv', calibration)
    # Standalone SVG uses aggregated calibration data only.
    colors = {'B': '#2864b4', 'C': '#b45b28', 'D': '#248249'}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="700" height="550" viewBox="0 0 700 550"><rect width="700" height="550" fill="white"/><text x="50" y="30" font-size="20">Calibration on the Bayern test</text><path d="M60 60 V460 H460 M60 460 L460 60" stroke="gray" fill="none"/>']
    for variant, color in colors.items():
        points = []
        for item in calibration:
            if item['variant'] == variant:
                x, y = 60+400*item['mean_score'], 460-400*item['start_frequency']
                points.append(f'{x},{y}')
                svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/><text x="{x+5}" y="{y-5}" font-size="10">{item["n"]}</text>')
        svg.append(f'<polyline points="{" ".join(points)}" stroke="{color}" fill="none"/><text x="510" y="{90+30*list(colors).index(variant)}" fill="{color}">{variant}</text>')
    svg.append('<text x="100" y="510">Mean starting probability (0 to 1)</text><text x="20" y="50">Observed starting frequency</text></svg>')
    (RUN / 'calibration.svg').write_text(''.join(svg))
    lines = ['# Starting-XI prediction: Bayern 2025/26', '', '| Variant | Appearances | Correct / 11 | At least 9 | Exact XI | Brier |', '|---|---:|---:|---:|---:|---:|']
    for m in metrics:
        lines.append(f'| {m["variant"]} | {m["n"]} | {m["mean_hits"]:.3f} | {m["at_least9"]:.1%} | {m["exact11"]:.1%} | {m["brier"]:.4f} |')
    lo, hi = intervals['4']
    lines += ['', f'D minus B is {delta.mean():.3f} correct starters per appearance. The approximate 95% block-bootstrap interval is {lo:.3f} to {hi:.3f}. D improves {sum(delta>0)} appearances, ties {sum(delta==0)} and worsens {sum(delta<0)}. Mean candidate ceiling: {metrics[0]["ceiling"]:.3f} of eleven.', '',
              'Block lengths two/six and comparison with A are in comparison.json. Calibration counts are in calibration.csv and calibration.svg. final_predictions.csv also includes the unlabelled example.', '',
              '**Extraction limitation:** all four original status features are zero in all time blocks (status_coverage.json). This comparison mainly measures mentions and simple speaker heuristics. It does not settle the potential value of reliably interpreted availability statements.', '',
              'Speaker attribution is a conservative unvalidated punctuation/answer-marker heuristic. Human annotations, speaker comparison, span F1 and agreement remain pending. Stuttgart sources and publication timestamps are incomplete. No manual exclusions were made.', '',
              'The optional encoder E was unavailable before this test and was omitted. The main study comprises A-D and exploratory D_mentions; previous-conference controls are in development predictions. This test covers selected Bayern appearances and one coach per club.', '',
              '## Examples of rank changes', '']
    groups = {}
    for r in predictions:
        groups.setdefault((r['key'], r['variant']), {})[r['player_id']] = r
    for wanted in [True, False]:
        found = False
        for key in keys:
            b, d = groups[key, 'B'], groups[key, 'D']
            row = next(r for r in rows if r['key'] == key)
            for player in d:
                if d[player]['rank'] <= 11 < b[player]['rank'] and (player in labels[key]) == wanted:
                    example = build(row, [r for r in rows if r['spieldatum'] < row['pk_datum']])
                    evidence = example['evidence'][player]
                    if evidence:
                        lines.append(f'- {"Helpful" if wanted else "Misleading"} inclusion on {row["pk_datum"]}, ID {player}, rank B {b[player]["rank"]} → D {d[player]["rank"]}, actual start {wanted}. Original German excerpt: “{evidence[0]["text"][:500]}”. All model features contribute to the rank change; causation cannot be attributed to this excerpt alone.')
                        found = True
                        break
            if found:
                break
        if not found:
            lines.append(f'- No inclusion relative to B with a matched textual mention and actual start={wanted} was found.')
    lines += ['', 'These are observed retrospective results. Additional text value is represented by paired D minus B and its interval. Other clubs/seasons and coach-answer-specific claims require additional data and human speaker annotation. See the [study report](../../docs/STUDY_REPORT.md) for combined methods and limitations.']
    (RUN / 'report.md').write_text('\n'.join(lines), encoding='utf-8')
    log('Report and evaluation complete')

def main():
    action = sys.argv[1]
    (RUN / 'worker.pid').write_text(str(os.getpid()))
    rows = load()
    save_json('resources_start.json', {'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'swap': subprocess.run(['sysctl', 'vm.swapusage'], capture_output=True, text=True).stdout})
    with threadpool_limits(limits=2):
        if action == 'audit': audit(rows)
        elif action == 'pilot': pilot(rows)
        elif action == 'develop': develop(rows)
        elif action == 'encoder-pilot':
            import importlib.util
            available = importlib.util.find_spec('sentence_transformers') is not None
            cached = list((Path.home() / '.cache/huggingface/hub').glob('models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2/snapshots/*'))
            save_json('encoder_decision.json', {'include': False, 'package_available': available, 'model_cached': bool(cached), 'reason': 'Availability checked. Planned encoder and library unavailable locally. Optional download/resource pilot omitted; main A-D study executed.'})
            log('E omitted; decision recorded before final test')
        elif action == 'freeze': freeze(rows)
        elif action in ['final', 'resume']: final(rows)
        elif action == 'report': report(rows)
        else: raise ValueError(action)
    save_json(action + '_resources.json', {'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'swap': subprocess.run(['sysctl', 'vm.swapusage'], capture_output=True, text=True).stdout})

if __name__ == '__main__':
    main()

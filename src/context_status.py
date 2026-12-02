"""Exploratory candidate-context classification over five development PKs."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import time

import lineup
from context_pilot import SOURCE_RUN, digest, read_records

INSTRUCTION = '''Classify only the stated availability of {name}. Return one label.
Examples: "X wird fehlen" -> out. "X wird nicht fehlen" -> none.
"Wird X fehlen? Das wissen wir noch nicht" -> doubtful.
"X ist wieder im Training" -> return.
"X wird von Beginn an spielen" -> start_promise.
Apply negation carefully. Classify the named player only.\nA confirmed absence for several weeks is out even when the diagnosis or exact\nduration is uncertain. Uncertain injury duration does not make the absence doubtful.
Passage: {text}
Label:'''
KEYS = ['16/3839276', '16/4096084', '27/4373628', '79/4095974', '79/4373494']
LABELS = {'out', 'none', 'doubtful', 'return', 'start_promise'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    args.run_dir.mkdir(parents=True, exist_ok=True)
    with (args.run_dir / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        execute(args)


def execute(args):
    rows = lineup.load()
    lookup = {r['key']: r for r in rows}
    tasks = []
    for key in KEYS:
        row = lookup[key]
        example = lineup.build(row, rows)
        names = {}
        for history_key in example['history']:
            old = lookup[history_key]
            names.update(zip(old['ids'], lineup.parts(old['startelf'])))
        for player, mentions in example['evidence'].items():
            for mention in mentions:
                begin = mention['start']
                following = [m['start'] for other, items in example['evidence'].items() for m in items if other != player and m['start'] > mention['start']]
                end = min([len(row['text']), mention['end'] + 300] + following)
                tasks.append(dict(key=key, player_id=player, name=names[player], mention_start=mention['start'], begin=begin, end=end, text=row['text'][begin:end]))
    config = dict(code_sha256=digest(__file__), data_sha256=digest(lineup.SOURCE), instruction=INSTRUCTION, max_tokens=20, temperature=0, context_before=0, context_after=300, stop_at_next_player=True, model_sha256=digest(SOURCE_RUN / 'model/model.safetensors'), tokenizer_sha256=digest(SOURCE_RUN / 'model/tokenizer.json'), tasks=tasks)
    manifest = args.run_dir / 'manifest.json'
    if manifest.exists():
        if not args.resume or json.loads(manifest.read_text()) != config:
            raise ValueError('Existing run or configuration conflict')
    else:
        manifest.write_text(json.dumps(config, ensure_ascii=False, indent=2))
    records_path = args.run_dir / 'attempts.jsonl'
    records = read_records(records_path)
    completed = {(r['key'], r['player_id'], r['mention_start']) for r in records}
    pending = [t for t in tasks if (t['key'], t['player_id'], t['mention_start']) not in completed]
    if pending:
        from mlx_lm import load, generate
        from mlx_lm.sample_utils import make_sampler
        model, tokenizer = load(str(SOURCE_RUN / 'model'))
        for task in pending:
            question = INSTRUCTION.format(name=task['name'], text=task['text'])
            prompt = '<|im_start|>user\n' + question + '<|im_end|>\n<|im_start|>assistant\n'
            started = time.monotonic()
            raw = generate(model, tokenizer, prompt=prompt, max_tokens=20, sampler=make_sampler(temp=0), verbose=False)
            label = raw.strip().removesuffix('.')
            record = {**task, 'raw': raw, 'label': label if label in LABELS else None, 'seconds': round(time.monotonic() - started, 3), 'speaker': 'unknown', 'next_game': 'unknown'}
            with records_path.open('a') as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            records.append(record)
            print(task['key'], task['name'], repr(raw), flush=True)
    summary = dict(tasks=len(tasks), processed=len(records), invalid=sum(r['label'] is None for r in records), labels={label: sum(r['label'] == label for r in records) for label in sorted(LABELS)}, seconds=round(sum(r['seconds'] for r in records), 3), scope='all detected historical-pool name mentions in five full development PKs; limited local contexts', model_calls_this_invocation=len(pending))
    (args.run_dir / 'audit.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()

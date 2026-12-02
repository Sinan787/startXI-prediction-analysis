"""Resumable local extraction pilot with immutable run configuration."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import time

import lineup

ROOT = lineup.ROOT
SOURCE_RUN = ROOT / 'runs/context_model/pilot'
SYSTEM = '''Extrahiere ausschließlich ausdrücklich genannte Einsatzhinweise für Fußballspieler.
Antworte nur mit einer JSON-Liste. Jeder Eintrag enthält player_id, status, speaker,
next_game, evidence. Status: out, doubtful, return, start_promise.
Sprecher: trainer, reporter, unknown. next_game: yes, no, unknown.
Verwende ausschließlich IDs aus der Kandidatenliste. evidence ist ein kurzes,
wörtliches, zusammenhängendes Zitat aus Text, möglichst unter 180 Zeichen.
Fragen bestätigen keinen Ausfall. Trainingsrückkehr verspricht keinen Start.
Bei unsicherem Sprecher oder Zeitbezug verwende unknown. Bei keiner eindeutigen
Aussage antworte []. Gib kein Markdown und keine erfundenen Aussagen aus.
Erfasse auch mehrwöchige Ausfälle und Ausfälle, die durch Pronomen fortgeführt werden.
Ein Ausfall muss nicht ausdrücklich die Wörter nächstes Spiel enthalten.
Synthetisches Beispiel mit frei erfundener Person:
Kandidaten: {"900001":"Max Beispiel"}
Text: Max Beispiel wird uns mehrere Wochen nicht zur Verfügung stehen.
Antwort: [{"player_id":"900001","status":"out","speaker":"unknown","next_game":"yes","evidence":"Max Beispiel wird uns mehrere Wochen nicht zur Verfügung stehen."}]
Prüfe nun den folgenden tatsächlichen Text ebenso sorgfältig. Wörtliche Belege
müssen exakt übernommen werden, einschließlich fehlerhafter Transkription.'''


def build_prompt(user):
    # Qwen ChatML separators must contain real newlines. The local templates
    # emit literal backslash-n sequences, so construct the three roles explicitly.
    return f"<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def validate(raw, text, begin, end, pool):
    try:
        parsed = json.loads(raw.strip())
    except ValueError as exc:
        return [], [{'reason': 'json', 'detail': str(exc)}]
    if not isinstance(parsed, list):
        return [], [{'reason': 'root_not_list'}]
    valid, rejected = [], []
    for item in parsed:
        reason = None
        if not isinstance(item, dict):
            reason = 'item_not_object'
        elif item.get('player_id') not in pool:
            reason = 'player_id'
        elif item.get('status') not in {'out', 'doubtful', 'return', 'start_promise'}:
            reason = 'status'
        elif item.get('speaker') not in {'trainer', 'reporter', 'unknown'}:
            reason = 'speaker'
        elif item.get('next_game') not in {'yes', 'no', 'unknown'}:
            reason = 'next_game'
        else:
            evidence = item.get('evidence')
            excerpt = text[begin:end]
            if not isinstance(evidence, str) or not evidence or excerpt.count(evidence) != 1:
                reason = 'evidence_missing_or_ambiguous'
            else:
                position = begin + excerpt.index(evidence)
                if ('evidence_start' in item and item['evidence_start'] != position) or ('evidence_end' in item and item['evidence_end'] != position + len(evidence)):
                    reason = 'offsets'
                else:
                    valid.append({**item, 'evidence_start': position, 'evidence_end': position + len(evidence)})
        if reason:
            rejected.append({'reason': reason, 'item': item})
    return valid, rejected


def read_records(path):
    if not path.exists():
        return []
    data = path.read_bytes()
    lines = data.splitlines(keepends=True)
    records, offset = [], 0
    for index, line in enumerate(lines):
        try:
            record = json.loads(line)
        except ValueError:
            if index != len(lines) - 1 or line.endswith(b'\n'):
                raise ValueError('Corrupt committed log record')
            path.with_suffix('.interrupted').write_bytes(line)
            with path.open('r+b') as stream:
                stream.truncate(offset)
            break
        records.append(record)
        offset += len(line)
    if records and path.read_bytes() and not path.read_bytes().endswith(b'\n'):
        with path.open('ab') as stream:
            stream.write(b'\n')
    return records


def run(args):
    rows = lineup.load()
    by_key = {r['key']: r for r in rows}
    windows = [json.loads(line) for line in (SOURCE_RUN / 'pilot_v2.jsonl').read_text().splitlines()]
    model_dir = SOURCE_RUN / ('model' if args.backend == 'mlx' else 'cpu_model')
    config = {
        'backend': args.backend, 'system': SYSTEM, 'max_tokens': args.max_tokens,
        'max_attempts': 2, 'threads': 2, 'temperature': 0,
        'data_sha256': digest(lineup.SOURCE), 'code_sha256': digest(__file__),
        'models': {p.name: digest(p) for p in sorted(model_dir.glob('*.safetensors'))},
        'tokenizer_sha256': digest(model_dir / 'tokenizer.json'),
        'revision': (model_dir / '.cache/huggingface/download/config.json.metadata').read_text().splitlines()[0],
        'packages': {p: importlib.metadata.version(p) for p in ['transformers', 'torch', 'mlx-lm', 'mlx']},
        'windows': [{k: w[k] for k in ['key', 'kind', 'window_start', 'window_length']} for w in windows],
    }
    args.run_dir.mkdir(parents=True, exist_ok=True)
    manifest = args.run_dir / 'manifest.json'
    if manifest.exists():
        if not args.resume:
            raise ValueError('Existing run requires --resume')
        if json.loads(manifest.read_text()) != config:
            raise ValueError('Configuration conflict; choose a new run directory')
    else:
        manifest.write_text(json.dumps(config, ensure_ascii=False, indent=2))
    records = read_records(args.run_dir / 'attempts.jsonl')
    pending = []
    for window in windows:
        previous = [r for r in records if r['key'] == window['key'] and r['kind'] == window['kind']]
        if not any(r['success'] for r in previous) and len(previous) < config['max_attempts']:
            pending.append((window, len(previous)))
    if not pending:
        print('No pending windows; 0 model calls', flush=True)
        return
    if args.backend == 'mlx':
        from mlx_lm import load, stream_generate
        from mlx_lm.sample_utils import make_sampler
        model, tokenizer = load(str(model_dir))
    else:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM
        torch.set_num_threads(2)
        tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(model_dir, local_files_only=True, dtype=torch.float32).eval()
    calls = 0
    for window, attempt_count in pending:
        row = by_key[window['key']]
        example = lineup.build(row, rows)
        names = {}
        for key in example['history']:
            old = by_key[key]
            names.update(zip(old['ids'], lineup.parts(old['startelf'])))
        begin = window['window_start']
        end = begin + window['window_length']
        for attempt in range(attempt_count, config['max_attempts']):
            # A larger second budget preserves exactly the original text coverage.
            budget = args.max_tokens * (attempt + 1)
            user = 'Kandidaten: ' + json.dumps(names, ensure_ascii=False) + '\nText:\n' + row['text'][begin:end]
            prompt = build_prompt(user)
            started = time.monotonic()
            if args.backend == 'mlx':
                responses = list(stream_generate(model, tokenizer, prompt, max_tokens=budget, sampler=make_sampler(temp=0)))
                raw = ''.join(r.text for r in responses)
                last = responses[-1]
                tokens, prompt_tokens, finish = last.generation_tokens, last.prompt_tokens, last.finish_reason
            else:
                encoded = tokenizer(prompt, return_tensors='pt')
                with torch.inference_mode():
                    output = model.generate(**encoded, max_new_tokens=budget, do_sample=False, pad_token_id=tokenizer.eos_token_id)
                generated = output[0, encoded['input_ids'].shape[1]:]
                raw = tokenizer.decode(generated, skip_special_tokens=True)
                tokens, prompt_tokens = len(generated), encoded['input_ids'].shape[1]
                finish = 'stop' if generated[-1].item() == tokenizer.eos_token_id else 'length'
            valid, rejected = validate(raw, row['text'], begin, end, example['pool'])
            success = not rejected and finish != 'length'
            record = {**config['windows'][windows.index(window)], 'attempt': attempt + 1, 'raw': raw, 'valid': valid, 'rejected': rejected, 'success': success, 'finish_reason': finish, 'generated_tokens': tokens, 'prompt_tokens': prompt_tokens, 'budget': budget, 'seconds': round(time.monotonic() - started, 3), 'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
            with (args.run_dir / 'attempts.jsonl').open('a') as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            print(window['key'], window['kind'], 'attempt', attempt + 1, 'success', success, 'signals', len(valid), 'errors', len(rejected), flush=True)
            calls += 1
            if args.stop_after and calls >= args.stop_after:
                return
            if success:
                break


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--backend', choices=['cpu', 'mlx'], default='cpu')
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--max-tokens', type=int, default=1024)
    parser.add_argument('--stop-after', type=int, default=0)
    args = parser.parse_args()
    if args.max_tokens < 1:
        parser.error('--max-tokens must be positive')
    # One process owns a run, including manifest creation and log recovery.
    import fcntl
    args.run_dir.mkdir(parents=True, exist_ok=True)
    with (args.run_dir / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args)


if __name__ == '__main__':
    main()

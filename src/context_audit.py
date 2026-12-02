"""Summarize a repaired pilot without assuming human reference labels."""
import argparse
import json
from pathlib import Path


def audit(root):
    manifest = json.loads((root / 'manifest.json').read_text())
    records = [json.loads(line) for line in (root / 'attempts.jsonl').read_text().splitlines()]
    detail = []
    for window in manifest['windows']:
        attempts = [r for r in records if r['key'] == window['key'] and r['kind'] == window['kind']]
        success = next((r for r in attempts if r['success']), None)
        detail.append({**window, 'attempts': len(attempts), 'first_success': bool(attempts and attempts[0]['success']), 'success': success is not None, 'empty': success is not None and not success['valid'], 'signals': success['valid'] if success else []})
    unique = {(w['key'], s['player_id'], s['status'], s['evidence_start'], s['evidence_end']) for w in detail for s in w['signals']}
    result = {'backend': manifest['backend'], 'windows': len(detail), 'first_success': sum(w['first_success'] for w in detail), 'success': sum(w['success'] for w in detail), 'open_windows': sum(not w['success'] for w in detail), 'empty_windows': sum(w['empty'] for w in detail), 'unique_signals': len(unique), 'rejected_items': sum(len(r['rejected']) for r in records), 'model_calls': len(records), 'seconds': round(sum(r['seconds'] for r in records), 3), 'peak_rss_bytes': max((r['peak_rss_bytes'] for r in records), default=0), 'scope': 'seven development excerpts; human reference pending', 'detail': detail}
    (root / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'detail'}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-dir', type=Path, required=True)
    audit(parser.parse_args().run_dir)

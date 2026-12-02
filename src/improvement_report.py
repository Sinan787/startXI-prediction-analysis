"""Generate an English report from saved exploratory predictions and metrics."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'runs' / 'improvements'


def main():
    games = list(csv.DictReader((OUT / 'games.csv').open()))
    metrics = json.loads((OUT / 'metrics.json').read_text())
    signals = list(csv.DictReader((OUT / 'signals.csv').open()))
    pilot = json.loads((OUT / 'encoder_pilot.json').read_text())
    predictions = list(csv.DictReader((OUT / 'predictions.csv').open()))
    groups = defaultdict(list)
    for row in predictions:
        groups[row['key'], row['variant']].append(row)
    lines = [
        '# Exploratory availability, recency and sentence-encoder experiments', '',
        'These comparisons reuse 72 and 89 known development appearances. They do not predict the later Bayern 2025/26 test anew. B averages 8.230 correct starters of eleven. Independent human reference annotation and confirmation remain pending.', '',
        '| Variant | 2023/24 | 2024/25 | Overall | Paired difference | Approximate 95% interval |',
        '|---|---:|---:|---:|---:|---|',
    ]
    for name in ['B_status', 'B_recent', 'TFIDF', 'Encoder', 'Encoder_permuted']:
        result = metrics[name]
        lo, hi = result['interval']
        lines.append(f'| {name} | {result["fold_means"][0]:.3f} | {result["fold_means"][1]:.3f} | {result["mean"]:.3f} | {result["delta"]:+.3f} | {lo:+.3f} to {hi:+.3f} |')
    lines += ['',
        'B_status moves automatically flagged absentees behind other candidates while preserving their stored B order. B_recent weights training games with a 180-day half-life. TFIDF uses word contexts; Encoder replaces those vectors with frozen 384-dimensional multilingual sentence embeddings. Both use the same thirteen numerical features and logistic classifier.', '',
        'Encoder_permuted shuffles vectors between mentioned players within each conference. Its paired reference is Encoder on the same 118 eligible appearances; other differences use B on all 161. Do not compare the permuted mean directly with the full-sample Encoder mean.', '',
        'Intervals use 5,000 samples of four consecutive observed match dates within each window, seed 61, preserving same-date appearances. These are exploratory reused-data comparisons without multiplicity correction.', '',
        '## Effect of absence demotion', '',
    ]
    for held in [False, True]:
        subset = [row for row in games if (row['held_annotation'] == 'True') == held]
        delta = [int(row['B_status']) - int(row['B']) for row in subset]
        affected = 0
        for row in subset:
            selected = [{p['player_id'] for p in groups[row['key'], variant] if p['selected'] == 'True'} for variant in ['B', 'B_status']]
            affected += selected[0] != selected[1]
        label = 'Reserved twelve extraction-test conferences' if held else 'Other development appearances'
        lines.append(f'- {label}: {len(subset)} predictions, {affected} changed XIs, {sum(delta):+d} total hits; better/tied/worse {sum(d > 0 for d in delta)}/{sum(d == 0 for d in delta)}/{sum(d < 0 for d in delta)}.')
    lines += ['',
        f'The extractor saved {len(signals)} hypotheses in {len({s["key"] for s in signals})} conferences: {dict(Counter(s["status"] for s in signals))}. These are machine hypotheses, not human-confirmed labels. Precision and recall remain unknown.', '',
        'Known multi-week absences for Meunier and Ryerson were recovered. Meunier is in the initial training period; the December 2023 Ryerson example was used retrospectively for rule development within the first evaluation window. Both windows have already been analyzed repeatedly, so results remain exploratory.', '',
        'Observed person-confusion cases included Nübel/Seimen and Vagnoman/Massimo. A rule abstains when another capitalized full name intervenes. Targeted checks cover confirmed absence, question, negation, past reference, training return, opponent reference and another person; unpunctuated transcripts remain difficult.', '',
        '## Interpretation and resources', '',
        'Recency weighting and TF-IDF each gain four total starting slots over B; their intervals include zero. The sentence encoder loses twelve. No variant reaches the practical target of +0.5 correct starters per appearance. Effective weighted training sizes are approximately 24.90 and 76.89 versus 27 and 99 available appearances.', '',
        f'The supplementary encoder timing pilot used five conferences and {pilot["documents"]} contexts, CPU batch size four and two threads: {pilot["seconds"]:.2f} seconds, {pilot["peak_rss"] / 1024**3:.2f} GiB peak process RSS. Revision: `{pilot["revision"]}`. It was timed after full encoding; initial encoding reached about 0.93 GiB. System-wide peaks were not measured.', '',
        '## Probability quality', '', '| Variant | Mean Brier score |', '|---|---:|',
    ]
    for name in ['B', 'B_recent', 'TFIDF', 'Encoder', 'Encoder_permuted']:
        mean = sum(float(row[name + '_brier']) for row in games) / len(games)
        lines.append(f'| {name} | {mean:.4f} |')
    lines += ['',
        'B_status shifts ranking scores rather than calibrated probabilities, so its Brier score is not interpreted. The permuted Brier above uses all 161 appearances; its paired hit comparison uses 118 eligible appearances.', '',
        '## Reproduction and annotation', '',
        'Run `.venv/bin/python src/improvements.py` from the project root to recompute outputs, then `.venv/bin/python src/improvement_report.py` to regenerate this report. Embeddings are reused after document-hash/shape checks. `protocol.json` records source/code hashes, and `embedding_manifest.json` binds documents and vectors. Historical package versions are in this folder’s requirements.txt.', '',
        'Shared original texts are under `texts/`. Separate human sheets are under `person1/` and `person2/`; both are still unlabelled. See [annotation instructions](ANNOTATION.md). Extraction metrics, human agreement and the human-checked ranking comparison remain pending.',
    ]
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()

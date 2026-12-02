"""Exploratory model comparisons restricted to earlier development windows."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import lineup as base
import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits


OUT = base.ROOT / 'runs' / 'followup'


def contexts(example):
    documents = []
    for player in example['pool']:
        windows = []
        for item in example['evidence'][player]:
            start = item['start'] - item['context_start']
            end = item['end'] - item['context_start']
            window = item['text']
            windows.append(window[:start] + ' zielspieler ' + window[end:])
        documents.append(' '.join(windows))
    return documents


def features(examples):
    x = np.concatenate([e['x'] for e in examples])
    y = np.concatenate([[p in e['row']['ids'] for p in e['pool']] for e in examples])
    weights = np.concatenate([np.full(len(e['pool']), 1 / len(e['pool'])) for e in examples])
    documents = [doc for example in examples for doc in contexts(example)]
    return x, y, weights / weights.mean(), documents


def experiment(train, valid):
    x, y, weights, texts = features(train)
    xv, _, _, test_texts = features(valid)
    scaler = StandardScaler().fit(x[:, 1:6])
    x[:, 1:6] = scaler.transform(x[:, 1:6])
    xv[:, 1:6] = scaler.transform(xv[:, 1:6])
    words = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=1500, sublinear_tf=True)
    text_train = hstack([csr_matrix(x), words.fit_transform(texts)]).tocsr()
    text_valid = hstack([csr_matrix(xv), words.transform(test_texts)]).tocsr()
    designs = [
        ('B', x[:, :5], xv[:, :5], LogisticRegression(max_iter=1000)),
        ('B_C01', x[:, :5], xv[:, :5], LogisticRegression(C=0.1, max_iter=1000)),
        ('B_boost', x[:, :5], xv[:, :5], HistGradientBoostingClassifier(max_iter=60, max_leaf_nodes=4, min_samples_leaf=30, learning_rate=0.05, l2_regularization=1, early_stopping=False, random_state=61)),
        ('D', x, xv, LogisticRegression(max_iter=1000)),
        ('D_kontext', text_train, text_valid, LogisticRegression(max_iter=1000)),
    ]
    scores = {}
    for name, train_x, valid_x, model in designs:
        model.fit(train_x, y, sample_weight=weights)
        scores[name] = model.predict_proba(valid_x)[:, 1]
    return scores


def paired_interval(records, variant, baseline):
    # Sample consecutive fixture dates within each season, keeping both club perspectives together.
    rng = np.random.default_rng(61)
    total = np.zeros(5000)
    counts = np.zeros(5000)
    for fold in (1, 2):
        dates = defaultdict(list)
        for record in records:
            if record['fold'] == fold:
                dates[record['date']].append(record[variant] - record[baseline])
        days = [dates[day] for day in sorted(dates)]
        n = len(days)
        starts = rng.integers(0, n - 3, size=(5000, (n + 3) // 4))
        index = (starts[:, :, None] + np.arange(4)).reshape(5000, -1)[:, :n]
        total += np.array([sum(day) for day in days])[index].sum(axis=1)
        counts += np.array([len(day) for day in days])[index].sum(axis=1)
    return np.quantile(total / counts, [.025, .975]).tolist()


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [r for r in base.load() if base.block(r) < 3]
    examples = [e for row in rows if (e := base.build(row, rows))]
    outcome = []
    ranked = []
    for fold, expected in [(1, (27, 72)), (2, (99, 89))]:
        train = [e for e in examples if base.block(e['row']) < fold]
        valid = [e for e in examples if base.block(e['row']) == fold]
        assert (len(train), len(valid)) == expected
        assert max(e['row']['spieldatum'] for e in train) < min(e['row']['pk_datum'] for e in valid)
        predictions = experiment(train, valid)
        offset = 0
        for e in valid:
            n = len(e['pool'])
            labels = set(e['row']['ids'])
            result = dict(key=e['row']['key'], club=e['row']['verein'], fold=fold, date=e['row']['spieldatum'])
            local = {name: values[offset:offset+n] for name, values in predictions.items()}
            items = base.prediction_records(e, local, fold)
            ranked.extend(items)
            for name, scores in local.items():
                result[name] = sum(r['player_id'] in labels for r in items if r['variant'] == name and r['selected'])
                result[name+'_brier'] = np.mean([(s - int(p in labels))**2 for s, p in zip(scores, e['pool'])])
            outcome.append(result)
            offset += n
    with (base.RUN / 'dev_predictions.csv').open() as stream:
        original = {(r['key'], r['variant'], r['player_id']): r for r in csv.DictReader(stream) if r['variant'] in ['B','D']}
    for r in ranked:
        if r['variant'] in ['B','D']:
            saved = original[r['key'],r['variant'],r['player_id']]
            assert int(saved['rank']) == r['rank'] and abs(float(saved['score']) - r['score']) < 1e-8
    for filename, records in [('games.csv',outcome),('predictions.csv',ranked)]:
        with (OUT / filename).open('w', newline='') as stream:
            writer = csv.DictWriter(stream,fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    results = {}
    for variant, baseline in [('B','B'),('B_C01','B'),('B_boost','B'),('D','B'),('D_kontext','D')]:
        delta = np.array([r[variant]-r[baseline] for r in outcome])
        results[variant] = dict(reference=baseline, means=[np.mean([r[variant] for r in outcome if r['fold']==f]) for f in [1,2]], mean=np.mean([r[variant] for r in outcome]), brier=np.mean([r[variant+'_brier'] for r in outcome]), delta=delta.mean(), interval=paired_interval(outcome,variant,baseline), counts=[int(sum(delta>0)),int(sum(delta==0)),int(sum(delta<0))])
    (OUT/'metrics.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))


if __name__ == '__main__':
    with threadpool_limits(limits=2):
        run()

"""Exploratory status rules, recency weighting and text controls."""
import csv
import hashlib
import json
import pickle
import resource
import time
from datetime import date
from pathlib import Path

import lineup as base
import followup as previous
from availability import extract, RULES
import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

OUT = Path(__file__).resolve().parents[1] / 'runs' / 'improvements'
OUT.mkdir(exist_ok=True)


def write(name, records):
    if records:
        with (OUT/name).open('w', newline='', encoding='utf-8') as f:
            w=csv.DictWriter(f, fieldnames=list(records[0]))
            w.writeheader()
            w.writerows(records)


def demoted(scores, pool, signals):
    absent = {s['player_id'] for s in signals if s['status']=='out'}
    return np.array([float(s)-2*int(p in absent) for p,s in zip(pool,scores)])


def main():
    start=time.monotonic()
    frozen=json.loads((base.RUN/'freeze.json').read_text())
    assert frozen['source_hash']==base.digest(base.SOURCE)
    rows=[r for r in base.load() if base.block(r)<3]
    examples=[e for r in rows if (e:=base.build(r,rows))]
    sample=list(csv.DictReader((base.RUN/'annotation_sample.csv').open()))
    keys={r['key'] for r in sample if r['role']=='pruefung'}
    texts = OUT / 'texts'
    texts.mkdir(exist_ok=True)
    for row in sample:
        (texts / (row['key'].replace('/', '_') + '.txt')).write_text(row['text'], encoding='utf-8')
    for person in ['person1','person2']:
        folder=OUT/person
        folder.mkdir(exist_ok=True)
        blank=[dict(key=r['key'],role=r['role'],start='',end='',player_id='',speaker='',next_game='',status='',evidence='',comment='') for r in sample]
        target=folder/'annotation.csv'
        if not target.exists():
            with target.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(blank[0])); w.writeheader(); w.writerows(blank)
    original=list(csv.DictReader((base.RUN/'dev_predictions.csv').open()))
    b_scores={(r['key'],r['player_id']):float(r['score']) for r in original if r['variant']=='B'}
    signals=[]
    per_game=[]
    ranks=[]
    enc_cache=OUT/'embeddings.npy'
    embeddings=np.load(enc_cache) if enc_cache.exists() else None
    all_documents=[doc for e in examples for doc in previous.contexts(e)]
    documents_hash=hashlib.sha256(json.dumps(all_documents).encode()).hexdigest()
    manifest=OUT/'embedding_manifest.json'
    if embeddings is not None and manifest.exists():
        assert json.loads(manifest.read_text())['documents_hash']==documents_hash
        assert embeddings.shape==(len(all_documents),384)
    if embeddings is None:
        from sentence_transformers import SentenceTransformer
        model=SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',cache_folder=str(OUT/'model'),device='cpu')
        model.max_seq_length=128
        embeddings=model.encode(all_documents,batch_size=4,show_progress_bar=True,normalize_embeddings=False)
        embeddings[np.array([not text for text in all_documents])]=0
        np.save(enc_cache,embeddings)
        revision=getattr(model[0].auto_model.config,'_commit_hash',None)
        (OUT/'encoder.json').write_text(json.dumps(dict(model='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',revision=revision,dimension=embeddings.shape[1],batch=4,device='cpu',seconds=time.monotonic()-start,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
    slices={}
    offset=0
    for e in examples:
        slices[e['row']['key']]=slice(offset,offset+len(e['pool']))
        offset+=len(e['pool'])
    eff=[]
    for fold,cutoff in [(1,'2023-07-01'),(2,'2024-07-01')]:
        train=[e for e in examples if base.block(e['row'])<fold]
        valid=[e for e in examples if base.block(e['row'])==fold]
        x,y,weights,texts=previous.features(train)
        xv,_,_,texts_valid=previous.features(valid)
        scaler=StandardScaler().fit(x[:,1:6])
        x[:,1:6]=scaler.transform(x[:,1:6]); xv[:,1:6]=scaler.transform(xv[:,1:6])
        age=np.array([(date.fromisoformat(cutoff)-date.fromisoformat(e['row']['spieldatum'])).days for e in train])
        game_weights=2.**(-age/180)
        weighted=np.concatenate([np.full(len(e['pool']),w/len(e['pool'])) for e,w in zip(train,game_weights)])
        weighted/=weighted.mean()
        eff.append(dict(fold=fold,training_games=len(train),effective_games=float(game_weights.sum()**2/np.square(game_weights).sum())))
        recent=LogisticRegression(max_iter=1000).fit(x[:,:5],y,sample_weight=weighted)
        recent_scores=recent.predict_proba(xv[:,:5])[:,1]
        train_vectors=np.concatenate([embeddings[slices[e['row']['key']]] for e in train])
        valid_vectors=np.concatenate([embeddings[slices[e['row']['key']]] for e in valid])
        # Raw frozen vectors: same history/text numeric design and C as TF-IDF.
        encoder=LogisticRegression(max_iter=1000).fit(np.concatenate([x,train_vectors],axis=1),y,sample_weight=weights)
        encoder_scores=encoder.predict_proba(np.concatenate([xv,valid_vectors],axis=1))[:,1]
        tfidf=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=1500,sublinear_tf=True)
        tftrain=tfidf.fit_transform(texts); tfvalid=tfidf.transform(texts_valid)
        word_model=LogisticRegression(max_iter=1000).fit(hstack([csr_matrix(x),tftrain]).tocsr(),y,sample_weight=weights)
        word_scores=word_model.predict_proba(hstack([csr_matrix(xv),tfvalid]).tocsr())[:,1]
        offset=0
        rng=np.random.default_rng(61)
        for e in valid:
            n=len(e['pool']); span=slice(offset,offset+n)
            base_scores=np.array([b_scores[e['row']['key'],p] for p in e['pool']])
            detected=extract(e)
            signals.extend(dict(key=e['row']['key'],**s) for s in detected)
            scores={'B':base_scores,'B_status':demoted(base_scores,e['pool'],detected),'B_recent':recent_scores[span],'TFIDF':word_scores[span],'Encoder':encoder_scores[span]}
            mentioned=np.flatnonzero(e['x'][:,6])
            permutation=np.arange(n)
            if len(mentioned)>=2:
                permutation[mentioned]=rng.permutation(mentioned)
            changed=int(np.sum(np.any(valid_vectors[span]!=valid_vectors[span][permutation],axis=1)))
            shuffled=valid_vectors[span][permutation]
            scores['Encoder_permuted']=encoder.predict_proba(np.concatenate([xv[span],shuffled],axis=1))[:,1]
            items=base.prediction_records(e,scores,fold)
            ranks.extend(items)
            result=dict(key=e['row']['key'],club=e['row']['verein'],fold=fold,date=e['row']['spieldatum'],held_annotation=e['row']['key'] in keys,eligible_permutation=len(mentioned)>=2,changed_vectors=changed)
            for name,values in scores.items():
                result[name]=sum(r['player_id'] in e['row']['ids'] for r in items if r['variant']==name and r['selected'])
                if name != 'B_status':
                    result[name+'_brier']=float(np.mean([(s-int(p in e['row']['ids']))**2 for p,s in zip(e['pool'],values)]))
            per_game.append(result)
            offset+=n
    write('signals.csv',signals)
    write('games.csv',per_game); write('predictions.csv',ranks)
    write('effective_training.csv',eff)
    (OUT/'embedding_manifest.json').write_text(json.dumps(dict(source_hash=base.digest(base.SOURCE),documents_hash=hashlib.sha256(json.dumps(all_documents).encode()).hexdigest(),matrix_hash=base.digest(enc_cache),shape=list(embeddings.shape)),indent=2))
    metrics={}
    for variant in ['B_status','B_recent','TFIDF','Encoder','Encoder_permuted']:
        ref='Encoder' if variant=='Encoder_permuted' else 'B'
        subset=[r for r in per_game if r['eligible_permutation']] if variant=='Encoder_permuted' else per_game
        metrics[variant]=dict(n=len(subset),mean=np.mean([r[variant] for r in subset]),delta=np.mean([r[variant]-r[ref] for r in subset]),reference=ref,interval=previous.paired_interval(subset,variant,ref),fold_means=[np.mean([r[variant] for r in subset if r['fold']==f]) for f in [1,2]])
    (OUT/'metrics.json').write_text(json.dumps(metrics,indent=2))
    (OUT/'protocol.json').write_text(json.dumps(dict(source_hash=base.digest(base.SOURCE),code_hash=base.digest(__file__),extractor_hash=base.digest(Path(__file__).with_name('availability.py')),rules=RULES,seed=61,scope='exploratory development only; fold1 status posthoc; fold2 uses earlier examples but validation already known',human_labels='pending',seconds=time.monotonic()-start,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))
    print(json.dumps(metrics,indent=2))


if __name__=='__main__':
    with threadpool_limits(limits=2):
        main()

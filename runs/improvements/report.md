# Exploratory availability, recency and sentence-encoder experiments

These comparisons reuse 72 and 89 known development appearances. They do not predict the later Bayern 2025/26 test anew. B averages 8.230 correct starters of eleven. Independent human reference annotation and confirmation remain pending.

| Variant | 2023/24 | 2024/25 | Overall | Paired difference | Approximate 95% interval |
|---|---:|---:|---:|---:|---|
| B_status | 8.431 | 8.079 | 8.236 | +0.006 | +0.000 to +0.019 |
| B_recent | 8.431 | 8.112 | 8.255 | +0.025 | -0.036 to +0.087 |
| TFIDF | 8.444 | 8.101 | 8.255 | +0.025 | -0.024 to +0.083 |
| Encoder | 8.292 | 8.045 | 8.155 | -0.075 | -0.159 to -0.006 |
| Encoder_permuted | 8.400 | 7.906 | 8.178 | -0.017 | -0.081 to +0.069 |

B_status moves automatically flagged absentees behind other candidates while preserving their stored B order. B_recent weights training games with a 180-day half-life. TFIDF uses word contexts; Encoder replaces those vectors with frozen 384-dimensional multilingual sentence embeddings. Both use the same thirteen numerical features and logistic classifier.

Encoder_permuted shuffles vectors between mentioned players within each conference. Its paired reference is Encoder on the same 118 eligible appearances; other differences use B on all 161. Do not compare the permuted mean directly with the full-sample Encoder mean.

Intervals use 5,000 samples of four consecutive observed match dates within each window, seed 61, preserving same-date appearances. These are exploratory reused-data comparisons without multiplicity correction.

## Effect of absence demotion

- Other development appearances: 149 predictions, 3 changed XIs, +1 total hits; better/tied/worse 1/148/0.
- Reserved twelve extraction-test conferences: 12 predictions, 0 changed XIs, +0 total hits; better/tied/worse 0/12/0.

The extractor saved 6 hypotheses in 5 conferences: {'return': 1, 'out': 5}. These are machine hypotheses, not human-confirmed labels. Precision and recall remain unknown.

Known multi-week absences for Meunier and Ryerson were recovered. Meunier is in the initial training period; the December 2023 Ryerson example was used retrospectively for rule development within the first evaluation window. Both windows have already been analyzed repeatedly, so results remain exploratory.

Observed person-confusion cases included Nübel/Seimen and Vagnoman/Massimo. A rule abstains when another capitalized full name intervenes. Targeted checks cover confirmed absence, question, negation, past reference, training return, opponent reference and another person; unpunctuated transcripts remain difficult.

## Interpretation and resources

Recency weighting and TF-IDF each gain four total starting slots over B; their intervals include zero. The sentence encoder loses twelve. No variant reaches the practical target of +0.5 correct starters per appearance. Effective weighted training sizes are approximately 24.90 and 76.89 versus 27 and 99 available appearances.

The supplementary encoder timing pilot used five conferences and 72 contexts, CPU batch size four and two threads: 0.33 seconds, 0.85 GiB peak process RSS. Revision: `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. It was timed after full encoding; initial encoding reached about 0.93 GiB. System-wide peaks were not measured.

## Probability quality

| Variant | Mean Brier score |
|---|---:|
| B | 0.1807 |
| B_recent | 0.1800 |
| TFIDF | 0.1794 |
| Encoder | 0.1845 |
| Encoder_permuted | 0.1856 |

B_status shifts ranking scores rather than calibrated probabilities, so its Brier score is not interpreted. The permuted Brier above uses all 161 appearances; its paired hit comparison uses 118 eligible appearances.

## Reproduction and annotation

Run `.venv/bin/python src/improvements.py` from the project root to recompute outputs, then `.venv/bin/python src/improvement_report.py` to regenerate this report. Embeddings are reused after document-hash/shape checks. `protocol.json` records source/code hashes, and `embedding_manifest.json` binds documents and vectors. Historical package versions are in this folder’s requirements.txt.

Shared original texts are under `texts/`. Separate human sheets are under `person1/` and `person2/`; both are still unlabelled. See [annotation instructions](ANNOTATION.md). Extraction metrics, human agreement and the human-checked ranking comparison remain pending.

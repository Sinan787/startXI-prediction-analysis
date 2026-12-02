# Exploratory ranking and word-context comparisons

These variants were designed after the original Bayern final-test result was known. They reuse the two development windows with 72 and 89 appearances, training on the respective earlier 27 and 99 appearances. They do not provide independent confirmation. Candidate pools, per-game weights and tie-breaking are shared. Recomputed B and D ranks match the saved original development predictions.

| Method | 2023/24 | 2024/25 | All 161 | Brier |
|---|---:|---:|---:|---:|
| B: history | 8.417 | 8.079 | 8.230 | 0.1807 |
| Stronger regularization | 8.347 | 8.067 | 8.193 | 0.1804 |
| Gradient boosting | 8.292 | 8.157 | 8.217 | 0.1816 |
| D: history + text | 8.417 | 8.101 | 8.242 | 0.1802 |
| D + word context | 8.444 | 8.101 | 8.255 | 0.1794 |

| Paired comparison | Difference per appearance | Approximate 95% interval | Better / tied / worse |
|---|---:|---|---|
| Stronger regularization vs B | −0.037 | −0.072 to −0.012 | 1 / 153 / 7 |
| Boosting vs B | −0.012 | −0.096 to +0.063 | 17 / 124 / 20 |
| D vs B | +0.012 | −0.027 to +0.080 | 8 / 147 / 6 |
| D + word context vs D | +0.012 | −0.019 to +0.030 | 4 / 155 / 2 |

Intervals use 5,000 block samples of four consecutive observed match dates within windows, seed 61; same-date appearances stay together. No adjustment for multiple exploratory comparisons was made.

Regularization changes logistic C from 1 to 0.1. Boosting uses 60 iterations, up to four leaves, learning rate 0.05, minimum 30 candidate examples per leaf and L2 strength one. It gains seven slots in the second window and loses nine in the first. Better probability scores do not necessarily improve the selected top eleven.

Word context masks the target name at each matched position and combines a player's local windows per conference. Other names may remain. TF-IDF uses words and word pairs, minimum two training documents, at most 1,500 features and sublinear term frequency. Vocabulary, IDF and scaling use training data only; logistic settings and remaining features match D. The two-slot net gain over D occurs entirely in the first window, and its interval includes zero.

The original Bayern comparison remains 366 correct slots for B versus 363 for D across 53 appearances. Its original status features were all zero, so it primarily tests mention information rather than reliable availability understanding. Known Meunier and Ryerson developmental statements motivated further extraction work. Independent annotation is needed to separate information in the text from information lost by automatic processing.

Run `.venv/bin/python src/followup.py` to regenerate [predictions](predictions.csv), [game scores](games.csv) and [metrics](metrics.json); it overwrites these outputs. The later [improvement experiment](../improvements/report.md) implements revised rules, time weighting and sentence embeddings. Further confirmation requires unseen later matches.

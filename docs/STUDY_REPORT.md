# Can press conferences improve starting-XI predictions?

The study evaluates whether pre-match press conferences improve starting-XI predictions beyond lineup history. **No evaluated method demonstrated a reliable gain of at least 0.5 correct starters per team appearance.** The experiments were conducted on 28–29 November 2026. Human reference annotation remains outstanding.

## Research question and data

The question is how much pre-match press-conference text adds to information available from earlier lineups. The prediction unit is one club's appearance in a match, and the target is an unordered set of eleven player IDs.

The original dataset contains 245 nonempty transcripts and 23 columns: 64 Dortmund conferences under Edin Terzić, 78 Stuttgart conferences under Sebastian Hoeneß, and 103 Bayern conferences under Vincent Kompany. Starting XIs exist for 244 appearances across 239 distinct matches; five matches have both club perspectives. The Bayern–Stuttgart appearance on 23 May 2026 lacks a target XI and match ID. All 78 Stuttgart conferences lack source and video ID. Conference and match dates are one to three calendar days apart, but transcript publication before kickoff is not fully established.

Original dataset: [pk_startelf_datensatz.csv](../data/raw/pk_startelf_datensatz.csv), SHA-256 `e861d69de86d44956722cf6a7e9b6aba0fd629150448e8080885704b5eeb0158`.

## Prediction procedure and safeguards

Each candidate pool is the union of starters in up to ten earlier documented games of the same club. A historical match must satisfy `spieldatum < pk_datum`; times of day are unavailable. Player names and aliases also come only from eligible historical rows. Current lineup, result, formation, captain and current positional information are excluded from prediction features.

Each method ranks the same candidates and selects eleven distinct IDs; ties use ascending numeric ID. With no history the method abstains. A player absent from the historical pool cannot be selected, so pool coverage is reported as a ceiling. The CSV is a selection of matches: the previous game means the previous documented game.

| Method | Inputs and model |
|---|---|
| A | Previous documented XI; fixed rule |
| B | Five historical features; logistic regression |
| C | Eight text features; logistic regression |
| D | All thirteen historical/text features; logistic regression |
| D_mentions | History plus mention presence and count; exploratory control |
| D_previous_text | Previous conference's text through the fitted D model; development control |

Historical features are last-game start, start fraction over up to three and ten games, history size, and days since last documented start. Text features are mention count, mention presence, absence, doubt, return, starting commitment, question-only mention and unknown speaker.

Names are case/accent-normalized; full names and pool-unique surnames are aliases. The original extractor uses up to 30 words on either side of a mention, bounded by detected sentences. It uses punctuation, answer markers and fixed expressions, abstaining on multiple people or denial. It does not reliably resolve dialogue or pronouns. **All four original status features remained zero in every time block**, so the original text comparison mainly measures mentions and simple speaker heuristics.

Regressions use L2 regularization, `C=1`, `lbfgs`, and at most 1,000 iterations. Continuous features use a training-only StandardScaler; binary features stay 0/1. Candidate weights sum equally per appearance before normalization to mean one over training examples. There is no extra class weighting or separately fitted probability calibration. No neural language model was fine-tuned.

## Chronological evaluation

| Evaluation | Training cutoff | Training appearances with pools | Evaluation appearances |
|---|---|---:|---:|
| Development 1 | Before 1 July 2023 | 27 | 72, through 30 June 2024 |
| Development 2 | Before 1 July 2024 | 99 | 89, through 30 June 2025 |
| Original final test | Before 1 July 2025 | 188 | 53 labelled Bayern appearances from 2025/26 |

Splitting precedes candidate examples; perspectives of the same match stay together. Models and scalers are fitted separately per development window and frozen for each evaluation. Earlier games occurring within an evaluation window may enter later appearances' historical features, while learned model parameters remain fixed. Final rankings were saved before aggregation. Three initial club appearances without history lead to development abstentions; none occur in the scored Bayern test.

The research plan and local freeze specify the primary D–B comparison and the +0.5 target. There was no external preregistration. Later variants were developed after inspecting earlier results and are exploratory.

## Metrics and uncertainty

The main score is the size of the intersection of predicted and actual XI, averaged equally over appearances. Text gain is the paired per-appearance difference D minus B. Supplementary metrics are at least nine correct, exact XI, pool ceiling, coverage, and the Brier score averaged within each game's candidates and then across games. Lower Brier is better; A's hard 0/1 scores are not calibrated uncertainty estimates.

The final comparison uses 5,000 moving-block bootstrap samples, seed 61, main block length four chronological appearances and sensitivity lengths two and six. Block starts are sampled with replacement; concatenated samples are truncated to original length. Reported 95% intervals are percentile intervals and approximate with this short, potentially changing series. Development comparisons sample blocks of four observed match dates within each window, retaining all club appearances on a date. Multiple exploratory comparisons are not corrected for multiplicity.

## Original final test: Bayern

| Method | Correct starters / 11 | At least nine | Exact XI | Brier |
|---|---:|---:|---:|---:|
| A: previous XI | 6.302 | 17.0% | 5.7% | 0.4443 |
| B: history | **6.906** | 18.9% | 1.9% | 0.2310 |
| C: text | 6.038 | 1.9% | 0.0% | 0.2503 |
| D: history + text | 6.849 | 17.0% | 1.9% | 0.2307 |
| D_mentions | 6.849 | 17.0% | 1.9% | 0.2303 |

B correctly selected 366 of 583 available starting slots; D selected 363. D–B is **−0.057** per appearance, with approximate 95% interval **−0.094 to 0.000** at block length four. Length two gives −0.113 to 0.000 and length six −0.094 to 0.000. D improves no appearance's hit count, ties 50 and worsens three. Predicted player sets differ in eight appearances: five substitutions leave hit count unchanged and three lose one hit.

D gains 0.547 over A, while B already gains about 0.604. Thus learned history accounts for the observed improvement over simply repeating the previous XI. Slightly better Brier for D does not imply a better top-eleven selection.

The pool ceiling is 10.736 of eleven. Of B's 217 missed starters, 14 were outside the pool and 203 were available candidates ranked below the selected XI. Most observed errors therefore occur in ranking known candidates. [Metrics](../runs/main/metrics.csv) · [Paired comparison](../runs/main/comparison.json)

## Results by club

These are descriptive aggregates over the known development windows, calculated from saved per-appearance scores. Clubs cover different seasons and sample sizes, so the table does not isolate a causal club or coach effect.

| Club | Appearances | B: history | D: history + text | TF-IDF context | Sentence encoder |
|---|---:|---:|---:|---:|---:|
| Dortmund | 36 | 7.583 | 7.556 | 7.611 | 7.500 |
| Stuttgart | 77 | 8.623 | 8.662 | 8.662 | 8.571 |
| Bayern, development | 48 | 8.083 | 8.083 | 8.083 | 7.979 |

Stuttgart shows the largest small gain: three extra starting slots over 77 appearances, or +0.039 per appearance. TF-IDF gains one slot at Dortmund; original D loses one there. Bayern has no net development gain and loses three slots in the separate later original test. No club shows a large established text benefit. Club-specific confidence intervals were not estimated for these descriptive aggregates.

[Original development metrics](../runs/main/dev_metrics.csv) · [Follow-up game scores](../runs/followup/games.csv) · [Improvement game scores](../runs/improvements/games.csv)

## Exploratory follow-up experiments

All following ranking results reuse the same 161 known development appearances; they are not new independent confirmation.

| Method | Correct starters / 11 | Difference from B |
|---|---:|---:|
| B: history | 8.230 | — |
| Stronger regularization | 8.193 | −0.037 |
| Gradient boosting | 8.217 | −0.012 |
| D: original history + text | 8.242 | +0.012 |
| Revised absence rules | 8.236 | +0.006 |
| Training recency weighting | 8.255 | +0.025 |
| TF-IDF word context | 8.255 | +0.025 |
| Frozen sentence encoder | 8.155 | −0.075 |

Stronger regularization changes logistic C from 1 to 0.1. Boosting uses 60 iterations, up to four leaves, learning rate 0.05, minimum 30 examples per leaf and L2 strength one. TF-IDF uses name-masked local contexts, word unigrams/bigrams, minimum two training documents, maximum 1,500 features and sublinear term frequency. Vocabulary, IDF and scalers are fitted only on each window's training data.

Recency weighting has a 180-day half-life, with effective training sizes about 24.90 and 76.89 rather than 27 and 99. The encoder replaces TF-IDF with frozen 384-dimensional multilingual vectors and uses the same numerical features and logistic classifier. A permutation control shuffles vectors between mentioned players within each conference. Its paired comparison is against the correctly assigned encoder on the same 118 eligible appearances, not against B on all 161.

TF-IDF and recency weighting each gain four total slots over B; their approximate intervals include zero. The sentence encoder loses twelve total slots. The shuffled encoder averages 8.178 on its eligible subset, with a −0.017 difference against the correctly assigned encoder on that subset and interval −0.081 to +0.069.

Revised rules produce five absence hypotheses and one return hypothesis across five conferences. Absence demotion changes three predicted XIs, gaining one total slot; none of the twelve reserved extraction-test conferences changes. These are machine hypotheses without independent labels. The Meunier example lies in the initial training period, while Ryerson's December 2023 example was used retrospectively for rule development within the first evaluation window. [Detailed improvement results](../runs/improvements/report.md)

## What the two context-model stages mean

`runs/context_model/pilot/` is the initial resource/schema test. The planned 3B model could not access a Metal device in the initial environment. A 0.5B CPU fallback processed seven excerpts from five development conferences. Its revised prompt produced seven truncated or unreadable answers and zero validated signals.

`runs/context_model/development/` contains the subsequent execution fixes and prompt experiments. With Metal access, the 3B model generated complete JSON for all seven excerpts, but each answer was an empty list. Adding an example and correcting ChatML newlines still produced empty lists. Simpler status classification passed four short purpose-built controls after examples were added, but results on 30 name mentions were unstable: the last variant labelled 29 as absent, including an unsupported claim about Neuer.

The development stage improved execution, parsing, resume and logging, but did not establish reliable extraction. Status runs read five full files to find names, then classified local contexts; they were not overlapping full-transcript language-model extraction. Speaker and next-game attribution remained unknown, so no lineup corrections were generated from those labels. See the [context-model overview](../runs/context_model/README.md).

## Linguistic error analysis

Examples were selected by keyword from development material, not sampled to estimate prevalence. German quotations below are original evidence.

| Issue | Example and interpretation |
|---|---|
| Uncertainty | Dortmund, 21 October 2022, game 3839195: Reus and Wolf still have “noch Fragezeichen”. Neither an absence nor a start is committed. |
| Return versus selection | Dortmund, 7 April 2023, game 3839465: training would make players “eine Option zu sein für morgen”. Training, squad availability and starting are distinct. |
| Pronoun reference | Dortmund, 20 January 2023, game 3839276: after Meunier's name, “der wird uns auch in den nächsten Wochen nicht zur Verfügung stehen”. A short name window can miss a clear absence. |
| Shared predicates | Reus and Wolf share the uncertainty statement; abstaining whenever multiple people occur loses both signals. |
| Question versus confirmation | Dortmund, 27 January 2023, game 3839313: a reporter asks whether Reus can return. The question is not a coach-confirmed return. |
| Transcript quality | Dortmund, 10 August 2022, game 3839055: “wie frei für freitag” illustrates transcription/punctuation problems. |
| Suspension | Dortmund, 24 January 2023, game 3839297: Bellingham's “fünften Gelben Karte” can establish absence independently of injury language. |
| Dialogue context | Stuttgart, 27 February 2025, game 4373707: after a right-back question, “Jetzt wird er morgen spielen” refers to Josha. The pronoun needs the preceding exchange. |
| Candidate versus commitment | Stuttgart, 14 March 2025, game 4373743: Al-Dakhil is a “Startelf-Kandidat”, which leaves selection open. |

Wider contexts can also attach another person's injury to the target, as observed with Nübel/Seimen and Vagnoman/Massimo. A later rule abstains when another capitalized full name intervenes, but this remains fragile in unpunctuated transcripts.

On the already known Bayern data, the revised extractor falsely treats “Kimmich, der will immer pushen und der wird nicht ein Spiel mehr fehlen” as an absence. The statement says he does not want to miss another game. His actual non-start does not make the extracted interpretation correct: prediction accuracy cannot substitute for extraction evaluation.

The diagnosis counts 72 out-of-pool misses and 374 within-pool B misses in development, versus 14 and 203 in the final test. Automatically matched mentions cover 70 development starters missed by B and 24 in the final test. These are opportunities for investigation, not evidence that the associated statements correctly predict selection. [Diagnostic counts](../runs/improvements/diagnostic_counts.json)

## Verification, limitations and next work

Historical checks reproduced baseline totals and a Dortmund case with exactly seven correct players. Pilot predictions were unchanged after removing current target fields or future matches. Final rankings contain eleven unique eligible candidates. A post-test five-word-shingle audit found no transcript pairs with Jaccard similarity at least 0.8 and caused no exclusions.

Two independent human annotations are still missing. Precision, recall, F1, span agreement, player-ID accuracy and inter-annotator agreement cannot yet be estimated. There is no completed trainer-answer versus reporter-question evaluation. A prepared set of 24 conferences contains twelve development and twelve extraction-test cases. Those twelve were held out of the model-prompt runs, but their games have been used in other prediction analyses.

Repeated development on known data, incomplete publication timestamps, missing Stuttgart sources, pool limitations and possible historical knowledge in pretrained models restrict interpretation. Club, coach, season and source are partly confounded. Some early model variants have manifests and raw outputs without matching full source snapshots. Preserved historical sources cannot reconstruct all overwritten versions.

The next step is independent annotation before viewing actual XIs, followed by extraction evaluation and comparison of automatic versus human-checked absence demotion using identical saved B ranks. Only after freezing choices should a new predictive test use unseen later games or predictions recorded before lineup publication. The [research plan](RESEARCH_PLAN.md) specifies that future work; it is not a completed result.

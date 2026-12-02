# Execution record for the original baseline study

The A–D experiment completed two chronological development windows and one Bayern final test. This record lists the execution steps and checks.

| Phase | Original command | Recorded outcome |
|---|---|---|
| Data audit | `make audit` | 245 conferences, 244 valid target XIs, 239 matches; historical checks and disjoint time boundaries passed |
| Historical reference | Part of audit | 223/27, 591/72 and 691/89 correct starters per appearance aggregate checks; Dortmund case scored seven |
| Pilot | `make pilot` | Five cases; removing current targets/future rows left candidates, features and scores unchanged; about 1.37 seconds and 132 MB peak RSS |
| Development | `make develop` | 72 and 89 eligible appearances; per-club results in dev_metrics.csv |
| Optional encoder | `make encoder-pilot` | Planned encoder/library unavailable at that point; optional E omitted before final test |
| Freeze | `make freeze` | Model, code/data hashes, split, rules and evaluation saved |
| Final predictions | `caffeinate -i make final` | 53 labelled appearances plus one unlabelled example; five variants including mention control |
| Evaluation | `make report` | Paired block intervals, calibration and per-game metrics saved |

A historical independent review found a status-attribution bug before freezing: a window could assign one absence to several players. The corrected original version abstained on multiple people and denial. Targeted checks and the five-case pilot/development runs were repeated before final prediction.

After the test, frozen model/source hashes, all 270 candidate rankings, eleven unique selections per ranking and history cutoffs were checked. Development counts matched 161. A supplementary five-word-shingle audit found no transcript pairs with Jaccard similarity at least 0.8; no exclusions or model changes followed.

The final worker ran serially with two threads in about two seconds at approximately 153 MB peak process RSS. Swap information and system-wide memory peak were unavailable. All phases were shorter than 60 seconds.

Post-test extraction review found all four status features zero in every time block. The report explicitly retains this limitation. Human annotation, speaker comparison and indirect reference evaluation remain unfinished. Transcript publication times and semantic opponent matching were not externally verified. Models and predictions were not changed after the original test.

`make report` regenerates the report from saved predictions. Further model or rule changes require an exploratory analysis or an independent test on later data.

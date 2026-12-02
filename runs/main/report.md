# Starting-XI prediction: Bayern 2025/26

| Variant | Appearances | Correct / 11 | At least 9 | Exact XI | Brier |
|---|---:|---:|---:|---:|---:|
| A | 53 | 6.302 | 17.0% | 5.7% | 0.4443 |
| B | 53 | 6.906 | 18.9% | 1.9% | 0.2310 |
| C | 53 | 6.038 | 1.9% | 0.0% | 0.2503 |
| D | 53 | 6.849 | 17.0% | 1.9% | 0.2307 |
| D_mentions | 53 | 6.849 | 17.0% | 1.9% | 0.2303 |

D minus B is -0.057 correct starters per appearance. The approximate 95% block-bootstrap interval is -0.094 to 0.000. D improves 0 appearances, ties 50 and worsens 3. Mean candidate ceiling: 10.736 of eleven.

Block lengths two/six and comparison with A are in comparison.json. Calibration counts are in calibration.csv and calibration.svg. final_predictions.csv also includes the unlabelled example.

**Extraction limitation:** all four original status features are zero in all time blocks (status_coverage.json). This comparison mainly measures mentions and simple speaker heuristics. It does not settle the potential value of reliably interpreted availability statements.

Speaker attribution is a conservative unvalidated punctuation/answer-marker heuristic. Human annotations, speaker comparison, span F1 and agreement remain pending. Stuttgart sources and publication timestamps are incomplete. No manual exclusions were made.

The optional encoder E was unavailable before this test and was omitted. The main study comprises A-D and exploratory D_mentions; previous-conference controls are in development predictions. This test covers selected Bayern appearances and one coach per club.

## Examples of rank changes

- No inclusion relative to B with a matched textual mention and actual start=True was found.
- Misleading inclusion on 2026-04-10, ID 1075147, rank B 12 → D 11, actual start False. Original German excerpt: “ Ja, aber Pavlović schon ähm du so wie diese Bayern Jugend wie ich das sagen kann, so Thomas Müller hatte das auch, Lennart Karl hatte das auch, das sind so von die Jungs, die haben keine Angst.”. All model features contribute to the rank change; causation cannot be attributed to this excerpt alone.

These are observed retrospective results. Additional text value is represented by paired D minus B and its interval. Other clubs/seasons and coach-answer-specific claims require additional data and human speaker annotation. See the [study report](../../docs/STUDY_REPORT.md) for combined methods and limitations.
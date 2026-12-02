# Local context-model experiments

These experiments use local generative language models to extract player availability from German press conferences.

| Stage | Procedure | Result |
|---|---|---|
| [Pilot](pilot/report.md) | Seven excerpts from five development conferences; 0.5B CPU fallback after the 3B model could not access Metal | No valid extractions with the revised prompt |
| [Development](development/report.md) | 3B execution, structured extraction and local status classification | Valid JSON but empty extractions; subsequent status labels were unstable and included unsupported absences |

Both stages used the same five development conferences. The status outputs were not used to change lineup predictions because their accuracy, speaker attribution and next-game relevance were unverified.

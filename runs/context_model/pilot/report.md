# Initial context-model resource and schema pilot

28 November 2026. This is exploratory development, not an independent extraction or lineup benchmark. The primary model was `mlx-community/Qwen2.5-3B-Instruct-4bit`, revision `4f83f8f146fdf28b512a06562b671d7af4fab457`. Loading failed with `[metal::load_device] No Metal device available`, so the 3B model produced no predictions in this initial stage.

## Data and procedure

Five development conference keys were used: `16/3839276`, `16/4096084`, `27/4373628`, `79/4095974`, `79/4373494`. Historical candidates and names came only from up to ten earlier documented games. Neither current target XI nor future matches was supplied. The twelve reserved extraction-test conferences were not used.

The fallback was `Qwen/Qwen2.5-0.5B-Instruct`, revision `7ae557604adf67be50417f59c2c2f167def9a775`. One CPU worker with two Torch threads used greedy decoding and at most 360 output tokens. The prompt requested JSON with player ID, status, speaker, next-game relation and exact evidence. The fallback is a distinct, weaker model, not an equivalent test of the planned 3B system.

The pilot used the first 2,800 characters of each conference plus targeted 1,500-character windows for two known cases: seven excerpts total. It did not process full transcripts with overlapping token windows or complete-conference checkpoints.

## Results

| Measure | Observed value |
|---|---:|
| Conferences / excerpts | 5 / 7 |
| Parseable revised-prompt responses | 0 / 7 |
| Validated model signals | 0 |
| Rule hypotheses over the same excerpts | 6 across 4 windows |
| Summed v2 inference time | 101.9 seconds |
| Complete v2 runtime | 102.7 seconds |
| Peak process memory | 3.00 GB |
| Conferences with stored B predictions | 4 / 5 |

The original prompt usually produced Markdown fences rather than pure JSON; its seventh response was `[]`. The revised prompt produced JSON-like prefixes but all seven were incomplete or invalid, often ending inside evidence strings. The token budget was too small for the verbose lists, and the model proposed too many questionable entries. Short extra queries for Meunier and Ryerson produced closed objects with `status=unknown`; they were not an extraction evaluation.

The six rule hypotheses include overlapping-window duplicates and have not been independently checked. They are not six true positives. Zero validated model signals would mechanically leave available B rankings unchanged; that is not an estimate of predictive effectiveness.

Both human annotation sheets remained empty. Extraction precision, recall, F1 and agreement cannot be estimated. A full run was not started because the pilot produced no usable extractions. At the end, approximately 243 GiB disk space and 53% system memory were free; swap information was unavailable. These resource observations do not establish that the 3B model would run under Metal.

## Evidence and continuation

[Manifest](pilot_manifest.json) · [Original raw outputs](pilot.jsonl) · [Revised raw outputs](pilot_v2.jsonl) · [Audit](audit.json)

The resumable implementation is [context_pilot.py](../../../src/context_pilot.py). Source-version constraints are described in the [reproduction notes](../../../docs/REPRODUCIBILITY.md).

The [development experiments](../development/report.md) address 3B execution, prompt formatting and context selection.

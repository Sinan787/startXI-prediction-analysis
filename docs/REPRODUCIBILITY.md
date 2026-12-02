# Reproducibility

## Environment

The experiments used Python 3.11, seed 61 and two computational threads. Install the baseline dependencies in a virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

The encoder environment is recorded in `runs/improvements/requirements.txt`; context-model package versions are listed in the run manifests. A fresh installation of these pinned environments has not been verified.

## Commands

| Command | Purpose |
|---|---|
| `make test` | Run the seven regression tests |
| `make audit` | Check the dataset and historical references |
| `make pilot` | Run the baseline leakage checks |
| `make develop` | Evaluate the two development windows |
| `make encoder-pilot` | Record optional encoder availability |
| `make freeze` | Freeze baseline models and settings |
| `make final` / `make resume` | Execute or resume the frozen baseline predictions |
| `make report` | Recalculate the baseline evaluation from saved predictions |
| `make followup` | Run the ranking and TF-IDF comparisons |
| `make improve` | Run revised rules, recency weighting and sentence embeddings |
| `make improvement-report` | Generate the improvement report from saved results |

Analysis and report commands write to the experiment folders. An existing freeze cannot be overwritten. For context models, use a separate directory for each configuration; resume requires an identical manifest.

```sh
.venv/bin/python src/context_pilot.py --help
.venv/bin/python src/context_status.py --help
.venv/bin/python src/context_audit.py --help
```

## Model dependencies

Download complete repositories, including tokenizer files and download metadata, into the following folders:

| Repository | Revision | Local folder |
|---|---|---|
| `mlx-community/Qwen2.5-3B-Instruct-4bit` | `4f83f8f146fdf28b512a06562b671d7af4fab457` | `runs/context_model/pilot/model/` |
| `Qwen/Qwen2.5-0.5B-Instruct` | `7ae557604adf67be50417f59c2c2f167def9a775` | `runs/context_model/pilot/cpu_model/` |

The pilot reads revision metadata from `.cache/huggingface/download/config.json.metadata`. MLX requires compatible Apple hardware and an accessible Metal device.

The sentence encoder is `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. Saved embeddings and their document-hash manifest are included. The improvement script downloads the encoder if embeddings are absent.

## Verification and source versions

The seven regression tests cover output validation, log recovery, prompt formatting and selected availability cases. Passing them does not establish extraction accuracy on the corpus. Report generation and replay of the completed baseline predictions were also checked on a temporary copy. Generative model inference was not rerun during these checks.

The [file manifest](provenance/submission_manifest.json) records checksums and verification results. Original data, numerical results and raw model responses retain their recorded values. German transcripts, fixed prompts and language-specific patterns remain in their original wording.

[Archived source snapshots](provenance/historical_sources.zip) correspond to the available experimental source versions. Freeze hashes refer to those versions; the active implementation may have a different hash. A completed baseline run can be replayed, but changed code cannot extend an incomplete historical run. Some early prompt variants lack a complete matching source snapshot, which limits exact reproduction.

## Resources

The baseline final worker took about two seconds with approximately 153 MB peak process RSS. Initial sentence encoding reached about 0.93 GiB. A supplementary timing pilot encoded 72 contexts in approximately 0.33 seconds at about 0.85 GiB. System-wide memory peaks were not measured.

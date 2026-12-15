# Reproducibility

## Environment

The experiments used Python 3.11, seed 61 and two computational threads. Install the baseline dependencies in a virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

The encoder environment is recorded in `runs/improvements/requirements.txt`; context-model package versions are listed in the run manifests. A fresh installation of these pinned environments has not been verified.

## Dataset creation and Stuttgart baseline

Install the supplementary dependencies in the project's Python 3.11 environment using `.venv/bin/python -m pip install -r requirements-dataset.txt`. XGBoost on macOS requires the OpenMP runtime (`brew install libomp`).

| Local directory | Files |
|---|---|
| `data/raw/press_conferences/` | The three original exports `vfb_pk_datensatz.csv` (semicolon-delimited), `dataset_bayer_munich.csv` and `dataset_dortmund.csv` (comma-delimited) |
| `data/raw/transfermarkt/` | The extracted [Kaggle `player-scores` version 679](https://www.kaggle.com/datasets/davidcariboo/player-scores/versions/679). The merge script needs `games.csv` and `game_lineups.csv`. The notebook also reads `clubs.csv`, `appearances.csv`, `players.csv`, `game_events.csv` and `player_valuations.csv`. |
| `data/derived/` | Generated `pk_startelf_datensatz.csv`, `squad.csv` and `starting_eleven.csv` |

The original transcript exports are local inputs. The merged CSV is included at `data/raw/pk_startelf_datensatz.csv` and used by the main experiments. From the repository root, run:

```sh
.venv/bin/python src/merge_pk_startelf.py
cmp data/raw/pk_startelf_datensatz.csv data/derived/pk_startelf_datensatz.csv
```

The script resolves its default paths relative to the repository. Use `--pk-dir`, `--transfermarkt-dir` or `--output` to set other locations. The `cmp` check succeeded with the original exports and version 679. The reproduced data contain 245 conferences, of which 244 have eleven distinct starting players across 239 matches. The Bayern record for the 23 May 2026 cup final has no match ID or lineup in this export.

Open [`src/Dataset.ipynb`](../src/Dataset.ipynb) with the `.venv` kernel and run it from top to bottom. Start the kernel in the repository or one of its subdirectories. The first run downloads version 679 if the local Transfermarkt directory is absent. To run it headlessly and save the executed notebook to the ignored `data/derived/` directory, use:

```sh
.venv/bin/jupyter nbconvert --to notebook --execute src/Dataset.ipynb \
  --output-dir=data/derived --output=Dataset.executed.ipynb
```

The notebook evaluates the separate Stuttgart baseline within recorded matchday squads. The earlier notebook used the input row order for tied scores, and that order incorporated the observed starter label. The corrected ranking uses player ID to break score ties. On 52 test matches, ten-match start share now scores 8.327 correct starters and the previous-starters rule scores 7.385. Logistic regression and XGBoost match the previously reported test means and log losses to the displayed precision. These results condition on recorded squads and retrospective fixture information. The time at which those inputs became available for a live prediction is unverified.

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

The [file manifest](provenance/submission_manifest.json) records checksums and verification results for the initial study snapshot in commit `4193efa`. Original data, numerical results and raw model responses retain their recorded values. German transcripts, fixed prompts and language-specific patterns remain in their original wording.

[Archived source snapshots](provenance/historical_sources.zip) correspond to the available experimental source versions. Freeze hashes refer to those versions; the active implementation may have a different hash. A completed baseline run can be replayed, but changed code cannot extend an incomplete historical run. Some early prompt variants lack a complete matching source snapshot, which limits exact reproduction.

## Resources

The baseline final worker took about two seconds with approximately 153 MB peak process RSS. Initial sentence encoding reached about 0.93 GiB. A supplementary timing pilot encoded 72 contexts in approximately 0.33 seconds at about 0.85 GiB. System-wide memory peaks were not measured.

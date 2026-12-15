# Predicting starting lineups from press conferences

This project tests whether pre-match press conferences improve starting-XI predictions beyond previous lineups. No tested method demonstrated the target gain of **0.5 additional correct starters per team appearance**.

Start with the [course paper](Report/Project_Christian_Sinan.pdf). The [study report](docs/STUDY_REPORT.md) documents the original experiments, and the [validation](docs/Validation.md) evaluates availability extraction against the checked transcripts.

| Location | Contents |
|---|---|
| `data/raw/` | Unmodified original dataset, including German field names and transcripts |
| `docs/` | Study report, future research plan and reproduction instructions |
| `docs/provenance/` | File verification and immutable historical source snapshots |
| `src/`, `tests/` | Active Python implementation and regression tests |
| `runs/main/` | Original chronological baseline/text comparison |
| `runs/followup/` | Exploratory ranking and TF-IDF comparisons |
| `runs/improvements/` | Revised rules, recency weighting, sentence embeddings and annotation sheets |
| `runs/context_model/` | Local language-model pilot and subsequent development experiments |

## Run the project

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

See [REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) for model dependencies, revisions and commands. The virtual environment and model weights must be installed separately; saved results can be read without running the models.

The [dataset preparation instructions](docs/REPRODUCIBILITY.md#dataset-creation-and-stuttgart-baseline) cover the PK merge script and the notebook for the separate Stuttgart baseline.

The German transcripts and experiment prompts are used in their original wording.

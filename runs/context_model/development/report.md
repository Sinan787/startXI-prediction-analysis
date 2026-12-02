# Context-model execution fixes and development experiments

29 November 2026. These experiments followed the initial resource/schema pilot. They improved execution and output handling but did not establish reliable semantic extraction or lineup improvement.

## Execution and schema fixes

The 3B model could run once Metal was accessible. The pilot gained explicit CPU/MLX selection, separate run directories, deterministic generation, an immutable manifest and configuration checks at resume. Manifests bind data, source, model, tokenizer, prompt and package versions. File locks prevent concurrent writers; attempts are flushed to disk. An incomplete final log line is saved separately before truncation, while corruption in a committed record is rejected.

The seven original development excerpts all produced complete, parseable JSON, but every answer was `[]`, including known multi-week absences for Meunier and Ryerson. Technical success therefore did not imply successful extraction. An additional CPU diagnostic returned a complete answer after 589 tokens but included a Markdown fence and paraphrased evidence, so strict validation rejected it. That single CPU case is not a full backend benchmark.

Both local tokenizer templates produced literal backslash-n characters at ChatML role boundaries. The active `build_prompt` constructs actual newlines, and a regression test checks this. Correcting the template alone still yielded seven empty lists, so this defect does not fully explain the extraction failures.

## Variants and observations

| Variant | Observation |
|---|---|
| `cpu-01` | Single CPU diagnostic, rejected output |
| `mlx-01` | Metal access, seven excerpts and resume; seven empty lists |
| `mlx-02` | Added German extraction example; seven valid empty lists |
| `mlx-03` | Also corrected ChatML newlines; seven valid empty lists |
| Short status controls without explicit negation examples | Meunier and Ryerson absences detected; both Müller controls wrongly labelled absent |
| Short controls with positive, negated and uncertain examples | All four controls correct |
| `status-01` | 30 name contexts: 15 doubtful, 13 start commitments, 2 none, no absences |
| `status-02` | Context begins at target and stops before next detected person: 18 doubtful, 5 none, 5 start commitments, 2 invalid `out.` outputs |
| `status-03` | Clarified uncertain duration and accepted final period: 29 absences, 1 start commitment |

The last status variant still passed the four short controls. Those are small purpose-built development checks, not an independent estimate of accuracy.

## Actual coverage and errors

Status variants read the same five full development conference files to find historically known names, then classify 30 local mention contexts. They do not perform overlapping full-text generative extraction. Pronoun-only passages and unknown player names can be missed. Speaker and next-game attribution remain explicitly unknown.

Meunier and Ryerson were initially labelled doubtful despite statements of multi-week absence. The last prompt distinguished certain absence from uncertain diagnosis/duration in those known cases. It also labelled this passage `out` without an absence statement:

> Manuel Neuer sen Ulreich Daniel Perz dass wir einfach gemeinsam ja uns gegenseitig pushen wir uns entwickeln und da freue ich mich einfach drauf

This original German quotation shows an unsupported absence claim. Automatically applying all 29 absence labels would propagate such errors. Earlier variants' numerous starting commitments also require human checking.

The final status run summed 18.29 seconds over 30 generations. Resuming `status-03` produced zero additional model calls. Resume with a conflicting `--max-tokens 512` configuration was separately checked and rejected. These are engineering checks, not extraction-quality results.

## Scientific conclusion and further work

Outputs are strongly sensitive to prompt and context. Formal JSON validity and four short correct controls do not establish correctness on original transcripts. Both independent human sheets remain empty; precision, recall, F1 and comparison with human-checked absences remain open. No lineup corrections were generated from the status labels because speaker and temporal attribution were unvalidated.

The twelve reserved extraction-test conferences were not used in these prompt runs. Develop on independently annotated cases, freeze decisions, then evaluate extraction. A predictive comparison must use identical stored B scores and the fixed confirmed-absence ranking rule; the target remains +0.5 correct starters per appearance. Full token-window coverage, complete-conference checkpoints and overlapping-evidence merging remain unfinished.

## Evidence and commands

[MLX manifest](mlx-01/manifest.json) · [MLX raw outputs](mlx-01/attempts.jsonl) · [MLX audit](mlx-01/audit.json) · [CPU diagnostic](cpu-01/attempts.jsonl) · [Final extraction audit](mlx-03/audit.json) · [Final status manifest](status-03/manifest.json) · [Final status outputs](status-03/attempts.jsonl) · [Status audit](status-03/audit.json) · [Four short controls](status_control_final.json)

Use a separate run directory for each configuration. Resume requires the same source, model and prompt:

```sh
.venv/bin/python src/context_pilot.py --backend mlx --run-dir runs/context_model/development/new-pilot
.venv/bin/python src/context_audit.py --run-dir runs/context_model/development/new-pilot
.venv/bin/python src/context_status.py --run-dir runs/context_model/development/new-status
.venv/bin/python src/context_status.py --run-dir runs/context_model/development/new-status --resume
```

The original MLX executions used a process with accessible Metal outside the earlier sandbox. Restore model weights and optional dependencies before execution. [Reproduction details](../../../docs/REPRODUCIBILITY.md)

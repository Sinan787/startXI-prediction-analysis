# Independent annotation instructions

Each person works independently in `person1/annotation.csv` or `person2/annotation.csv`. The 24 original German transcripts are stored once in `texts/`. File names replace the slash in each conference key with an underscore. The existing CSV role values `entwicklung` and `pruefung` mean development and extraction test; these legacy data values are unchanged. Twelve conferences are reserved for later extraction-quality evaluation.

Read development texts first to clarify the schema. Enter one row per relevant statement; distinct statuses may require multiple rows with the same evidence. `start` is inclusive and `end` exclusive, zero-based in the unchanged text. `evidence` must copy the exact original wording. `player_id` identifies the person concerned. Do not inspect actual starting XIs.

The annotation sheet uses `unklar` for unknown player identity; `speaker` values are `trainer`, `reporter`, `moderation`, `unklar` (coach, reporter, moderator, unknown); `next_game` values are `ja`, `nein`, `unklar` (yes, no, unknown).

Statuses are `out`, `doubtful`, `return`, and `start_promise`. `out` means confirmed absence for the next game, including multi-week absence. A question alone does not confirm absence. A past-game statement gets `next_game=nein`. `return` means return to training and does not imply a starting commitment. `start_promise` requires an explicit coach commitment. Mark mentions without definite status too, so missed player references can be evaluated.

Save independent first judgments before discussing differences. Store the adjudicated reference separately. A completely reviewed conference without signals needs a completion row with `status=none`; an empty field still means unreviewed. Keep test texts unavailable for prompt decisions.

No human judgments have yet been entered. Precision, recall, F1, identity accuracy, agreement and the human-checked prediction comparison remain outstanding. `signals.csv` contains machine hypotheses and must not be copied into independent first judgments. The expanded proposed schema is described in the [research plan](../../docs/RESEARCH_PLAN.md).

# Research protocol and remaining work

This protocol describes the prediction study and the planned evaluation of linguistic extraction. The prediction experiments are complete; independent annotation and extraction evaluation remain open. Study decisions were recorded locally, without external preregistration.

## Original prediction study

The primary question was whether adding conference text to lineup history improves the mean number of correctly selected starters. H1 concerned a positive paired D–B difference; H2 specified practical relevance at +0.5 starters per appearance. H3 compared explicit availability signals with mention-only features; H4 compared current with previous-conference text. H3 remains unresolved because original status features stayed zero. H4 was exploratory.

Candidate pools use up to ten earlier documented lineups, with match dates strictly before the current conference. Current target/results are evaluation-only. Player IDs remain strings, list fields are parsed without losing pairing, and integral decimal suffixes are normalized. Missing targets, publication evidence, near duplicates and pool coverage are documented. A no-history appearance yields abstention.

Reference checks include Dortmund's conference on 16 September 2022 before Schalke, using the documented Freiburg XI from 12 August 2022. The pool must contain eleven players, A must score seven, and the intersection must be IDs `35207, 39728, 50512, 100986, 326029, 388198, 581678`. Dortmund's first conference on 10 August 2022 must abstain. A historical plausibility reference over 188 pre-July-2025 appearances with history is about 8.01 starters for repeating the previous XI; it is not the final-test result.

Chronological development windows contain 72 and 89 appearances, with 27 and 99 earlier training appearances. The original final test uses 188 earlier training appearances and 53 labelled Bayern appearances. Fit preprocessing only on training data, keep match perspectives together, compare identical candidate pools and use deterministic ID tie-breaking. Save predictions before outcome aggregation, then report paired differences and approximate block-bootstrap intervals. [Completed methods and results](STUDY_REPORT.md)

## Context-model hypotheses

These hypothesis numbers belong to a separate plan: H1 is extraction quality against rules, H2 is predictive improvement from confirmed absences, H3 compares automatic with human-checked absences, and H4 compares short with longer contexts. Always identify which plan a hypothesis number refers to.

The planned primary model was `mlx-community/Qwen2.5-3B-Instruct-4bit`; a 0.5B CPU fallback is a distinct, weaker variant. Resource/schema pilots are not extraction benchmarks. Record model revision, weights, tokenizer, prompt, source/data hashes, decoding parameters and package versions. Use separate immutable manifests per variant, one heavy worker, checkpointed logs and matching-configuration resume. Full processing requires overlapping token windows, question/answer context, safe complete-conference checkpoints and deduplication of overlapping evidence; these were not completed by the pilots.

The fixed proposed absence rule moves only an explicitly supported, coach-confirmed absence for the next game behind all other candidates, preserving their B order. Unknown or contradictory statements require abstention. Compare B alone, B with automatic evidence and B with human-checked evidence on identical games. The human condition estimates potential for this particular ranking rule, not an unrestricted information ceiling.

## Independent annotation comes first

Use the existing 24 conferences: four development and four extraction-test cases per club. Two people work independently without actual XI access or machine suggestions. Preserve their first judgments, then create a separate adjudicated reference. The twelve extraction-test conferences remain unavailable for prompt selection. Their previous use in other prediction analyses must still be disclosed.

Texts are shared under `runs/improvements/texts/`; independent sheets remain in `person1/annotation.csv` and `person2/annotation.csv`. Blank means unreviewed. A fully checked conference with no signals needs an explicit completion row. See the [annotation instructions](../runs/improvements/ANNOTATION.md).

Annotate exact character evidence (start inclusive, end exclusive), player identity, own/opponent team, speaker, source, speech act, next-game relation, proposition, polarity, commitment, condition, condition resolution and uncertainty. Distinguish training, availability, squad membership, minutes, starting and position. Keep absence certainty separate from uncertainty about diagnosis or duration. Identify pronouns/antecedents, competing people, minimum sufficient context, transcript issues and review completion. Unknown values must be explicit; multiple labels may describe distinct propositions in one passage. Version additions to the original schema without overwriting first judgments.

## Linguistic causes to investigate

Possible explanations include sparse explicit selection information; mostly training/squad discussion; conditional or open decisions; long-distance reference; automatic misunderstanding; redundancy with B; and uncertainty over the replacement even when absence is known. Several can coexist. Frequency alone does not establish a causal explanation.

Record negation and scope, modality, conditions, time reference, shared predicates, questions versus confirmations, pronouns and ellipsis, multiple people, praise, noncommitment, opponent references, quoted third parties, corrections, contradictions and transcription problems. Preserve original evidence. Statements such as “Er wird nicht fehlen” must not be interpreted as absence; training return does not imply a start. Motives such as intentional deception need additional evidence.

Count unique player–proposition pairs per conference, repetitions separately, and the fraction of fully reviewed conferences with next-game information, confirmed absence, explicit start commitment, open conditions or unresolved identity. Report numerator and denominator. Topic shares should use fixed conversational units and a documented tokenizer for any word-based rates. Multiple mentions of the same player are not independent prediction opportunities.

## Extraction and context comparisons

Freeze rules/model variants and compare against the same human reference. Count true positives, false positives and false negatives by status and player, then precision, recall and F1; use “not estimable” when denominators are zero. Report evidence fidelity, speaker/time errors, person confusion, unsupported claims and parse failures separately. Show agreement on detected spans and category agreement before adjudication, including disagreements over negation and commitment.

On development statements, compare four paired contexts with unchanged model, prompt structure and decoding budget: minimal statement; full answer; question plus answer; and question/answer plus necessary preceding reference. Conditions supplied with human-resolved identity/speaker information are assisted diagnostics and must be labelled. Corrected transcripts require a separate version and change log.

## Connect interpretation to prediction

Only after annotation is complete and saved should annotators inspect B ranks and true XIs. For each confirmed absence, record pool membership, B rank, whether it crosses the eleventh-place boundary, the promoted replacement and actual paired hit change. Apply the same rule with automatic and checked evidence. A correct absence below B's selected XI cannot improve this rule; a replacement who also does not start can leave accuracy unchanged.

Diagnostically classify errors outside the pool, ranking errors inside it, mentioned errors and those addressed by verified statements. Historical lineups alone cannot establish that the wider public already knew a fact: that requires additional timestamped external evidence.

## Club comparisons and final confirmation

Compare frequencies and predictive effects descriptively by club and season, retaining absolute counts. Dortmund/Stuttgart overlap in 2023/24 and Bayern/Stuttgart in 2024/25; there is no fully simultaneous three-club comparison. Club, coach, season and source are partly confounded. Do not rank coaches' openness from this small corpus.

Freeze schema, model, prompt, context, failure handling and ranking rules before opening extraction-test labels. For a new predictive confirmation use unseen later matches or live predictions saved before XI publication. Known development data and the original Bayern final test cannot provide an independent test for variants designed after those results were inspected.

Deliverables are two independent annotations, a separate adjudicated reference, a frozen sample/schema/model manifest, raw outputs, error counts, context comparisons, per-game predicted IDs and paired predictive differences with approximate intervals. The first unfinished unit is independent reading of the twelve development conferences. These are proposed tasks, not results already obtained.

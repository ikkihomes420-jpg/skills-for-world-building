# V2 operating contract
Run from the skill folder with Python 3.10+ and jsonschema 4.18+ (scripts/requirements.txt). On Windows substitute py for python. Use UTF-8. Commands read files and emit results to standard output. Keep reports outside canon. Save output to a fresh path if needed. Exit 0 means the selected check succeeded, 1 indicates findings, 2 indicates an input or invocation problem. The bundle validator can also return 1 for schema errors.

## Start or migrate
Copy templates/language-bundle-template.json for an empty draft. The missing inventory and corpus warnings are intentional. Use examples/pier.json and examples/pier.csv for runnable data. The CSV template has headings only. Keep the JSON as authority when a flat CSV would lose multiple senses. To migrate, copy the original, preserve IDs, map provisional to proposed, move legacy exception to exception_reason and recover its approval from decisions or use open. Use homonym_group only for documented homonyms sharing a group. Update the CSV configuration explicitly if allowing duplicates. Keep test IDs T-, sense IDs S-, decisions D- and examples EX- distinct. Update references together. Convert phoneme strings to ID records, expand syllable slots, add gloss keys and typed tests. Keep earlier notes intact. Compare counts and relations after reloading. Change schema_version and release.bundle_schema_version together. Legacy 1.1 remains readable by validate_language_bundle.py. Keep unsupported constructions in the reference grammar.

## Checks and commands
Run both lines for a structured release. The first validates structure and references. The second evaluates executable claims.

    python scripts/validate_language_bundle.py examples/pier.json --strict
    python scripts/generate_language_report.py examples/pier.json
    python scripts/audit_conlang.py examples/pier.csv --config templates/phonology-audit-config.json --strict --json
    python -m unittest discover -s tests -v

All commands below use python scripts/NAME.py examples/pier.json. Inspect schemas/bundle.schema.json and the example before editing data. This schema describes the core record shapes. Procedural checks cover additional constraints.

| NAME | Contract |
|---|---|
| generate_words | Add --seed 19 --count 100. Weighted syllable templates and phoneme generator_weight, optional slots at 50%, inclusive syllables range, up to 100 attempts per requested form on average. Preserve settings, seed, Python version and rejection counts. Curate results in templates/generation-validation-log.yaml. |
| validate_phonology | Headwords use phoneme symbols, with longest match, Unicode normalization, literal forbidden substrings and whole-word syllabification. Transliterate to this layer first if spelling differs. Reports lexical type segment counts. |
| apply_sound_changes | Uses history.forms and history.changes in unique integer order. Arrays input and output contain literal tokens. Empty output deletes. Optional left and right match one adjacent token, # marks word edge. Each rule scans the prior string once with leftmost nonoverlapping matches. Use space-separated tokens for multigraphs, otherwise one Unicode code point per token. Separate from general rewrite_rules. |
| generate_paradigms | One paradigm per approved POS. Each cell permits prefix, suffix and overrides keyed by lexeme ID. Empty object gives bare stem, null blocks the cell. Review derived boundaries separately. |
| compare_languages | Counts correspondences in prealigned pairs of space-separated token strings. Use ∅ for a gap. Does not infer cognacy. |
| validate_etymology | Checks directed parent to child edges for IDs, endpoints and cycles. Declare external_ids for other stages. Use distinct IDs across dates. Manually check chronology and claims. |
| audit_lexicon | Checks unique IDs, normalized collisions and approved evidence. |
| validate_glosses | Checks transparent segmentation, matching word and boundary sequences, and uppercase gloss keys split on dots. Use human review for fusion, nonconcatenative morphology and nontransparent alternations. |
| audit_corpus | Reports distinct IDs linked, unused and unknown. This measures annotation coverage. |
| run_regression_tests | Exact comparisons for form legality, history output, complete paradigm and stored translation snapshots. An empty test list fails. Translation meaning requires an independent reading. |
| export_dictionary | Markdown of approved senses, sorted by headword code points after case folding. Inspect local collation, markup and permissions before publication. |
| generate_language_report | Combines phonology, lexicon, corpus, gloss, etymology and regression results. Run the other commands for untested cells, correspondence sets and historical forms. |

## Supporting records
Record position and frequency in templates/sound-profile.csv, variation in templates/varieties.csv, place-name history in templates/place-names.csv, authority in templates/source-register.csv and production readings in templates/performance.csv. Link to templates/world-events.csv by stable community and location IDs.

## Release review
Use templates/readiness.csv. Review unresolved constraints, pronunciation, legal exceptions, novel stems, held-out interpretation, social plausibility, source permissions and intended medium. Record failures and sample limits. Keep skill version, bundle schema and fictional language version separate. For a release retain source snapshot, generated views, decision ledger, version, known issues and a tested restoration path. Reimport into a fresh copy and compare IDs, rule order, Unicode forms, senses and relations before claiming interchange.

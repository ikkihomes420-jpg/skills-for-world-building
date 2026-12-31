# Conlang Project Scales and Delivery Standards

Use this reference when deciding how much language architecture the request actually needs. Do not impose a full reference grammar on a user who needs ten coherent place names; do not treat a list of names as adequate when the user needs dialogue, translation, or a historical family.

## Maturity scale 2.0

These entry ranges are optional planning estimates. Demonstrated use determines the level. Record evidence and limitations for each axis in templates/readiness.csv. Mark untested abilities unknown. Treat historical depth, dialects, family reconstruction and script development as separate assessments at any level. Preserve legacy scale labels on earlier decisions.

| Level | Suggested entries | Demonstration |
|---|---|---|
| 0 Concept | 0–25 | Compare two design choices against a brief and identify a test scene |
| 1 Naming or fragment | 25–200 | Derive unseen names or bounded phrases, give pronunciation and state limits |
| 2 Basic dialogue | 200–750 | Handle a conversation, question, refusal and repair with recurring vocabulary |
| 3 Functional | 750–2,000 | Complete unseen everyday tasks and explain ambiguities without recurring gaps |
| 4 Literary | 2,000–5,000 | Sustain contrasting narrators, figurative meaning and reference across scenes |
| 5 Advanced naturalistic | 5,000–10,000 | Explain variation, productivity and opaque constructions with coherent evidence |
| 6 Extensively documented | 10,000+ | Independent use of grammar, dictionary, analyzed corpus and reproducible release |

For specialized projects define an equivalent demonstration consistent with the brief. Assess conversational performance, grammatical and lexical coverage, translation fidelity, pronunciation, historical consistency, genre diversity and documentation separately. State denominator and sample for every metric. A release requires review of unresolved blockers within its promised scope.

## Completion Gates

Before calling a level complete, meet its gate. A larger word list cannot compensate for a missing grammatical or testing foundation.

| Gate | Ask | Evidence |
|---|---|---|
| **Coherence** | Do all forms obey the declared sound, writing, and morphological rules? | Audit output and derivation traces. |
| **Coverage** | Can the language perform the communicative tasks promised in the brief? | Corpus texts, translation tests, gap log. |
| **Documentation** | Can another reader infer why forms behave as they do? | Canon, tables, examples, abbreviation key. |
| **Productivity** | Can the system generate a new, well-formed item without an ad hoc decision? | Novel forms traced through stated rules. |
| **Revision safety** | Can a later change be tested against existing material? | Stable IDs, corpus suite, change log. |
| **Historical plausibility** | If claimed, do opaque patterns have a timeline or socially motivated source? | Change ledger, etymology evidence, contact notes. |

## Choosing the Next Upgrade

Raise the level only when the intended use demands it. If users request “more depth,” identify their immediate bottleneck.

| Symptom | Upgrade first | Avoid |
|---|---|---|
| Names sound inconsistent | Phonotactics, word-shape distribution, and orthography | Inventing grammar the project will never use. |
| Translation feels like English with substitutions | Syntax, semantic ranges, discourse conventions, collocation | More inflection without a use case. |
| Paradigms look impressive but cannot make text | Clause syntax, function words, corpus testing | Adding another morphology dimension. |
| The language feels randomly complex | History, analogy, contact, register, and lexical strata | Random “irregularity.” |
| Revisions keep breaking earlier work | Canon versioning, IDs, change log, audit script, regression corpus | Retconning silently. |
| Daughters do not look related | Ordered sound changes, cognate sets, morphology inheritance | Ad hoc word replacement. |

## Upgrade Procedure

1. State the current project level and the target level.
2. List what already satisfies the target gate and what is missing.
3. Upgrade the missing subsystem with examples and tests.
4. Record every compatible change in the canon and regression log.
5. Stop when the target use case works; reserve further development for a new scope decision.

# ANIMUS semantic understanding research track

Status: experimental implementation, no claim of comprehensive language competence.

The first two BR-001 matrices showed an important intervention tradeoff:
relationship lesion changed the winner 15/20 before the lexical episodic
pressure change and 0/20 afterward. Memory lesion changed the winner 0/40
and then 10/40 respectively. All 96 successor model turns were acknowledged;
13 differed from raw model output. Delivery is not a quality metric.

Sensus preserves the authenticated speaker and raw admitted percept.
Mnemosyne retains canonical source-bound memories; derived semantic
interpretations are disposable and read-only. Noesis can distinguish
agreement, conflict, uncertain possibility, different entity/tense and
unresolved syntax; it must not infer truth from similarity. Expression
can retrieve explicitly related claims without treating an assertion,
reported belief or prior speech as factual truth. The existing ten-organ
ownership model remains intact. No parallel planner is introduced.

The first implementation is a restricted English proposition interpreter:
subject, predicate, object, polarity, tense, modality, attitude holder,
speaker and provenance. It abstains on compound/nested scope or ambiguous
reference rather than guessing. This does not resolve general English,
irony, implicature, conversational deixis, temporal chains or causal
world models. Its normalization dictionary is a research baseline.

The live focused projection can admit structurally related candidate
memories from its existing ownership-filtered working set. An explicitly
supplied local embedding provider can also score that working set.
No new storage access or persistent learned state is added. The default
runtime does not yet invoke embeddings automatically. Learned retrieval
must beat lexical baselines under independent tests before adoption.
The real local embedding experiment uses the existing LocalOllamaEmbeddings
adapter, records model metadata and raw candidate scores, and never equates
similarity with truth. The sixteen authored contrast cases are in-sample
diagnostics, not held-out validation.

## Research gates

Semantic scope must be source-bound; no external proposition becomes
Pretorius's belief automatically. Evaluate multi-party attribution,
negation, modal/temporal scope, polysemy, coreference, paraphrase and
counterfactuals on independently frozen held-out cases, including unseen
domains and difficult lexical distractors. Record abstention and false
attribution separately. Then evaluate causal effects in matched actual
world experiences and compare the existing recurrent controller, simple
lexical baseline and hybrid semantic candidate with lesions and restoration.
Do not alter policy weights based on the initial fixture observations.
MINIMUS portability target: compact typed claim representation, cached
vectors or small distilled encoder only if comparative evidence justifies
the cost. Preserve source IDs, bounds, and uncertain states.

## Discourse and actual brain retrieval, stage 2

Initial run 46743485840: lexical unique top 5/16, actual Nomic embedding
unique top 12/16, restricted proposition interpretation 12 supported cases
correct, 4 expected abstentions. These authored diagnostics do not establish
independent generalization. Regression run 46743485631 passed 660 tests,
307 skipped.

Stage 2 adds bounded copular question interpretation and same-speaker
singular neuter anaphora resolution. It uses only eligible working-set
source records and retains the original utterance and evidence class.
A unique antecedent is a hypothesis, not certainty. Multiple candidate
entities, missing antecedents, unsupported clauses, and relative time
without an anchor abstain. No chronological ordering is inferred from
salience. The reference hypothesis only affects retrieval; it does not
change stored claims or policy weights. Explicit host embedding injection
is now supported by the brain and chassis frame API. No automatic model
requirement is introduced into the certified baseline or MINIMUS.

The new cold-reopened brain experiment measures target and near distractor
presence in baseline and learned frames, with identical-state restoration.
A successful embedding match is not a demonstrated correct interpretation;
negated statements and lexical near-misses are intentional distractors.

## Stage 3: explicit event roles and retrieval interface

Run 46750260404: all six targets were in the cold-reopened working set.
Baseline selected 1/6, embeddings selected 3/6; each admitted one near
distractor. Regression run 46750260233 passed 664 tests with 307 skipped.
Review of raw frames found irrelevant design-description competition and
failure to retrieve hunger, appointment and argument cases. Stage 3 does
not retroactively replace those results.

The restricted event parser adds agent, patient, verb, active/passive voice,
negation, modality and tense for a bounded inventory. Unknown participants,
unsupported relative clauses, or ambiguous constructions abstain. No
causal inference or independent belief update is implied. Event comparisons
preserve participant direction and do not assert events actually happened.

The explicit source-aware retrieval adapter removes verified testimony
wrappers for similarity only and excludes design/reference material from
that encoder candidate pool. It does not change the subject frame's source
language or stored memory. Nomic's model card specifies search_query and
search_document prefixes (https://huggingface.co/nomic-ai/nomic-embed-text-v1.5).
Compare raw, normalized and normalized+prefixed inputs on the original six
cases and six new authored cases with the same fixed 0.70 threshold. Record
all scores, distractors, restoration, and event comparisons. No automatic
adoption or claim of held-out generalization. MINIMUS retains the compact
symbolic path and does not require an embedding model.

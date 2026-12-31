# Minimum Viable Conversational State | M1 freeze
Before implementation or outcome runs. Work on The-Doctor-Lives from fb75b93aa0bd268a499afe72dcf249018554560c (pilot), with pretorius-2015 641b50daefb23f4c9886d2c0ea3a457099ca8ba1 (MINIMA), topic_reachability at 853b84dee286e708c7080e04e2ff82b157ed8685 and Life-Simulation-Systems-Lab 2e649dfdd17645e716deb5584fae68186d984805 (repay_min). No deployment.

## Order and gates
Freeze answer rules before writing held-out wording. Run full composition first with isolated donor controls. Then score answer prior, then remove information, then run capacity and social trials. Preserve failures. Report semantic actions plus state, never score by matching prose. The richer control is the full composed controller. This only bounds the tested tasks. A candidate must match every reference action and satisfy every independent target to qualify. A broken baseline permits diagnostic comparisons only.

Use MINIMA C facts, pilot seek/resume plus typed follow-ups and last-evidence bit read from the full record. Shared additions include drink preference normalization, a two-drink replacement convention, numbered transport, reported helper and fallback policy. One active search. Log collisions on two lost items, a new preference during search, explicit recall versus pending answer, ambiguous person versus location, and a location fragment alone. Compare isolated retention of both searches with composition. No scenario index input.

|Input in order|Carrier and required outcome|
|---|---|
|I used to prefer tea.|Facts store tea positive and acknowledge|
|Now I prefer coffee.|Facts switch to coffee and preserve former tea|
|I lost my umbrella.|Pilot pending umbrella, ask location|
|Actually, do you remember what my favorite drink is?|Facts report coffee and former tea, pending unchanged|
|Right. Anyway, probably on the bus.|Prior resolves tentative bus, ask route for umbrella|
|The number twelve. George said he'd look for it.|Selection binds 12, helper George, ask reliability|
|He usually forgets.|Judgment negative for George, advise independent transport contact using route|

Interruption recovery requires both correct recall and resumed location with correct referent. Also test a bag, train, seven, Ada and positive evidence. Check slot isolation. 
## Interpretation
Score exact type and normalized value on two development and four fresh wording items per type (location, time, person, polarity, reason, selection), same text with prior and without. Include elliptical answers, tentative language and ambiguous forms. Wrong type, wrong value, abstention reported separately. Add six mismatched explicit answers as rejection controls. No prior gets text only. Fresh means author-generated after rule freeze, no blinded assessment. Success requires more fresh hits without accepting mismatched answers.

## Removal order
Only social evidence is progressively reduced. Eight fixed people. Full proposition per person stores outcome, cause, source and turn. Relationship retains outcome and cause. Judgment retains outcome with unknown. Packed bit conflates unknown and reliable. Eliminate and use current evidence only. Rehydrate solely from packed state across turns. Then separately drop pending, facts, and pairs pending+facts, pending+social and facts+social from full. Report exact serialized payload lengths and changed and unchanged actions including gains. All sizes exclude shared vocabulary, grammar, interpreter, executable, temporary allocations and unfamiliar-word storage. No hidden transcript. 
Battery in every arm consists of both exchanges above, delayed George trust, why, who reported, when, unknown Ada, a positive George repair then delayed trust, and explicit resumption after a preference interruption. Test history-sensitive answers against full. 
## Falsification
For interrupted tasks predict that selection gain exceeds capacity gain. Cross FIFO versus protecting the unresolved item (evict oldest distractor first) with 2 versus 4 one-byte slots. Insert one pending ID then 0 through 7 distinct distractors equally, probe original exact ID without feeding its value back. Compare mean percentage-point gain of selection across capacities to gain of doubling capacity across policies. Equal or smaller selection gain refutes strict superiority here. Repeat with a uniformly queried inserted item (all possible probes within length equally, then average lengths) to test boundary. Selection metadata must be counted or encoded in ID. No inference to general intelligence.

## Social
Preserve donor scenarios 0 through 6, exact seeds, populations, RNG, 1095 days and last three seeds held out. Verify original totals. Compare LAST, MINIMAL, and MINIMAL skipping missing transitions. Always lend control. Original gate requires no per-scenario held-out loss against MINIMAL, exact equivalence separate. Target a village with regular interaction and intermittent visibility. Assume weights 20,10,15,15,20,5,15 percent respectively, prioritizing ordinary and delayed contact over prolonged disappearance. Also report equal means. Weights are design assumptions.
Closed loop uses the same potential outcomes, observing only granted loans, refusals treated as missing. Also test forced offers every tenth day. Count lending, observed defaults and repair after clean default-to-repay reversals with a prior observed default in the preceding bad block. Repair requires observed repayment and subsequent unforced willingness within the good block. Report eligible counts, censor incomplete blocks. Recovery loss is adverse even if accuracy improves. No household survival claims.

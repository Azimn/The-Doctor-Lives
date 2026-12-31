# Minimum Viable Conversational State | M1 results

**No minimum established.** The combined controller retained one interrupted search and a corrected drink preference. It lost a second search. Every reduced arm failed at least one registered target. The comparison is against a richer record within this small controller. Equivalence to an advanced conversational system remains untested.

[Protocol](PROTOCOL.md) committed at 1429a53 before runs. Answer rules froze at 0823eeb before fresh wording. [First run](results/initial.csv) passed 14/24. An internal period after “Right” stopped both location parses, cascading into the follow-ups. Splitting punctuation before the frozen location interpreter brought the development battery to [24/24](results/compose.csv). All removals use that repaired baseline. These are exposed development checks. The repair is outside the standalone answer evaluation.

## What actually ran

The C bridge calls MINIMA mode 3 and uses the donor LAST packed bit operation. The Python adapter reconstructs pilot pending state, calls seek/resume and uses its location question. Only the returned image survives. Full records project their last outcome through the same binary operation. The final recommendation uses evidence from the current turn. Only the delayed probes force retained social information to matter.

|Turn|Required change and carrier|Initial|Repaired|
|---|---|---|---|
|U1|MINIMA stores tea|pass|pass|
|U2|MINIMA switches to coffee, marks tea negative|pass|pass|
|U3|Pilot opens umbrella search|pass|pass|
|U4|Drink query returns coffee and former tea without closing search|pass|pass|
|U5|Typed answer binds tentative bus to umbrella and asks route|repair|pass|
|U6|Selection and clause parser bind 12 and George and ask reliability|repair|pass|
|U7|Negative evidence updates George, contact policy uses route, closes search|repair|pass|

Inputs, semantic expectations, actual generated speech, post-turn slots and images appear in the linked CSV. The bag/train/Ada exchange changes the action to coordination. Both interruption pairs recovered after the fix. Explicit drink recall gets priority over fragments. No social cross-write appeared in the George/Ada probe.

[Conflict probes](results/composition.txt) show an actual regression. Pilot alone closes coat and resumes bag. Composition overwrites bag, lacks a found-item handler and resumes coat. Explicit resume after a train answer erases the route question. “May” triggers repair during location search. A free-standing bus answer also triggers repair. There is no general conflict resolution.

Shared additions carry real work. A closed pair of drinks lets negative stand for former, which is unsafe for general dislikes. MINIMA volunteers anatomy twice. A numbered-transport schema binds selection and a reported helper only together. A fixed pronoun convention and a fallback rule connect forgetfulness to independent contact. No general coreference, temporal reasoning, transport knowledge or planning emerged. Only location, selection and polarity run inside the dialogue. The other three types run in the standalone interpreter.

## Answer interpretation

[All pairs](results/interpret.csv). Each cell counts exact type and value. Fresh wording was authored by the experimenter after freezing rules. The same surface “Seven” needs two different types. Explicit mismatch controls were rejected 6/6 with the prior. The text-only recognizer identified all six explicit types but has no pending question against which to reject them.

|Type|Dev without / with, of 2|Fresh without / with, of 4|Remaining prior errors|
|---|---|---|---|
|Location|2 / 2|1 / 3|Just outside the school|
|Time|2 / 2|1 / 3|A quarter past four|
|Person|1 / 2|1 / 3|It was my cousin Ben|
|Polarity|2 / 2|1 / 3|Absolutely not|
|Reason|2 / 2|1 / 2|Fatigue, and article lost from The roads froze|
|Selection|1 / 2|1 / 3|Whichever costs less|
|Total|10 / 12 of 12|6 / 17 of 24|Six abstentions and one wrong value|

Without the prior all 18 fresh misses were abstentions. No wrong-type outputs occurred. The small test passes the registered improvement criterion. Candidate vocabulary and rules are hand built. Reason fallback accepts arbitrary multiword fragments, so rejection outside these controls is unresolved.

## Removal results

All storage figures here and in raw logs refer to packed persistent payloads unless explicitly labeled as harness or table sizes. They exclude shared vocabulary, grammar, interpreter, executable, temporary processing memory and unfamiliar-word storage. Unknown names are unsupported. The full image contains 128 bytes of native MINIMA state including inline noun slots, five pending fields, eight four-byte social records and one turn counter. The counter wraps after 255. This is one ABI and one allocation scheme. Zeroed and unused fields count.

|Arm|Bytes|Saved vs full|Pass /24|Changed actions vs full|
|---|---:|---:|---:|---|
|Full|166|0|24|None|
|Relationship|149|17|22|U10 source, U11 turn|
|Judgment|141|25|21|U9 cause through U11|
|Bit per person|134|32|20|U9 through U12 including unknown Ada|
|Current evidence only|133|33|17|U8 through U11 and U14 delayed repair|
|Drop pending|161|5|9|U5 to U11, B5 to B7, R3|
|Drop facts|38|128|18|U4, B4|
|Drop pending and facts|33|133|5|U4 to U11, B4 to B7, R3|
|Drop pending and social|128|38|8|U5 to U11, U14, B5 to B7, R3|
|Drop facts and social|5|161|11|U4, U8 to U11, U14, B4|

All unlisted actions stayed the same. [Failures including state checks](results/ladder.txt) distinguish missing writes from wrong replies. Current evidence preserved both immediate recommendations and regained the unknown response by default. U7 and B7 then failed delayed state checks. The bit preserved delayed trust and repair but treated unknown Ada as reliable. Dropping facts preserved location handling but lost recall, breaking full interruption recovery. Paired drops gave no complete compensation. Source is constant and cause duplicates valence here. Removing their read paths measures this implementation, with no proof those fields require separate storage.

## Falsifiable claim

If protecting an unresolved item yields no greater average gain than doubling slots, selection superiority fails for that query distribution. [Crossed test](results/capacity.csv) encodes protection, key and value in each slot. Scores average lengths 1 to 8 equally.

|Query|FIFO 2|FIFO 4|Protected 2|Protected 4|Selection gain|Capacity gain|
|---|---:|---:|---:|---:|---:|---:|
|Pending|25%|50%|100%|100%|62.50 pp|12.50 pp|
|Uniform|55.45%|81.73%|55.45%|81.73%|0 pp|26.28 pp|

The general claim fails under uniform access. Protection helps when the future target is predictable. This is a synthetic retention test with the relevant item marked at insertion.

## Repayment and repair

[Raw counts](results/social.csv) include both splits. Each held-out cell has 611,010 opportunities. The original sampled stream, 210 restart checks and reference totals reproduced. Open scores measure prediction of latent tendency. Closed scores measure agreement of actual offers with that tendency. N combines LAST and missing-neutral four bits because their outputs matched on every step in every mode. O is original four bits.

|Scenario|Weight|Always open %|N open %|O open %|N closed %|O closed %|
|---|---:|---:|---:|---:|---:|---:|
|Repay|20|100|100|100|100|100|
|Default|10|0|99.91|99.91|99.91|80.00|
|Reversal|15|50.24|93.39|93.39|50.59|80.24|
|Reverse direction|15|49.76|93.36|93.36|50.59|80.21|
|Delayed|20|50.24|74.25|74.31|50.35|68.66|
|Absence|5|0|99.91|50.14|99.91|40.18|
|Noisy|15|50.24|75.27|75.31|50.03|66.68|
|Equal open mean||42.92|90.87|83.77|||
|Village open mean||52.58|89.14|86.67|||

The assumed village weights downweight prolonged absence. Raw counts yield 83.77471% for O. **Original gate unchanged.** Both N variants lose 363 delayed and 260 noisy predictions versus O. Only O preserves the original history policy. The newest observed sign has weight 8 versus at most 4 for all older terms combined. Skipping missing inputs makes the newest observed sign decisive forever until new evidence arrives.

|Clean reversal, each direction separately|Eligible recoveries achieved|Observed defaults on perpetual default|
|---|---:|---:|
|N ordinary|0 / 558|558|
|O ordinary|20,088 / 20,088|122,202|
|N forced every tenth day|20,088 / 20,088|61,380|
|O forced every tenth day|20,088 / 20,088|122,760|

Eligibility depends on actual lending. N stops sampling after the first default, so later bad blocks produce no observed default and cannot enter the denominator. Both directions had 20,088 possible clean opportunities each. Forced retries restore repair at substantial cost. Neither policy is promoted. No household economy or delayed settlement was modeled. Missing means no observation.

## Reproduce

Use Linux x86-64, Python 3.12, GCC 14 and Git with access to the three repositories. From this branch in research/mvcs, use full clones of pretorius-2015 and Life-Simulation-Systems-Lab containing the pinned revisions. For example, with sibling repositories, run

~~~sh
python3 prepare.py ../../../pretorius-2015 ../../../Life-Simulation-Systems-Lab
sh run.sh
sha256sum -c outputs.sha256
~~~

prepare.py extracts pinned source with git show, normalizes trailing whitespace and verifies donor hashes. The experiment was run with GitHub-fetched copies matching donors.sha256. The clone extraction step requires local clones. run.sh regenerates intermediate files in this directory including first.py and initial.py, then removes those two temporary files. Use a clean checkout. Compare deterministic outputs on the stated ABI. Social mode codes 0,1,2 denote open, closed, forced. Policy codes 0,1,2,3 denote always, LAST, original, neutral. Scenario order follows the table. The next discriminating test is a second simultaneous search with explicit closure, conflicting answers and independently authored phrasings.

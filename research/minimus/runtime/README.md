# MINIMUS native lifecycle research build (RT-N01 through RT-N07)

**Not the finished ten-organ engine.** This executable independently initializes a disposable cartridge from an authenticated, frozen reference database and migrated MINP0001 envelope, performs original bounded recurrent replay, executes the quiet one-tick original waking heartbeat, inspects and persists state, and exports the current neural envelope. It now also acquires neutral, source-verified acknowledged local self-perception through the original autobiographical and recurrent learning pathway (RT-N06). It does not yet admit general world/user experience, select recollection, dream, generate situated decisions or authorize motor effects. It refuses a heartbeat when the original would require unported deliberation. There is no renderer or network dependency in these paths. The existing all-ten hybrid assembly is retained as the behavioral comparison target.

## Build

A little-endian IEEE-754 host, C99 compiler, SQLite with JSON functions and development headers, standard C/math libraries, and make. Tested Linux x86-64 GCC 14.2 and Clang 17. POSIX exclusive initialization uses hard-link publication and directory fsync. Other systems are unqualified. Build from this directory:

```sh
make CC=gcc
```

Only the release binary is needed at runtime, with its linked native libraries. `make controls` additionally builds a fault-test binary and the previous native neural oracle; those are not release binaries.

## Native commands

The operator must provide a frozen, coherent, verified original DB and a corresponding MINP0001 neural envelope from the original checkpoint. Existing `min001/durable.py import` is the upstream offline NPZ migration tool (Python is needed for that migration, not for the native runtime). Prepare a single consistent snapshot of a closed original SQLite database, including WAL recovery if applicable. Never run this research executable on production state or operate the original host on the new native cartridge. The two source artifacts must belong to the same individual/checkpoint; this runner verifies structural integrity and envelope digest, not the full cross-artifact custody relationship.

```sh
./build/minimus-lifecycle init NEW.sqlite3 FROZEN.sqlite3 START.minp EXPECTED_SHA256
./build/minimus-lifecycle inspect NEW.sqlite3
./build/minimus-lifecycle heartbeat NEW.sqlite3 wake-001 PRIOR_WAKING_TICK
./build/minimus-lifecycle advance NEW.sqlite3 replay-001 PRIOR_NEURAL_TICK OPERATIONS.mint
./build/minimus-lifecycle export NEW.sqlite3 > RETURN.minp
```

The `advance` input is the existing MIN-001 `MINT0001` text operation format (engineering replay, not a user message or world receipt). The caller provides the prior canonical waking or neural tick from `inspect`, respectively. A request ID must be unique across both operations; repeat an identical ID, prior tick, and input only to recover its existing receipt. An existing target is never replaced by `init`. On an interrupted or uncertain publication, inspect the target; if missing, repeat initialization from the frozen inputs. The `attach` command initializes an explicitly disposable, already-copied original DB in place. Its syntax is `attach DB MINP EXPECTED_SHA256`. Do not supply a live original DB. A failed or interrupted initialization may leave an unreferenced `.minimus-init.*` staging file; remove it only after confirming no active process owns it. Export stdout contains binary MINP bytes, not JSON. Do not redirect to an existing valuable file.

## Evidence reproduction

Use original reviewer source kit and a separately preserved IP-N02 developed scratch state, not the enclosed archive as a data source. Assertions enabled; Python and its reference dependencies are offline test/oracle dependencies only. The evidence archive contains no cognitive database, original NPZ, operation stream, or donor content.

```sh
make CC=gcc all controls
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
python test_rt_n01.py --root KIT --state FROZEN_STATE_DIRECTORY --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault --legacy build/min001-oracle --out NEW_REPLAY_TRIAL
python test_rt_n02.py --root KIT --state FROZEN_STATE_DIRECTORY --fixture NEW_REPLAY_TRIAL --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault --out NEW_WAKING_TRIAL
python test_offline_linux.py --exe build/minimus-lifecycle --fixture NEW_REPLAY_TRIAL --out NEW_OFFLINE_TRIAL
```

The frozen state used for the published heartbeat harness has 33 entries, waking tick 9 and neural tick 8. The harness is deliberately pinned to that developed scenario. The offline test requires libseccomp on Linux; the deployed runtime does not. All output directories must be new. Repeat with `CC=clang BUILD_DIR=build-clang` and separate scratch paths. The test oracle builds the documented MINP format from the original loaded network, rather than executing the upstream migration command. It compares actual native output against both the unchanged MIN-001 CLI and the original Python neural oracle.

## RT-N03: native Expression custody and original state fingerprint

```sh
./build/minimus-lifecycle fingerprint NEW.sqlite3
./build/minimus-lifecycle speech-source-digest FROZEN_SPEECH.sqlite3
./build/minimus-lifecycle speech-import NEW.sqlite3 FROZEN_SPEECH.sqlite3 EXPECTED_JOURNAL_SHA256
./build/minimus-lifecycle speech-status NEW.sqlite3 DELIVERY_KEY
```

Engineering operations only, not new experience or generated speech. The original state fingerprint is separate from the neural checkpoint digest. Import only an immutable, verified, coherent original journal belonging to the same individual/checkpoint, after original schema migration. Journal SHA-256 is the domain-separated rowid-ordered JSON scalar stream, not a file hash; record it independently from the trusted frozen source. Import creates the original emissions schema once inside the cartridge transaction, validates and copies exact rowids and values, checks the copy and unchanged original cognitive digest, refuses existing journal or incorrect digest, and never re-emits or admits speech. Uncertain records remain uncertain; NULL timestamps, UTF-8 and embedded NUL are preserved. Status uses the same read snapshot as the checkpoint. It is not an admission grant. Common executable reuses canonical SHA-256 instead of linking OpenSSL; historical component builds retain their prior path. RT-N03 structural qualification passed; RT-N06 separately qualifies acknowledged local self-perception. Genuine subject-owned speech generation and generalized experiential admission remain open.

## Embedded first-person matcher

Default builds compile pinned, checked-in PCRE2 10.46 source under `../vendor/pcre2`, preserving its upstream license. The runtime links only the static 8-bit library, without JIT or duplicate Unicode tables. The engine's pinned Unicode 15.1 class projection remains authoritative. `make PCRE2_MODE=system BUILD_DIR=build-system` is a research-only comparison. A CMake build tool is required at compile time, not runtime. Matching has a 1 MiB charged allocator ceiling, 512 KiB match heap limit, existing match/depth limits, and a separate bounded projection buffer. See [embedded matcher evidence](EMBEDDED-MATCHER-EVIDENCE.md) for passed build/dependency and scoped lexical parity qualification.

## Whole-cartridge custody (RT-N05)

Every new cartridge is sealed in the same transaction as native initialization. Subsequent operations validate the seal and atomically update it with the checkpoint, request ledger, speech journal and original canonical/auxiliary data. The custody digest covers table schema and rowid-ordered type-tagged scalar values, including original memory timecodes and retrieval audits. The checkpoint BLOB is separately validated by the existing full neural hash and format checks. This is integrity against unintended state drift, not cryptographic proof against an attacker who can rewrite the entire database. No second clock or subject ledger is introduced.

An existing unsealed RT-N01/N04 cartridge is not silently adopted. Preserve an immutable source and verify lineage independently, obtain the expected custody fingerprint from the trusted frozen copy with `custody-preflight`, then run `seal LEGACY_DB EXPECTED_CUSTODY_SHA256` on a disposable copy. A mismatching or already sealed cartridge fails closed. Normal operations require a valid seal. This explicit migration changes operational metadata only, not canonical experience.

## RT-N06 acknowledged local self-perception acquisition

`minimus-lifecycle hear-ack DB DELIVERY_KEY` selects an existing acknowledged record in the verified, sealed cartridge journal. It accepts no caller-supplied subject text, event kind, appraisal scalars or authority token. The cartridge must have the original laboratory ownership marker. First admission requires matching waking and neural clocks, an unused source, valid first-person language and no open concern (the original would then require unported deliberation). It derives the exact original self-perception wording or original withheld-content fallback, records the event, autobiographical memory, timecode, classification and canonical history, updates neutral experience needs and due commitments, processes the admitted words with the original 4096-neuron legacy encoder/step, and atomically commits the checkpoint, request receipt and custody seal. Exact replay returns prior IDs without repeating the experience. UTC audit metadata has seconds resolution; it is never conscious input. No speech is emitted by this command, and no raw input, autonomous renderer, situated decision, complete retrieval/policy scoring or generalized source authentication is claimed. Only the trusted frozen source migration supplies acknowledged receipt custody. An open concern, stale receipt, preexisting original memory without a native request, or other unported branch fails closed. Qualification scope is the neutral acknowledged local-emission acquisition path, not full Expression or full M2.

## RT-N07 memory measurement

[Qualified memory optimization](RT-N07-EVIDENCE.md) eliminates redundant checkpoint copies with verified SQLite pointer lifetimes. Matched actual acquisition trials reduce peak process RSS to 12708 KiB GCC and 12568 KiB Clang; exact exported neural bytes and acquisition behavior are retained. These are scoped Linux process measurements, not the complete ten-organ engine or total deployment footprint. [RT-N06 evidence](RT-N06-EVIDENCE.md) and [RT-N05 evidence](RT-N05-EVIDENCE.md) distinguish original acquisition from structural integrity qualification.

## Bounded native waking run and mixed lifecycle (RT-N09 candidate)

`wake-run DB PREFIX PRIOR_WAKING_TICK COUNT` advances 1 to 64 quiet waking ticks in a single native invocation. Each tick uses the existing original-equivalent heartbeat transaction, custody verification and durable request receipt. The prefix and zero-based index identify the individual ticks; retry the exact same prefix/start/count after interruption, never reuse a prefix for different work. An interrupted or blocked run may have committed a prefix of its ticks; inspect the cartridge before retrying. The command stops before a tick that requires unported deliberation, rather than inventing thought or delegating to Python. It does not advance wall time, generate motor effects or claim autonomous behavior. The mixed RT-N08 harness now also compares a single continuously evolving native cartridge with the pinned original across alternating authenticated acquisitions, multi-tick waking, a committed process interruption and exact replay. This is a candidate until the GCC/Clang workflow is observed passing. No new formal milestone claim.

## RT-N10 native Noesis / Mnemosyne / Telos selection candidate

The existing `policy-bridge DB` now additionally returns post-spreading retrieval, policy-ranked candidate/selected memory IDs and authenticated laboratory-owned intention IDs. Original two-hop signed associative propagation is computed from canonical history nodes and edges (strongest absolute product per seed/node/depth, stable traversal, terminal negative edges, clipped cumulative bonuses); temporary SQLite work tables are not persistent memory or authority. Existing neural readout and no-query bridge remain the sole selector. Owned laboratory intentions require matching previously admitted Telos history and original source references; generic commitments do not supply owned terms. Tower motor/prospective origins still fail closed. No arbitrary query, new intention, thought admission, rehearsal, motor effect or retrieval audit is written. Original oracle matrix includes a controlled signed graph and valid owned laboratory intention; qualified in [RT-N10 evidence](RT-N10-EVIDENCE.md), [RT-N03 run 47007643965](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965) and [brain-tests run 47007644043](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007644043) on `16dda790`. The command refuses after one million traversed edges rather than silently truncating retrieval. This is a read-only deliberation selection participant, not completion of autonomous native Noesis.

## RT-N11 native waking thought candidate

`think-tick DB REQUEST PRIOR_WAKING_TICK` is the complementary path to quiet heartbeat: when the original would deliberate because of an open concern or overdue commitment, it advances canonical time, updates needs and due intentions, performs native no-query retrieval and scoring, renders the selected original memory provenance, records the policy decision and source-path audit, rehearses selected nondream memories, admits the actual first-person Noesis thought, and seals the cartridge in one transaction. No caller chooses the thought or action. The native envelope digest is used in the policy checkpoint field rather than the original NPZ file digest; JSON audit serialization uses native compact encoding. Semantic differential tests compare decoded audit structures, exact thought/history, rehearsal and needs, not raw Python audit bytes. Exact request retry and crash controls are included. No physical action or full situated decision, query-triggered cognition, Tower-origin intention, dream or release qualification is asserted. Qualified at this scope in [RT-N11 evidence](RT-N11-EVIDENCE.md), [RT-N03 run 47008353439](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353439) and [brain-tests run 47008353531](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353531) on `fc1b9b68`.

## RT-N12 integrated waking scheduler candidate

`live-run DB PREFIX PRIOR_WAKING_TICK COUNT` advances up to 64 original-equivalent waking ticks, selecting the quiet or actual deliberative branch from the canonical concerns and commitment deadlines. Each tick commits independently. On restart, durable receipts select the earlier branch rather than the now-changed concerns. The matched test crosses a due threshold on the same individual, compares two successive native thoughts, exact owned history, needs and rehearsals, and interrupts before the first thought commit to verify recovery. Prior `wake-run` remains the explicitly quiet research path. This is not a native physical-world/motor/dream lifecycle, and the laboratory owned-intention limitation remains. Qualified at this scope after resetting the connection-local deliberation scratch tables in `cc28cec4`, with both compiler jobs passing [RT-N03 run 47012799184](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799184) and [brain-tests run 47012799256](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799256). See [RT-N12 evidence](RT-N12-EVIDENCE.md).

## RT-N13 Tower-origin intention reacquisition candidate

The original Tower motor and prospective intention origin checks now participate in the same native no-query deliberation bridge. Existing policy and thought origins, protected prospective goal fields, and first-person wording are validated; missing origin remains unowned, conflicting protected origin fails closed. No goal is invented and no motor authority is granted. Differential controls use the original TowerIpseity.owned_events(), retrieval and heartbeat on disposable developed founder fixtures with valid and invalid protected origin rows. These fixtures are not actual world action receipts. Qualified in [RT-N13 evidence](RT-N13-EVIDENCE.md), with both compiler jobs passing [run 47013443167](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47013443167) on `05c3cf8b`.

## RT-N14 integrated waking-life differential candidate

One developed founder with a previously admitted laboratory-owned intention receives authenticated visual and auditory experiences around a native quiet-to-deliberative scheduler transition. Four actual native thoughts, two acquired memories, seven waking ticks, full recurrent arrays, exact source-owned history, original policy selection, crash recovery and exact retries are compared against the pinned original on one continuously evolving cartridge. The intention remains overdue until independently verified motor completion exists. This is integration qualification of existing native paths, not a new organ or motor authority. The workflow archives the integrated report; both compilers passed [run 47013608631](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47013608631). See [RT-N14 evidence](RT-N14-EVIDENCE.md).


## Certified contextual retrieval and owned quiet continuation (AS-004)

See [observed qualification](CERTIFIED-CONTINUATION-EVIDENCE.md). `policy-bridge FROZEN_DB --certified-retrieval QUERY_FILE LIMIT` is read-only certified contextual retrieval. UTF-8 query file maximum 1 MiB; explicit signed 64-bit result limit, negative clamped to zero. The legacy no-query/48 form remains available. Use disposable trusted frozen sources, not a running production database.

For the narrowly qualified certified quiet path, obtain the original frozen source custody with `certified-quiet-source-digest FROZEN_DB`. Attach through `init-certified-quiet NEW_DB FROZEN_DB MINP PACK_SHA256 CUSTODY_SHA256` using independently verified matching source and neural inputs. `certified-quiet-inspect DB` and `certified-quiet-export DB` inspect and export; `certified-heartbeat DB REQUEST PRIOR_TICK` advances one actual quiet waking tick and admits protected felt state. Exact request retries recover the prior receipt. This does not grant arbitrary certified mutation, thought, speech or motor authority; due/open concern cases that require deliberation refuse. Legacy mutating commands still reject certified cartridges. Source custody is not a signature or independent DB/NPZ association proof. No historical migration claim.

## Certified neutral sensory acquisition and policy projection

[Qualification evidence](CERTIFIED-CONTINUATION-EVIDENCE.md) records both compiler matrices. In the certified cartridge, provision the RT-N08 trusted source registry offline in the frozen source before deriving its custody digest. Use the existing certified init and inspect commands. `certified-fingerprint DB` returns the canonical digest; `certified-sense DB SOURCE TYPE EVENT TICK UTF8_FILE TOKEN_FILE` uses the RT-N08 HMAC message fields with the distinct first-line domain `MINIMUS:AS004:sensory:v1`. The packet authenticates the expected next waking tick, current revision, neural checkpoint hash, canonical state digest and exact UTF-8 content. `certified-sense-inspect DB SOURCE TYPE EVENT` returns the durable source receipt. All mutation remains restricted to the actual neutral visual/auditory path; no general perception or motor authority. The receipt now includes `policy_projection` (actual original-shaped adjusted tendencies and provenance), not a selected physical action. Exact replay of a sensory packet refuses; inspect the durable receipt after uncertain commit. Source registry keys are trusted provisioning credentials; keep frozen input and cartridge under operator custody.

### Certified waking thought candidate

`certified-think-tick DB REQUEST PRIOR_WAKING_TICK` uses the existing protected certified cartridge and no-query due/open-concern gate, not a caller-provided thought. The observed due-trigger continuation step passed on both compilers; see the [evidence](CERTIFIED-CONTINUATION-EVIDENCE.md) for raw digest divergence and scope. The full matrix status is explicitly recorded there. Do not treat this as general contextual deliberation, endogenous intention formation, or qualification of a complete individual.

## Certified continuous-life transitions

`certified-live-run DB PREFIX PRIOR_WAKING_TICK COUNT` chooses actual quiet/deliberative waking branches (1..64) and resumes committed prefixes. `certified-sleep DB REQUEST PRIOR_NEURAL_TICK COUNT` performs original unconscious memory replay (1..64) atomically, with no waking-clock advance; not experienced dreaming or autonomous sleep choice. `certified-appraise DB SOURCE TYPE EVENT TICK TEXT_FILE SCALARS_FILE TOKEN_FILE` extends sensory acquisition with signed finite original-order 12-scalar JSON vector; distinct HMAC domain MINIMUS:AS004:appraisal:v1, exact vector file bytes and newline before percept text. See implementation/test for canonical signing and bounds; unsupported actor/concern/required-thought paths refuse. `certified-reflect DB MEMORY_ID EXPECTED_WAKING_TICK` derives contextual thought from a verified active source-owned observation using all five native Conclave spokes, original schema and shared policy writer; exact retry, no external motor authority. Explicit input, replay and reflection authorization remain required. [Evidence](CERTIFIED-CONTINUATION-EVIDENCE.md) and [remaining worklist](../AS-004-CONTINUOUS-LIFE-PLAN.md). Neither full weather nor full situated intention/dream life is qualified.


## Certified source-signed situated choice

`certified-situated DB SOURCE TYPE EVENT OFFERS_FILE TOKEN_FILE` consumes a current, already acquired, authenticated observation on a certified laboratory cartridge. `OFFERS_FILE` is a UTF-8 JSON array of 1..32 distinct objects with exactly `key`, `text` (first-person "I could " wording), `tendency` (existing neural action name), and `regulatory` (finite number in [-.20,.20]). The trusted source signs the exact packet bytes with its existing registry HMAC key. The message prefix is the newline-separated sequence `MINIMUS:AS004:situated:v1`, `pretorius`, source, type, event, current waking tick, current state revision, checkpoint SHA256, canonical state SHA256, followed by a newline and the exact offer file bytes. The selector does not accept a caller-chosen winner.

One actual abstract contextual thought precedes the common direct retrieval of at most 48 records. All offer appraisals reuse those scores and IDs, with their own lexical relevance gate. The composition preserves the original .20 abstract weight, bounded specific pressure, regulatory contribution and sorted-key tie rule. The selected intention, policy, thought, receipt, history head and seal commit together; no waking or recurrent tick is invented. `certified-situated-inspect DB SOURCE TYPE EVENT` reads the durable result after an uncertain commit. Replayed, stale, malformed or tampered packets refuse.

This is a bounded laboratory-source decision path, not general Tower perception or motor authority. It does not replace Tower's missing original capture, developmental, prospective or procedural appraisal families, nor reserve or complete a physical undertaking. It does not make sleep selection autonomous. See [situated differential and recovery harness](test_certified_situated.py), run through the common certified waking tests. The implementation and test oracle are distinct from production main.

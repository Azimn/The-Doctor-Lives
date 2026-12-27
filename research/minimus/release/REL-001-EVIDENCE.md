# REL-001: actual intention experiment recovery

PASS for the scoped POSIX research fixture. Frozen protocol f0015ccce3655b446c39537faed7ec213f20cac8. Tested source blobs recover_pairs.py b24621ec0b1a9ecc3edbe1aabfc85a1fbf1a3530 and test_recovery.py 35331ae7ab8052e42d92605a285409d7625f96d6 read back from implementation commit 480c3eccedeb74cc116f6ef7861ef9cf44e39020. Exact hardened IC-005 worker, original verified reviewer source kit (not certified V1.0), original donor and fixed IC-005B journal as protocol. Python 3.13.5, Linux x86_64. No change to cognitive behavior, production, donor, existing experiment or ANIMUS.

The old paired_resume.py validated same-directory atomic publication, explicit receipt chaining, directory sync, committed-file inventories and cooperating-writer lock for a different neural substitution trial. REL-001 carries that design into the actual cold-process IC-005 intention experiment. Both treatment arms are staged from the previous committed checkpoint; they may legitimately choose different actions. Worker errors stop the parent with nonzero exit, not a success-like partial return. Unpublished attempts are never adopted. The input is the preserved completed four-pair IC-005B scratch run, not a synthetic goal or live state. Source manifest, archive, worker blob hashes and base neural checkpoint hash matched the original journal. Full base file inventories remained unchanged.

| Control | Actual result |
|---|---|
| Initialize boundary 4 | Reference and first-time treatment both move_garden |
| Exit after first arm of pair 5 | Exit 91, committed head 4 unchanged |
| Exit before publishing pair 5 | Exit 91, no pair 5 published |
| Recover pair 5 | Reference walk, treatment move_kitchen; original prepare goal still open |
| Exit after publishing pair 6 | Exit 91, pair 6 present |
| Reopen pair 6 twice | Same receipt hash, no new advancement; reference walk, treatment prepare, authentic goal kept |
| Corrupt NPZ in copied run | Nonzero exit, boundary inventory mismatch |
| Second cooperating writer | Nonzero exit, lock rejected |

Two new committed pairs, not multiple successful trials from retries. Two unpublished attempts retained for inspection. Boundary receipts SHA256 4 ffc7058202dbd0d994442de54e24036771a3d5c86bf0eca1bc8abbf66f96c4f4; 5 98602172372db157ab1c964e757a50fd18f616a305f59b2b9ce05a0e40794e9f; 6 7c39cd2d885aa35e550f1a32398e9ec482bfd681076fc5be2af39e278613cbf6. Local raw report SHA256 489aa15aa3822e1c69173cbfcb1f81c2e03ff8e0e5b9481a17b3a137ac9482a8. Raw report included separately, no live checkpoint or private donor redistributed.

Reproduce with original frozen IC-005B four-pair scratch base and its exact journal, unmodified pinned worker directory, original kit/donor and new output directory:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 \
python research/minimus/release/test_recovery.py --run NEW_SCRATCH --base FROZEN_IC005B \
  --worker research/minimus/m3/persistent --source VERIFIED_KIT --archive DONOR.zip --report rel001.json
```
The wrapper is deliberately limited to original boundaries 4 through 6 and exact original journal (the fresh run may not reproduce byte-identical wallclock/PID journal). It is not a general resume API. Use the design, not a loosened pin, in later experiments with their own frozen identities and comparable controls. It pins worker source and kit but assumes trusted local source/base and single cooperating POSIX writer; no external authentication of arbitrary full base inventories, no malicious-directory defense or physical power-loss proof. Complete directory copies and cumulative hash scans are research-only, not production bounded-storage design. Timeout/error path fails without publication but was not separately fault-injected here; descendant termination, automatic orphan cleanup, Windows and legacy OS support remain unqualified. No integration of the wrapper into ongoing IC-006 runner yet. This is a successful concrete carry-forward of side infrastructure, not a complete release candidate.

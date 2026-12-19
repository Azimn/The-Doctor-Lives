# Does contextual attention change the vote when a visitor is already present?
2026-12-19 Central. Campaign a6a8d45d022be7a53f838b3b3c4344dd91c212be; native reference 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0; Tower provider 2e2ffb0658dea77da4b6cece1b783ad236bf30ff. Follow-up to [attention-factor controls without a visitor](https://github.com/Azimn/The-Doctor-Lives/commit/6533ce5e29416b91c60369b8c00388e0662535fe).

One natural no-visitor fixture and one intentionally staged visitor fixture completed sleep and move_library with all experimental flags off. In the visitor fixture, place the existing Rosa actor in the current room after these actions, without adjusting needs, changing event history, editing brain state, adding speech, or selecting an action. The original Tower provider then makes its authentic converse offer. Each fixture admits its observation once and forks before deliberation. Within a fixture, all seven forks share one actual observation, the certified cartridge fingerprint and physical snapshot, the same offers, and no extra admitted event. The seed stays byte-immutable. Compare factors only within a fixture; the two fixtures were independently initialized and this is not a strict causal comparison of visitor versus no visitor.

| Same real visitor offer | Converse rank | Converse score | Native reservation |
|---|---:|---:|---|
| P4 off | 1/6 | 0.035842 | converse |
| Full P4 | 5/6 | 0.023058 | move_bedchamber |
| Identity weighting only | 1/6 | 0.028108 | converse |
| Rehearsal weighting only | 4/6 | 0.028141 | read |
| Both contextual factors removed, P4 still on | 1/6 | 0.035842 | converse |

Sham and restored matched full exactly. Without a visitor, the earlier pattern replicated: identity weighting alone shifted read to move_bedchamber; rehearsal alone changed scores without shifting read. **With a visitor already offering conversation, rehearsal weighting alone was sufficient to lose the talk reservation to reading.** Identity weighting alone reduced the talk score slightly more than rehearsal weighting, yet talk still won because the competing offers changed too. This is a rank effect, not a reason to increase or decrease a single score in isolation. Do not remove rehearsal weighting globally. We measured a policy reservation only, not actual visitor conversation, return-visit robustness, spoken quality, a preferred action, or generalization beyond this staged visit.

Apply visitor.patch to a disposable checkout at the campaign pin. From research/minimus/runtime build GCC C99: make CC=gcc PCRE2_MODE=system CPPFLAGS="-I/your/sqlite/headers -DMINIMUS_EXPERIMENT_P4_EXPRESSION" SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls. For each mode 0 and 1, run MINIMUS_MATCHED_VISITOR=MODE MINIMUS_MATCHED_CYCLE3=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 python3 test_autonomous_tower_life.py --root REFERENCE --tower TOWER --exe "$PWD/build/minimus-lifecycle" --out NEW_DIR --expression-assembly --cycles 24 > out-MODE.json. Then python3 reduce.py out-0.json out-1.json. The 14 actual reservations, raw audits and comparator are saved. Existing native GCC Mnemosyne and P5/P6 controls passed; no Clang run or campaign change.

Next: replicate with a different authentic visit on a later checkpoint, with the actual prior-delivery record verified for any intended rejoinder. Inspect relevance and variety only once the native selector actually takes the opportunity and the sink records the reply.

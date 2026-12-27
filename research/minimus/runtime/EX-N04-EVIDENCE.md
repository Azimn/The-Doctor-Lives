# EX-N04: native acknowledged self-hearing corroboration

Status: focused C99 receipt-boundary candidate passed, with pinned reference-host binding prepared. Not a whole-host integration result or native subject admission. Builds on EX-N02/03 in the same translation unit and existing journal, not a duplicate memory or subject. Reference reviewer commit bc8f1e085a8604e4c65a24c96090aa4cd2513f62: tower_ipseity.py ccc6f4a00578034fe301dc1b09accad8896b795d, speech_emission.py 5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2, first_person_governance.py ff670a5be57ca80cb4ffa6d646f843a1ba9d89a9.

The original laboratory-ownership branch of TowerIpseity.validate_ingress requires an acknowledged local-emission receipt, nonexternal origin, exact admitted quotation or withheld-content fallback, and matching canonical and neural ticks. The new native read-only function checks these evidence relations through EX-N03's validated receipt snapshot. Explicit UTF-8 lengths preserve Unicode and embedded NUL; no normalization or fabrication of words. It returns corroboration only, not authorization, does not write history or claim speech occurred when delivery is uncertain. Adapter installed(libpath) verifies the three reference source blobs, retains the original first-person lexical check and original host admission/transactions, and substitutes only this supported laboratory branch. Other paths remain original; no fallback after native rejection. The adapter is a transitional Python research binding, not a deployed requirement.

Exact locally tested source blobs:
- speech_self_hearing.h 1177b0672477560e8d587dd3f5948e59b834c860
- speech_self_hearing.c b567074c94563230aeb2618ad1d9ec64e05886d2
- self_hearing_adapter.py c8e65526af35efb24332a002c4e03935dd36a5c8
- test_self_hearing.py de30e3d47bf7d2a641148815d9e9ac350ecc3a53

GCC 14.2 and Clang 17 strict C99 builds on Linux x86_64: 43 focused scenario groups passed each. 36 receipt checks against an independently transcribed narrow reference predicate, six adapter dispatch controls using an explicitly mocked lexical host, one absent database control. The three acknowledged source fixtures use actual scratch-file bytes and native ACK: ASCII, Unicode with embedded NUL in key and payload, and 4000 supplementary Unicode characters. Tests include both allowed utterance kinds, exact quotation and fallback, modified text, external attribution, incorrect clocks, wrong source/kind, absent/prepared/emitting receipts, corrupted content, empty sink, and legacy acknowledged NULL timestamps. Database integrity passed. Both builds also passed all 16 EX-N02 groups; separate rebuilt EX-N03 probes passed all nine cold-process groups. Compiler repetitions are not independent behavioral observations.

GCC library 21072 bytes, Clang 21200 bytes, not total engine footprint. No mandatory interpreter in the native C function; existing SQLite and OpenSSL remain. No actual original local_turn, real linguistic governor, full source authorization, memory acquisition, or causal neural integration exercised in this run: the private reviewer kit was unavailable locally and tests use scratch journals and a focused predicate, not the actual host. EX-N03's stricter receipt checks and signed clock domain may reject malformed/out-of-domain legacy rows the original accepts; do not silently widen them or assert complete parity. No supported-platform claims beyond tested Linux. No changes to RT-N01, existing assembly source, ANIMUS, production, or release gates.

Reproduce in runtime directory:
```sh
for CC in gcc clang; do
  "$CC" -std=c99 -O2 -Wall -Wextra -Werror -pedantic -shared -fPIC speech_self_hearing.c -lsqlite3 -lcrypto -o "speech_self_hearing_$CC.so"
  python test_self_hearing.py "speech_self_hearing_$CC.so"
  python test_speech_native.py "speech_self_hearing_$CC.so"
  "$CC" -std=c99 -O2 -Wall -Wextra -Werror -pedantic speech_delivery_probe.c -lsqlite3 -lcrypto -o "speech_probe_$CC"
  python test_speech_delivery.py "speech_probe_$CC"
done
```
Next: use the pinned original local_turn runner and actual subject state, compare native substitution with original Unicode ACK, loss, cold replay and authentic self-hearing/recall; bind to IP-N02/RT-N01 in the common executable only after that comparison. Do not treat receipt corroboration as native admission or complete Expression lifecycle.

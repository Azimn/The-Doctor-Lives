# EX-N03: native speech delivery and receipt reconstruction

Status: independent native Expression delivery component, scoped controls passed. Builds on EX-N02's exact speech_native.c blob 9d17226799af62f54b618f792d5a23236791802a. No change to original speech journal schema or previous source. RT-N01 checkpoint work and parallel psychology experiments remain untouched.

Native C99 receipt inspection uses one read transaction, validates text/digest/state, exact SQLite integer ticks, sink metadata and nullable historical timestamps. Native delivery invokes a trusted sink callback only after the durable prepared-to-emitting transition; it validates the returned attestation through the original EX-N02 native journal and reconstructs the persisted acknowledged receipt. Acknowledged replay does not invoke the sink; missing, corrupt or uncertain states fail closed. The caller owns subject authorization and subsequent self-hearing admission. The callback interface isolates platform-specific output and time acquisition; the probe uses only a test scratch-file sink with fixture timestamps, not autonomous speech. Lengths are explicit UTF-8 byte counts. The existing SQLite and OpenSSL dependencies remain; no interpreter is required by this native probe.

Exact tested source blobs:
- speech_delivery.h 6a2ba49c628ec7edeb72c7f436c0ce0837fe05b5
- speech_delivery.c 68386facd89265ca2b557b9097db47c6ae672b1e
- speech_delivery_probe.c 75c953600097331b9a7e679e191a040ffed2cd0c
- test_speech_delivery.py 4c7a206729dd4fbaef56794191aba8c18e7a47c7

GCC and Clang strict C99 builds each passed nine cold-process scenario groups: normal Unicode delivery and replay, incorrect ACK, lost ACK, process exit 91 after scratch-file close before ACK, migrated-format acknowledged row with NULL timestamps, absent record, negative tick, unexpected sink metadata on prepared row, and tampered content. All four delivery cases wrote exactly one original UTF-8 payload. The three uncertain cases stayed emitting and refused retry across fresh processes. Legacy receipt replay created no sink output and retained NULL timestamps. Database integrity passed. PATH=/nonexistent for the native probe. Existing EX-N02 16 scenario groups also passed against both new shared library builds; the two compiler runs repeat deterministic fixtures, not independent psychological samples.

GCC probe 21808 bytes, shared library 20888 bytes; Clang probe 21848 bytes, shared library 20928 bytes. These are component file sizes, not deployment size. GCC dynamic dependency inspection showed SQLite, OpenSSL crypto, libc, libm, zlib, zstd and system loader. Tested on modern Linux x86_64 only. No physical power-loss qualification (test uses fclose and process exit, not hardware fsync guarantees), full schema migration, cross-platform build evidence, adversarial filesystem defense, or autonomous full runtime claim. The probe is not the production engine. Full common-runtime binding, genuine first-person self-hearing through native subject authority, and RT-N01 integration remain open.

Reproduce from runtime directory:
```sh
for CC in gcc clang; do
  "$CC" -std=c99 -O2 -Wall -Wextra -Werror -pedantic speech_delivery_probe.c -lsqlite3 -lcrypto -o "speech_probe_$CC"
  python test_speech_delivery.py "speech_probe_$CC"
  "$CC" -std=c99 -O2 -Wall -Wextra -Werror -pedantic -shared -fPIC speech_delivery.c -lsqlite3 -lcrypto -o "speech_delivery_$CC.so"
  python test_speech_native.py "speech_delivery_$CC.so"
done
```
Build speech_delivery.c instead of separately linking speech_native.c. Test harnesses require Python, native components do not. No production, ANIMUS or release promotion. Optional vintage hardware policy remains unchanged; portability and resource discipline remain mandatory design principles.

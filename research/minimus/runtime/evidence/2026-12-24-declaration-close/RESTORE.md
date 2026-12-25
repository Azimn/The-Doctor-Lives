# Restore
Use the private archive's source-increment.bundle and evidence-provider.bundle. The source base is dce9d56ff93d29687df5870299103285598ac870, incremental head c3992f417bfca225d406a4b30e28b74395d96449, provider candidate 5303d93023c402c3107c55483bd5dc56ada7ec07. No production donor or canonical save was edited.

```sh
git init source
git -C source remote add origin https://github.com/Azimn/The-Doctor-Lives.git
git -C source fetch --depth 1 origin dce9d56ff93d29687df5870299103285598ac870
git -C source fetch ../source-increment.bundle HEAD
git -C source checkout --detach c3992f417bfca225d406a4b30e28b74395d96449
git clone evidence-provider.bundle donor
```
Apply the previous declaration cumulative.patch (included as prior-cumulative.patch) to source and build baseline. Use SQLite 3.55.0 headers from https://sqlite.org/2026/sqlite-amalgamation-3550000.zip verified SHA256 c3408626159420e3096ff78825648787eb92e3e1250ecbae1ea096cfeb1fd782, with system SQLite 3.46.1, system PCRE2, cc C99. From source/research/minimus/runtime:
```sh
make -j4 BUILD_DIR=build-baseline PCRE2_MODE=system CPPFLAGS="-I<absolute-header-dir> -DMINIMUS_EXPERIMENTAL_HUNGER_PROVIDER -DMINIMUS_EXPERIMENTAL_DECLARATION_ACK" SQLITE_LIBS=-l:libsqlite3.so.0 build-baseline/minimus-lifecycle
```
Apply close.patch at source root. Equivalent one-step restore from c3992f4 is cumulative.patch (do not apply both). Build with all three opt-ins:
```sh
make -j4 BUILD_DIR=build-candidate PCRE2_MODE=system CPPFLAGS="-I<absolute-header-dir> -DMINIMUS_EXPERIMENTAL_HUNGER_PROVIDER -DMINIMUS_EXPERIMENTAL_DECLARATION_ACK -DMINIMUS_EXPERIMENTAL_DECLARATION_CLOSE" SQLITE_LIBS=-l:libsqlite3.so.0 build-candidate/minimus-lifecycle mnemosyne-controls prospective-controls
```
Use the same compile/link list from build-candidate.log with test_declaration_close.c in place of lifecycle.c and distinct output binary. Run it for 26 native synthetic row controls. Copy founder.py/endurance.py/summarize.py/physical.js beside source and donor, then run `python endurance.py old`, `python endurance.py new`, `python summarize.py`, `node physical.js`. These create disposable fresh founder directories; do not point at an existing save. Each arm stops after exactly 24 completed opportunities, unless an error terminates it earlier. The compact manifest clock columns remain null; actual final Store.load physical fields are in physical.json.
For the incremental route copy test_declaration_close.c from the evidence directory into source/research/minimus/runtime before compiling the helper test. The cumulative patch already creates it.

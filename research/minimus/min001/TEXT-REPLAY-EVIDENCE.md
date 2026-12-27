# Native text replay integration evidence

Status: PASS for matched native vector-versus-text execution; not certified full-module neural parity.

Tested on Linux x86_64 GCC 14.2.0 with the same strict C99 flags as B1, encoder blob 4e1b180587513988fa0eb5f23ebd7a3e9d081cea, integrated main blob 836bfa7315a6f43b0edaf7be8261dbacb0e08cb7. The vector control used the byte-checked certified encoder excerpt. Both arms started with the same prior transcribed-oracle smoke founder checkpoint (SHA-256 23ca94f6628d314a25507e9c43eb5727ec05bfe4f87ec24b411d2ef203e1e1a2). This intentionally isolates encoder integration; it does not validate the origin of the initial topology against the full certified module.

| Fixture | Steps | Trace bytes compared | Result |
|---|---:|---:|---|
| Frozen Stage A | 64 | 161008640 | Byte-identical |
| Held-out text | 32 | 80504320 | Byte-identical |

Total: 96 operations, 192 trace frames, 241512960 bytes compared. Final checkpoints identical per fixture. Frozen final SHA-256 60cc0817372e82def5feb2daee0ea0de1fb831fcd433ab65b4cad2810dc4dd1f; held-out final b271342087d3e18b169c7b9924fb418c2c2e0c28345dc1e9bd01a302edd50583. Native text split 31+33 exactly matched uninterrupted text. Input checkpoint SHA-256 unchanged. Four malformed text controls rejected without final checkpoint publication. Integrated executable: 25600 bytes. No new CPU/RSS benchmark; encoder runs before existing numerical clock. Production checkpoint migration, atomic native persistence, resource and exact reference gates remain open. 

/* MN-N04: bounded structural successor check, subordinate to original typed audit.
 * No ledger, persistence, source authentication or fingerprint generation. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef struct {const unsigned char *p;size_t n;} mn_bytes;
static int valid(mn_bytes a){return a.p&&a.n>0&&a.n<=1048576u;}
static int same(mn_bytes a,mn_bytes b){return valid(a)&&valid(b)&&a.n==b.n&&!memcmp(a.p,b.p,a.n);}
int mn_version_guard(uint64_t parent_version,uint64_t successor_version,
 mn_bytes latest,mn_bytes parent,mn_bytes named_parent,mn_bytes successor,
 mn_bytes parent_lineage,mn_bytes successor_lineage,mn_bytes parent_protected,
 mn_bytes successor_protected,mn_bytes parent_digest,mn_bytes audited_digest,
 mn_bytes decision,mn_bytes audited_decision,mn_bytes event,mn_bytes audited_event){
 if(parent_version==UINT64_MAX||successor_version!=parent_version+1)return 0;
 if(!same(latest,parent)||!same(parent,named_parent)||!valid(successor)||same(parent,successor))return 0;
 if(!same(parent_lineage,successor_lineage)||!same(parent_protected,successor_protected))return 0;
 if(!same(parent_digest,audited_digest)||!same(decision,audited_decision)||!same(event,audited_event))return 0;
 return 1;
}

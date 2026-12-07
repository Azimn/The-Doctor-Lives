#ifndef MINIMUS_TOWER_EXPERIENCE_H
#define MINIMUS_TOWER_EXPERIENCE_H
/* Donor-derived consequence reliability and contextual procedure.
 * Caller must supply chronological, provenance-checked terminal episodes.
 * No physical operation, state write, time increment or policy selection.
 * Bounded working memory: four recent outcomes/pairs per feasible offer.
 */
#include <stddef.h>
#include <stdint.h>
#define TX_OFFERS 32
#define TX_ID_SIZE 101
#define TX_ACTION_SIZE 65
#define TX_RECENT 4
#define TX_DEV_LIMIT 64
typedef struct {
 uint64_t sequence;
 unsigned rank;
 int valid,success,same_room,unchanged;
 char action[TX_ACTION_SIZE];
 char memory[TX_ID_SIZE];
} TxEpisode;
typedef struct {
 int success;
 char memory[TX_ID_SIZE];
} TxOutcome;
typedef struct {
 int success;
 char first[TX_ID_SIZE],second[TX_ID_SIZE];
} TxPair;
typedef struct {
 double development,procedure;
 unsigned development_count,procedure_count;
 char development_ids[TX_RECENT][TX_ID_SIZE];
 char procedure_ids[2*TX_RECENT][TX_ID_SIZE];
} TxAppraisal;
typedef struct {
 unsigned count;
 TxOutcome recent[TX_RECENT];
 unsigned pair_count;
 TxPair pairs[TX_RECENT];
} TxHistory;
typedef struct {
 size_t n;
 int phase;
 uint64_t end,procedure_end;
 size_t episodes,procedure_episodes;
 TxEpisode last,previous;
 char keys[TX_OFFERS][TX_ACTION_SIZE];
 TxHistory history[TX_OFFERS];
} TxState;
/* All operations return 0 for success, -1 for a malformed transition. */
int tx_init(TxState *,const char *const *,size_t);
int tx_feed(TxState *,const TxEpisode *);
int tx_begin_procedure(TxState *);
int tx_feed_procedure(TxState *,const TxEpisode *);
int tx_finish(TxState *,TxAppraisal *);
#endif

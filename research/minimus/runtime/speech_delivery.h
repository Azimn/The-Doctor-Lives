#ifndef MINIMUS_SPEECH_DELIVERY_H
#define MINIMUS_SPEECH_DELIVERY_H
#include <stdint.h>
#include <sqlite3.h>
/* All lengths are UTF-8 bytes. Buffers are borrowed for the duration of a call.
 * The journal and callbacks are trusted native interfaces, not public authority. */
typedef struct { const char *p; int n; } min_span;
typedef struct {
    char text[16001], digest[65], sink[321], utc[321], bmt[321], beat[321];
    int text_n, sink_n, utc_n, bmt_n, beat_n;
    int64_t tick, neural_tick;
} min_receipt;
/* Metadata lengths of -1 mean SQL NULL, not an invented legacy timestamp. */
typedef struct { min_span key, digest, sink, utc, bmt, beat; } min_attestation;
typedef int (*min_sink_fn)(void *context, min_span key, min_span text,
                           min_span digest, min_attestation *ack);
/* inspect: 0 absent, 1 prepared, 2 uncertain, 3 acknowledged; negative failure.
 * deliver: 1 new ACK, 3 acknowledged replay; negative failure/uncertainty.
 * No sink on replay; no receipt published for uncertain delivery. */
/* Caller-held snapshot; no transaction mutation or commit. */
int min_speech_inspect_snapshot(sqlite3 *db, min_span key, min_receipt *out);
int min_speech_inspect(const char *path, min_span key, min_receipt *out);
int min_speech_deliver(const char *path, min_span key, min_sink_fn sink,
                       void *context, min_receipt *out);
#endif

#ifndef VOICEBOX_C99_H
#define VOICEBOX_C99_H
#include <stddef.h>

/* Caller owns all memory; no persistent state, heap, model or I/O required. */
#define VB_CONTEXT_MAX 4096u
#define VB_OUTPUT_MAX 4096u
#define VB_PACKET_MAX 24576u
typedef enum { VB_INVALID=-1, VB_NO_SPACE=-2, VB_UNAVAILABLE=-3,
               VB_GENERATED=1, VB_HOST_FALLBACK=2 } vb_status;
typedef struct {
    const char *identity; /* trusted cartridge/host-provided voice */
    const char *purpose;  /* already selected by cognitive authority */
    const char *experience; /* disclosure-approved subject narrative */
    const char *visitor; /* attributed external data */
    const char *fallback; /* optional host-selected, not invented here */
} vb_turn;
typedef int (*vb_backend)(void *opaque, const char *system,
                         const char *packet, char *output, size_t capacity);
extern const char vb_system[];
int vb_packet(const vb_turn *turn, char *out, size_t capacity);
vb_status vb_speak(const vb_turn *turn, vb_backend backend, void *opaque,
                   char *packet, size_t packet_capacity,
                   char *out, size_t capacity);
#endif

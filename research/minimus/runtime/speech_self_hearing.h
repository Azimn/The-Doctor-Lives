#ifndef MINIMUS_SPEECH_SELF_HEARING_H
#define MINIMUS_SPEECH_SELF_HEARING_H
#include "speech_delivery.h"
/* Read-only receipt corroboration, not a source grant or admission API.
 * Returns 1 for matching acknowledged evidence, 0 for mismatch/uncertainty,
 * negative for invalid arguments or database failure. The owning subject must
 * independently validate first-person language and authorize admission. */
int min_speech_self_hearing(const char *path, min_span source, min_span kind,
                           min_span text, int external, int64_t tick,
                           int64_t neural_tick);
#endif

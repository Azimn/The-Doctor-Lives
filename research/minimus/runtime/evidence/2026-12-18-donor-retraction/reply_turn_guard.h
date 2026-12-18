#ifndef MINIMUS_REPLY_TURN_GUARD_H
#define MINIMUS_REPLY_TURN_GUARD_H
#include <stddef.h>
typedef enum { RTG_PASS, RTG_NO_ANCHOR, RTG_OUTSIDE, RTG_REVISION, RTG_UNCERTAIN } Rtg;
typedef struct {
    /* Must be populated from existing authenticated ingress and delivery
       receipts by the caller; strings alone do not establish custody. */
    const char *visitor, *recipient, *delivered_question_event;
    unsigned current, acknowledged;
} RtgAnchor;
/* Gate only the existing last-known-location rejoinder. PASS is not
   a classification, world fact, delivery authorization or ACK. */
Rtg rtg_location(const RtgAnchor *a, const char *s, size_t n);
#endif

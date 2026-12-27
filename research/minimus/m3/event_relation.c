/* SR-N03 typed event role alignment. Research-only, content not fact.
 * Interned identifiers must share one caller-validated namespace. Do not
 * infer event identity, completion, commitment fulfillment or permissions.
 * The owning host retains source, evidence and original language.
 */
#include <stdint.h>
enum { ER_UNRESOLVED, ER_DIFFERENT, ER_ROLE_MISMATCH, ER_UNCERTAIN,
       ER_ALIGNED, ER_OPPOSED, ER_CROSS_ALIGNED, ER_CROSS_OPPOSED };
typedef struct {
    uint32_t action, actor, theme, recipient, speaker, source;
    uint8_t tense, modality, polarity, resolved;
} er_frame;

static int valid(const er_frame *f) {
    return f && f->resolved == 1 && f->action && f->actor && f->theme &&
        f->recipient && f->speaker && f->source && f->tense >= 1 &&
        f->tense <= 3 && f->modality >= 1 && f->modality <= 2 &&
        f->polarity <= 1;
}

int er_compare(const er_frame *a, const er_frame *b) {
    int cross;
    if (!valid(a) || !valid(b)) return ER_UNRESOLVED;
    if (a->action != b->action || a->tense != b->tense) return ER_DIFFERENT;
    if (a->actor != b->actor || a->theme != b->theme ||
        a->recipient != b->recipient) return ER_ROLE_MISMATCH;
    if (a->modality != 1 || b->modality != 1) return ER_UNCERTAIN;
    cross = a->speaker != b->speaker;
    if (a->polarity != b->polarity) return cross ? ER_CROSS_OPPOSED : ER_OPPOSED;
    return cross ? ER_CROSS_ALIGNED : ER_ALIGNED;
}

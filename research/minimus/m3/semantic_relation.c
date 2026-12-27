/* BQ-03 native semantic comparison, research only. IDs are interned by the
 * caller in one comparison namespace. Zero denotes absent, not a fact.
 * No allocation, I/O, persistence, belief update, retrieval or action selection.
 */
#include <stdint.h>

enum { SR_UNRESOLVED, SR_QUESTION, SR_DIFFERENT, SR_AGREEMENT,
       SR_CONFLICT, SR_UNCERTAIN, SR_CROSS_AGREEMENT, SR_CROSS_CONFLICT,
       SR_CROSS_UNCERTAIN };
enum { SR_ASSERTED = 1, SR_POSSIBLE = 2 };
enum { SR_PRESENT = 1, SR_PAST = 2, SR_FUTURE = 3 };
enum { SR_ASSERTION = 1, SR_ASK = 2, SR_ATTITUDE = 3 };
enum { SR_OTHER = 0, SR_CORRECT = 1, SR_WRONG = 2, SR_SAFE = 3,
       SR_DANGEROUS = 4, SR_FINISHED = 5, SR_UNFINISHED = 6 };

typedef struct {
    uint32_t subject, predicate, object, speaker, attitude_owner;
    uint8_t polarity, modality, tense, act, object_class, resolved;
} sr_claim;

static int valid(const sr_claim *c) {
    return c && c->resolved == 1 && c->subject && c->predicate && c->object
        && c->speaker && c->polarity <= 1
        && c->modality >= SR_ASSERTED && c->modality <= SR_POSSIBLE
        && c->tense >= SR_PRESENT && c->tense <= SR_FUTURE
        && c->act >= SR_ASSERTION && c->act <= SR_ATTITUDE
        && c->object_class <= SR_UNFINISHED
        && (c->act != SR_ATTITUDE || c->attitude_owner);
}

static int opposites(uint8_t a, uint8_t b) {
    return (a == SR_CORRECT && b == SR_WRONG) || (a == SR_WRONG && b == SR_CORRECT)
        || (a == SR_SAFE && b == SR_DANGEROUS) || (a == SR_DANGEROUS && b == SR_SAFE)
        || (a == SR_FINISHED && b == SR_UNFINISHED) || (a == SR_UNFINISHED && b == SR_FINISHED);
}

/* Relation of proposition CONTENT, not an entailment or adoption as belief.
 * Caller must validate canonical object-class mapping and source provenance.
 * Returns unresolved for malformed typed input. No mutable global state.
 */
int sr_compare(const sr_claim *a, const sr_claim *b) {
    int cross, different, opposed;
    if (!valid(a) || !valid(b)) return SR_UNRESOLVED;
    if (a->act == SR_ASK || b->act == SR_ASK) return SR_QUESTION;
    if (a->subject != b->subject || a->predicate != b->predicate || a->tense != b->tense)
        return SR_DIFFERENT;
    different = a->object != b->object;
    /* Inconsistent class mapping for one canonical object is invalid. */
    if (!different && a->object_class != b->object_class) return SR_UNRESOLVED;
    if (different && a->object_class && a->object_class == b->object_class)
        return SR_UNRESOLVED;
    if (different && !opposites(a->object_class, b->object_class)) return SR_DIFFERENT;
    cross = a->speaker != b->speaker || a->attitude_owner != b->attitude_owner;
    if (a->modality != SR_ASSERTED || b->modality != SR_ASSERTED
        || (different && (!a->polarity || !b->polarity)))
        return cross ? SR_CROSS_UNCERTAIN : SR_UNCERTAIN;
    opposed = different != (a->polarity != b->polarity);
    if (opposed) return cross ? SR_CROSS_CONFLICT : SR_CONFLICT;
    return cross ? SR_CROSS_AGREEMENT : SR_AGREEMENT;
}

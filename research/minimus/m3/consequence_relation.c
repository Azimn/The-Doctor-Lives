/* SR-N04: consequence eligibility over already authenticated source links.
 * Numeric IDs are pair-local, canonical and caller-validated. No trust,
 * storage, authority, or causal discovery is conferred by this kernel.
 * A zero return must never be replaced with a similarity-based guess.
 */
#include <stdint.h>
typedef struct {
    uint32_t world,epoch,event,operation,memory;
    uint64_t tick;
    uint8_t kind,successful,verified,admitted;
} cr_receipt;
typedef struct {
    uint32_t world,epoch,action,outcome,operation,actor,object,before,after;
    uint64_t sequence;
    uint8_t verified;
} cr_link;
int cr_eligible(const cr_receipt *a,const cr_receipt *b,const cr_link *l) {
    if (!a || !b || !l || !l->world || !l->epoch || !l->action ||
        !l->outcome || !l->operation || !l->actor || !l->object ||
        !l->before || !l->after || l->before==l->after || !l->sequence ||
        l->verified!=1 || !a->memory || !b->memory || a->memory==b->memory ||
        a->kind!=1 || b->kind!=2 || b->operation!=0 ||
        a->successful!=1 || b->successful!=1 || a->verified!=1 ||
        b->verified!=1 || a->admitted!=1 || b->admitted!=1 || a->tick>=b->tick)
        return 0;
    return a->world==l->world && b->world==l->world &&
        a->epoch==l->epoch && b->epoch==l->epoch &&
        a->event==l->action && b->event==l->outcome &&
        a->operation==l->operation;
}
/* Conclave-to-Noesis evidence classification over an already admitted
 * physical consequence. A prediction must predate the action and originate
 * in an authenticated owned world observation, not a dream or inference.
 * Return 0=undetermined, 1=for, 2=against. Never write belief or clock. */
typedef struct {
    uint32_t world,epoch,reading,source_memory,action,operation,actor,object;
    uint32_t before,expected_after;
    uint64_t created_tick;
    uint8_t source_kind,verified,admitted;
} cr_prediction;
int cr_conclave_direction(const cr_prediction *p,const cr_receipt *action,
                         const cr_receipt *outcome,const cr_link *link) {
    if (!p || !cr_eligible(action,outcome,link) || !p->world ||
        !p->epoch || !p->reading || !p->source_memory ||
        !p->action || !p->operation || !p->actor || !p->object ||
        !p->before || !p->expected_after || p->before==p->expected_after ||
        !p->created_tick || p->created_tick>=action->tick ||
        p->source_kind!=1 || p->verified!=1 || p->admitted!=1 ||
        p->source_memory==action->memory || p->source_memory==outcome->memory ||
        p->world!=link->world || p->epoch!=link->epoch ||
        p->action!=link->action || p->operation!=link->operation ||
        p->actor!=link->actor || p->object!=link->object ||
        p->before!=link->before)
        return 0;
    return p->expected_after==link->after ? 1 : 2;
}
/* An actual prospective reading cannot know a future event ID. Bind an
 * unbound, pre-action prediction to a verified consequence exactly once in
 * the caller-owned record. A nonmatch leaves the output unchanged. The
 * caller must persist the bound record atomically with its evidence receipt. */
int cr_conclave_bind(const cr_prediction *p,const cr_receipt *action,
                     const cr_receipt *outcome,const cr_link *link,
                     cr_prediction *bound) {
    cr_prediction candidate;
    int direction;
    if (!p || !bound || p->action || !cr_eligible(action,outcome,link))
        return 0;
    candidate=*p;
    candidate.action=link->action;
    direction=cr_conclave_direction(&candidate,action,outcome,link);
    if (direction) *bound=candidate;
    return direction;
}

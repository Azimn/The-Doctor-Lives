/* Standalone controls for the actual portable kernels. No host or save writes. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../runtime/mn_epistemic_policy.h"
#include "../m3/mn_reconsolidation.c"

#define CHECK(e) do { if (!(e)) { fprintf(stderr, "failed at %d: %s\n", __LINE__, #e); exit(1); } } while(0)

static double detail(double v, double drive, int eligible, int enabled, int cause, int field) {
    double next = -1.;
    int rc = mn_p6_detail(v, field ? .20 : .05, field ? .10 : .12,
                          drive, .35, eligible, enabled, cause, field, &next);
    CHECK(rc >= 0 && next <= v && next >= 0.);
    CHECK((next < v) == (rc == 1));
    return next;
}

/* Fastest permitted decline. The threshold is tested on the prior trace.
 * A qualifying included detail needs a separate reactivation. */
static void temporal(void) {
    double v = 1., previous = 1.;
    int steps = 0;
    while (v > .35 && steps < 40) {
        previous = v;
        v = detail(v, 1., 1, 1, 2, 1);
        CHECK(v < previous);
        ++steps;
    }
    CHECK(steps == 8 && previous > .35 && v <= .35);
    CHECK(detail(v, 1., 1, 1, 0, 1) == v);
    printf("{\"omissions\":%d,\"before\":%.9f,\"after\":%.9f,"
           "\"earliest_inclusion\":%d,\"earliest_later_recall\":%d}\n",
           steps, previous, v, steps + 1, steps + 2);
}

static void causes(void) {
    unsigned n = 0;
    for (int field = 0; field < 3; ++field)
    for (int cause = 0; cause < 4; ++cause)
    for (int active = 0; active < 2; ++active)
    for (int admitted = 0; admitted < 2; ++admitted) {
        double next = detail(1., 1., admitted, active, cause, field);
        int change = admitted && active && (cause >= 2 || (cause == 1 && field == 0));
        CHECK((next < 1.) == change);
        ++n;
    }
    printf("{\"omission_controls\":%u}\n", n);
}

static void pressure(void) {
    unsigned n = 0, recalls = 0;
    for (int gap = 0; gap <= 1; ++gap)
    for (int cool = 0; cool <= 1; ++cool)
    for (int u = 0; u <= 20; ++u)
    for (int f = 0; f <= 20; ++f) {
        MnEpDecision d;
        CHECK(mn_ep_decide(gap, u/20., .95, .8, f/20., .5, .5, .12, cool, &d));
        if (!gap || cool) CHECK(d.raw[MN_EP_RECALL] == 0. && d.action != MN_EP_RECALL);
        if (!gap) CHECK(d.pressure == 0.);
        double total = 0.;
        for (int i = 0; i < 4; ++i) total += d.normalized[i];
        CHECK(fabs(total - 1.) < 1e-12);
        recalls += d.action == MN_EP_RECALL;
        ++n;
    }
    CHECK(recalls > 0);
    printf("{\"pressure_controls\":%u,\"recall_decisions\":%u}\n", n, recalls);
}

/* Independently selectable controls. Each measures a different failure mode. */
static void boundaries(void) {
    double below = nextafter(.35, 0.);
    unsigned n = 0;
    for (int axis = 0; axis < 3; ++axis)
    for (int cause = 2; cause <= 3; ++cause) {
        CHECK(detail(1., below, 1, 1, cause, axis) == 1.);
        CHECK(detail(1., .35, 1, 1, cause, axis) < 1.);
        CHECK(detail(1., nextafter(.35, 1.), 1, 1, cause, axis) < 1.);
        n += 3;
    }
    printf("{\"drive_boundary_checks\":%u}\n", n);
}

static void reasons(void) {
    const double p[] = {.35,.15,.40};
    for (unsigned mask = 0; mask < 128; ++mask) {
        double c[] = {mask & 32 ? .34 : .35,mask & 64 ? .14 : .15,0.,1.};
        unsigned actual = 0;
        double drive = -1.;
        CHECK(!mn_p6_eligibility(c,p,!(mask&1),!(mask&2),!(mask&4),
                                  !!(mask&8),!(mask&16),0,&actual,&drive));
        CHECK(actual == mask && (drive > 0.) == (mask == 0));
    }
    puts("{\"independent_reason_masks\":128}");
}

static void malformed(void) {
    const double bad[] = {NAN, INFINITY, -INFINITY, -.01, 1.01};
    unsigned n = 0;
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; ++i) {
        for (int k = 0; k < 7; ++k) {
            double v[] = {.95,.95,.8,.5,.5,.5,.12};
            v[k] = bad[i];
            MnEpDecision d;
            CHECK(!mn_ep_decide(1,v[0],v[1],v[2],v[3],v[4],v[5],v[6],0,&d));
            ++n;
        }
    }
    printf("{\"rejected_invalid_inputs\":%u}\n", n);
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    if (!strcmp(argv[1], "temporal")) temporal();
    else if (!strcmp(argv[1], "causes")) causes();
    else if (!strcmp(argv[1], "pressure")) pressure();
    else if (!strcmp(argv[1], "boundaries")) boundaries();
    else if (!strcmp(argv[1], "reasons")) reasons();
    else if (!strcmp(argv[1], "malformed")) malformed();
    else return 2;
    return 0;
}

/* IC-013 research: pure realization, no state writes or motor authority.
 * Caller supplies verified identity and distinct prior encounter count. */
#include <stddef.h>
#include <stdint.h>
#include <math.h>
#include <string.h>

int social_felt(uint32_t encounters, int recognized, double trust,
                char *out, size_t capacity) {
    const char *familiar, *feeling;
    size_t a, b;
    int rank;
    if (!out || (recognized != 0 && recognized != 1) || !isfinite(trust)
        || trust < 0.0 || trust > 1.0 || (!recognized && encounters)) return -1;
    if (!recognized) {
        familiar = "I cannot be sure that I recognize this person.";
        feeling = "";
        rank = 0;
    } else {
        rank = encounters >= 12 ? 4 : encounters >= 6 ? 3 : encounters >= 3 ? 2 : encounters ? 1 : 0;
        familiar = rank == 4 ? "I feel very familiar with this person." :
                   rank == 3 ? "I feel familiar with this person." :
                   rank == 2 ? "I have some sense of familiarity with this person." :
                   rank == 1 ? "I feel a little familiarity with this person." :
                               "I do not yet feel familiar with this person.";
        feeling = !encounters ? "" : trust < .35 ? " I feel wary of trusting this person." :
                  trust > .65 ? " I feel inclined to trust this person." :
                                " I feel neither especially trusting nor distrustful of this person.";
    }
    a = strlen(familiar); b = strlen(feeling);
    if (capacity <= a+b) return -1;
    memcpy(out, familiar, a); memcpy(out+a, feeling, b+1);
    return rank;
}

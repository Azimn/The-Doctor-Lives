#include "../phantasmagorium/ph_replay.h"
#include <stdio.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)
int main(void) {
    const char *labels[] = {"lake","bird","oak","rain","glass","cloud","star","hill"};
    PhRng plain, tagged; uint8_t tags[8] = {0}; unsigned records = 0;
    int retained = 0, baseline = 0; CHECK(!ph_rng_seed(&plain, 1729u)); tagged = plain;
    for (unsigned night = 0; night < 32; ++night) {
        unsigned target = (night * 3u + 1u) % 8u;
        unsigned wake[4] = {target, (target + night % 3u + 1u) % 8u, target, (target + 4u) % 8u};
        memset(tags, 0, sizeof tags);
        for (size_t i = 0; i < 4; ++i) { tags[wake[i]]++; records++; }
        uint32_t plain_pool[512], tagged_pool[512], raw_plain, raw_tagged; uint8_t zero[8] = {0};
        PhRng plain_before = plain, tagged_before = tagged;
        CHECK(ph_replay_order(&plain, labels, 8, 1, zero, 8, 4, plain_pool, 512, &raw_plain) > 0);
        CHECK(ph_replay_order(&tagged, labels, 8, 1, tags, 8, 4, tagged_pool, 512, &raw_tagged) > 0);
        CHECK(raw_plain == raw_tagged && !memcmp(&plain, &tagged, sizeof plain));
        CHECK(memcmp(&plain_before, &plain, sizeof plain_before) != 0 && memcmp(&tagged_before, &tagged, sizeof tagged_before) != 0);
        for (int slot = 0; slot < 4; ++slot) {
            if (plain_pool[slot] != UINT32_MAX) baseline += plain_pool[slot] / 32u == target || plain_pool[slot] / 4u % 8u == target;
            if (tagged_pool[slot] != UINT32_MAX) retained += tagged_pool[slot] / 32u == target || tagged_pool[slot] / 4u % 8u == target;
        }
    }
    CHECK(records == 128 && retained >= baseline);
    printf("{\"nights\":32,\"waking_records\":128,\"budget\":4,\"baseline_retained\":%d,\"tagged_retained\":%d,\"rng_mismatches\":0}\n", baseline, retained);
    return 0;
}

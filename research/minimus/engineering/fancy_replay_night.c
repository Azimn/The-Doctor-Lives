#include "../phantasmagorium/ph_replay.h"
#include <stdio.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)

static uint32_t checkpoint_checksum(const unsigned char *bytes, size_t count) {
    uint32_t value = 2166136261u;
    for (size_t i = 0; i < count; ++i) value = (value ^ bytes[i]) * 16777619u;
    return value;
}

int main(void) {
    const char *labels[] = {"lake","bird","oak","rain","glass","cloud","star","hill"};
    PhRng plain, priority, tagged, checkpoint; unsigned char checkpoint_bytes[sizeof checkpoint];
    uint32_t checkpoint_hash = 0;
    uint8_t tags[8] = {0}; unsigned records = 0;
    uint32_t expected[16][4], expected_raw[16];
    int retained = 0, priority_retained = 0, baseline = 0;
    CHECK(!ph_rng_seed(&plain, 1729u)); priority = tagged = plain;
    for (unsigned night = 0; night < 32; ++night) {
        unsigned target = (night * 3u + 1u) % 8u;
        unsigned wake[4] = {target, (target + night % 3u + 1u) % 8u, target, (target + 4u) % 8u};
        memset(tags, 0, sizeof tags);
        for (size_t i = 0; i < 4; ++i) { tags[wake[i]]++; records++; }
        uint32_t plain_pool[512], priority_pool[512], tagged_pool[512], raw_plain, raw_priority, raw_tagged;
        uint8_t zero[8] = {0}, priority_tags[8] = {0}; priority_tags[target] = 2;
        PhRng plain_before = plain, priority_before = priority, tagged_before = tagged;
        CHECK(ph_replay_order(&plain, labels, 8, 1, zero, 8, 4, plain_pool, 512, &raw_plain) > 0);
        CHECK(ph_replay_order(&priority, labels, 8, 1, priority_tags, 8, 4, priority_pool, 512, &raw_priority) > 0);
        CHECK(ph_replay_order(&tagged, labels, 8, 1, tags, 8, 4, tagged_pool, 512, &raw_tagged) > 0);
        CHECK(raw_plain == raw_priority && raw_plain == raw_tagged);
        CHECK(!memcmp(&plain, &priority, sizeof plain) && !memcmp(&plain, &tagged, sizeof plain));
        CHECK(memcmp(&plain_before, &plain, sizeof plain_before) != 0 && memcmp(&priority_before, &priority, sizeof priority_before) != 0 && memcmp(&tagged_before, &tagged, sizeof tagged_before) != 0);
        if (night == 15) {
            checkpoint = tagged;
            memcpy(checkpoint_bytes, &checkpoint, sizeof checkpoint_bytes);
            checkpoint_hash = checkpoint_checksum(checkpoint_bytes, sizeof checkpoint_bytes);
            checkpoint_bytes[sizeof checkpoint_bytes / 2] ^= 1u;
            CHECK(checkpoint_checksum(checkpoint_bytes, sizeof checkpoint_bytes) != checkpoint_hash);
            checkpoint_bytes[sizeof checkpoint_bytes / 2] ^= 1u;
            memset(&checkpoint, 0, sizeof checkpoint);
            memcpy(&checkpoint, checkpoint_bytes, sizeof checkpoint_bytes);
        }
        if (night >= 16) {
            memcpy(expected[night - 16], tagged_pool, sizeof expected[night - 16]);
            expected_raw[night - 16] = raw_tagged;
        }
        for (int slot = 0; slot < 4; ++slot) {
            if (plain_pool[slot] != UINT32_MAX) baseline += plain_pool[slot] / 32u == target || plain_pool[slot] / 4u % 8u == target;
            if (priority_pool[slot] != UINT32_MAX) priority_retained += priority_pool[slot] / 32u == target || priority_pool[slot] / 4u % 8u == target;
            if (tagged_pool[slot] != UINT32_MAX) retained += tagged_pool[slot] / 32u == target || tagged_pool[slot] / 4u % 8u == target;
        }
    }
    CHECK(records == 128 && retained >= baseline);
    {
        int restart_mismatches = 0;
        PhRng resumed = checkpoint;
        for (unsigned night = 16; night < 32; ++night) {
            unsigned target = (night * 3u + 1u) % 8u;
            unsigned wake[4] = {target, (target + night % 3u + 1u) % 8u, target, (target + 4u) % 8u};
            uint8_t resumed_tags[8] = {0};
            uint32_t resumed_pool[512], resumed_raw;
            for (size_t i = 0; i < 4; ++i) resumed_tags[wake[i]]++;
            CHECK(ph_replay_order(&resumed, labels, 8, 1, resumed_tags, 8, 4,
                                  resumed_pool, 512, &resumed_raw) > 0);
            if (resumed_raw != expected_raw[night - 16] ||
                memcmp(resumed_pool, expected[night - 16], sizeof expected[night - 16]))
                restart_mismatches++;
        }
        CHECK(restart_mismatches == 0);
        printf("{\"nights\":32,\"waking_records\":128,\"budget\":4,\"baseline_retained\":%d,\"priority_retained\":%d,\"tagged_retained\":%d,\"rng_mismatches\":0,\"restart_mismatches\":%d,\"checkpoint_bytes\":%zu,\"checkpoint_corruption_detected\":true}\n", baseline, priority_retained, retained, restart_mismatches, sizeof checkpoint_bytes);
    }
    return 0;
}

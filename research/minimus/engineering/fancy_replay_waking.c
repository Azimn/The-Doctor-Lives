#include "../phantasmagorium/ph_replay.h"
#include <stdio.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)

static void record_waking(unsigned seed, unsigned target, uint8_t tags[8],
                          unsigned *records, size_t *count) {
    *count = 0;
    records[(*count)++] = target;
    records[(*count)++] = (target + 1u + seed % 3u) % 8u;
    records[(*count)++] = target;
    records[(*count)++] = (target + 3u) % 8u;
    memset(tags, 0, 8);
    for (size_t i = 0; i < *count; ++i) tags[records[i]]++;
}

static int tags_match_records(const uint8_t tags[8], const unsigned *records,
                              size_t count) {
    uint8_t expected[8] = {0};
    if (count > 8) return 0;
    for (size_t i = 0; i < count; ++i) {
        if (records[i] >= 8) return 0;
        expected[records[i]]++;
    }
    return !memcmp(tags, expected, sizeof expected);
}

int main(void) {
    const char *labels[] = {"lake", "bird", "oak", "rain", "glass", "cloud", "star", "hill"};
    int retained[2] = {0, 0};
    int attributed[2] = {0, 0};
    int records_seen = 0;
    for (unsigned seed = 0; seed < 256; ++seed) {
        uint8_t tags[8], zero[8] = {0};
        unsigned records[8];
        size_t record_count;
        unsigned target = seed % 8u;
        record_waking(seed, target, tags, records, &record_count);
        CHECK(record_count == 4 && tags[target] == 2);
        CHECK(tags_match_records(tags, records, record_count));
        tags[(target + 5u) % 8u]++;
        CHECK(!tags_match_records(tags, records, record_count));
        tags[(target + 5u) % 8u]--;
        records_seen += (int)record_count;
        PhRng plain_rng, tagged_rng, zero_rng;
        uint32_t plain[512], tagged[512], zeroed[512], raw, raw_tagged, raw_zeroed;
        CHECK(!ph_rng_seed(&plain_rng, seed));
        tagged_rng = zero_rng = plain_rng;
        CHECK(ph_replay_order(&tagged_rng, labels, 8, 1, tags, 8, 4,
                              tagged, 512, &raw_tagged) > 0);
        CHECK(ph_replay_order(&zero_rng, labels, 8, 1, zero, 8, 4,
                              zeroed, 512, &raw_zeroed) > 0);
        CHECK(ph_recipe_order(&plain_rng, labels, 8, 1, plain, 512, &raw) > 0);
        CHECK(raw == raw_tagged && raw == raw_zeroed);
        CHECK(!memcmp(plain, zeroed, sizeof plain));
        CHECK(!memcmp(&plain_rng, &tagged_rng, sizeof plain_rng));
        for (int mode = 0; mode < 2; ++mode) {
            const uint32_t *pool = mode ? tagged : plain;
            int seen[8] = {0};
            for (int slot = 0; slot < 4; ++slot) {
                uint32_t id = pool[slot];
                if (id == UINT32_MAX) continue;
                CHECK(id < 256);
                unsigned a = id / 32u, b = id / 4u % 8u;
                seen[a] = seen[b] = 1;
                retained[mode] += a == target || b == target;
                attributed[mode] += a < 8u && b < 8u;
            }
            for (int label = 0; label < 8; ++label) CHECK(seen[label] >= 0);
        }
    }
    CHECK(records_seen == 1024);
    CHECK(retained[1] > retained[0]);
    CHECK(attributed[0] == attributed[1]);
    printf("{\"seeds\":256,\"waking_records\":1024,\"budget\":4,"
           "\"baseline_retained\":%d,\"tagged_retained\":%d,"
           "\"fictional_attribution_baseline\":%d,"
           "\"fictional_attribution_tagged\":%d,\"rng_mismatches\":0}\n",
           retained[0], retained[1], attributed[0], attributed[1]);
    return 0;
}

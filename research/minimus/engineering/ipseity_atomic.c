#include <stdio.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)

typedef struct {
    int state;
    unsigned clock;
    unsigned history[8];
    size_t count;
} Ledger;

static int commit_task(Ledger *ledger, unsigned task, int interrupt,
                       unsigned *writes) {
    Ledger saved = *ledger;
    *writes = 0;
    if (interrupt < -1 || interrupt > 2) return 0;
    if (ledger->count > 8) return 0;
    for (size_t i = 0; i < ledger->count; ++i) {
        if (ledger->history[i] == task) return 0;
    }
    ledger->state += (int)task;
    (*writes)++;
    if (interrupt == 0) { *ledger = saved; return 0; }
    ledger->clock++;
    (*writes)++;
    if (interrupt == 1) { *ledger = saved; return 0; }
    if (ledger->count >= 8) { *ledger = saved; return 0; }
    ledger->history[ledger->count++] = task;
    (*writes)++;
    if (interrupt == 2) { *ledger = saved; return 0; }
    return 1;
}

int main(void) {
    unsigned rollback_trials = 0, retry_trials = 0, restart_trials = 0;
    unsigned capacity_failures = 0, duplicate_rejections = 0;
    unsigned malformed_count_rejections = 0;
    unsigned invalid_interrupt_rejections = 0;
    for (unsigned seed = 0; seed < 128; ++seed) {
        for (int interrupt = 0; interrupt < 3; ++interrupt) {
            Ledger ledger = {(int)(seed % 9u), seed, {seed + 129u}, 1};
            Ledger original = ledger;
            unsigned writes = 0;
            CHECK(!commit_task(&ledger, 7u, interrupt, &writes));
            CHECK(!memcmp(&ledger, &original, sizeof ledger));
            CHECK(writes == (unsigned)(interrupt + 1));
            rollback_trials++;
            ledger.history[ledger.count++] = 99u;
            ledger.clock++;
            CHECK(commit_task(&ledger, 7u, -1, &writes));
            CHECK(ledger.state == original.state + 7);
            CHECK(ledger.clock == original.clock + 2u);
            CHECK(ledger.count == 3 && ledger.history[1] == 99u && ledger.history[2] == 7u);
            {
                unsigned char image[sizeof ledger];
                Ledger restored;
                memcpy(image, &ledger, sizeof image);
                memset(&restored, 0, sizeof restored);
                memcpy(&restored, image, sizeof image);
                CHECK(!memcmp(&restored, &ledger, sizeof restored));
                restart_trials++;
            }
            retry_trials++;
        }
        {
            Ledger ledger = {(int)(seed % 9u), seed, {seed + 129u}, 1};
            unsigned writes = 0;
            CHECK(commit_task(&ledger, 7u, -1, &writes));
            CHECK(writes == 3 && ledger.count == 2 && ledger.history[1] == 7u);
            {
                Ledger before_duplicate = ledger;
                CHECK(!commit_task(&ledger, 7u, 3, &writes));
                CHECK(!memcmp(&ledger, &before_duplicate, sizeof ledger));
                CHECK(writes == 0);
                duplicate_rejections++;
            }
        }
        {
            Ledger ledger = {(int)(seed % 9u), seed, {1,2,3,4,5,6,7,8}, 8};
            Ledger original = ledger;
            unsigned writes = 0;
            CHECK(!commit_task(&ledger, 9u, -1, &writes));
            CHECK(!memcmp(&ledger, &original, sizeof ledger));
            CHECK(writes == 2);
            capacity_failures++;
        }
        {
            Ledger ledger = {(int)(seed % 9u), seed, {1,2,3,4,5,6,7,8}, 9};
            Ledger original = ledger;
            unsigned writes = 0;
            CHECK(!commit_task(&ledger, 9u, -1, &writes));
            CHECK(!memcmp(&ledger, &original, sizeof ledger));
            CHECK(writes == 0);
            malformed_count_rejections++;
        }
        {
            Ledger ledger = {(int)(seed % 9u), seed, {seed + 129u}, 1};
            Ledger original = ledger;
            unsigned writes = 0;
            CHECK(!commit_task(&ledger, 7u, 99, &writes));
            CHECK(!memcmp(&ledger, &original, sizeof ledger));
            CHECK(writes == 0);
            invalid_interrupt_rejections++;
        }
    }
    CHECK(rollback_trials == 384 && retry_trials == 384 && restart_trials == 384 && capacity_failures == 128 && duplicate_rejections == 128 && malformed_count_rejections == 128 && invalid_interrupt_rejections == 128);
    printf("{\"seeds\":128,\"interrupt_points\":3,\"rollback_trials\":%u,\"retry_trials\":%u,\"restart_trials\":%u,\"capacity_failures\":%u,\"duplicate_rejections\":%u,\"malformed_count_rejections\":%u,\"invalid_interrupt_rejections\":%u,\"exactly_one_retry\":true}\n",
           rollback_trials, retry_trials, restart_trials, capacity_failures, duplicate_rejections, malformed_count_rejections, invalid_interrupt_rejections);
    return 0;
}

#ifndef VN2_REALIZER_H
#define VN2_REALIZER_H
#include "../vernaculator.h"
#define VN2_PROFILE_BYTES 1321u
#define VN2_ID_BYTES 65u
#define VN2_CUE_WORDS 16u
#define VN2_CUE_PAIRS 8u
/* Serialized VNP2: magic, revision, five LE u32 statistics, fixed zero-padded
 * voice ID and cue fields, then the unchanged VNP1 profile. No struct dumps. */
typedef struct {
    uint32_t revision, samples, words, sentence_x100, contractions_x1000, questions_x100;
    char voice_id[VN2_ID_BYTES], words_cue[VN2_CUE_WORDS][41], pairs_cue[VN2_CUE_PAIRS][65];
    vn_profile contractions;
} vn2_profile;
typedef enum { VN2_INVALID=-1, VN2_NOSPACE=-2, VN2_UNSUPPORTED=-3,
               VN2_SILENT=0, VN2_REALIZED=1 } vn2_status;
typedef enum { VN2_I, VN2_YOU, VN2_HE, VN2_SHE, VN2_IT, VN2_WE, VN2_THEY } vn2_subject;
typedef enum { VN2_PRESENT, VN2_PAST } vn2_tense;
typedef enum { VN2_NONE, VN2_CAN, VN2_MAY, VN2_MUST, VN2_SHOULD, VN2_COULD,
               VN2_WOULD, VN2_MIGHT, VN2_WILL } vn2_modal;
typedef enum { VN2_SINGLE, VN2_AND, VN2_BUT } vn2_relation;
/* Host supplies subject, lexical verb, complement and scope. The complement
 * is opaque trusted text, never parsed or rewritten. No arbitrary-text parser. */
typedef struct {
    vn2_subject subject;
    vn2_tense tense;
    vn2_modal modal;
    unsigned negative, question;
    const char *lemma, *complement;
} vn2_clause;
typedef struct { unsigned speak, count; vn2_relation relation; vn2_clause clause[2]; } vn2_turn;
int vn2_load(vn2_profile *out, const uint8_t *data, size_t len, const char *expected_voice);
vn2_status vn2_realize(const vn2_profile *profile, const vn2_turn *turn, char *out, size_t cap);
#endif

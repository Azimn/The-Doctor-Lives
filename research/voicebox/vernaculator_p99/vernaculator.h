#ifndef VERNACULATOR_H
#define VERNACULATOR_H
#include <stddef.h>
#include <stdint.h>
#define VN_MAX_TEXT 4096u
#define VN_RULES 12u
#define VN_PROFILE_BYTES (4u + 4u * VN_RULES)
typedef struct { uint16_t formal[VN_RULES], casual[VN_RULES]; } vn_profile;
typedef enum { VN_INVALID=-1, VN_NOSPACE=-2, VN_UNCHANGED=0, VN_CHANGED=1 } vn_status;
void vn_init(vn_profile *p);
/* Host must approve speaker attribution and style-only use before calling. */
int vn_learn(vn_profile *p, const char *approved);
int vn_save(const vn_profile *p, uint8_t *out, size_t cap);
int vn_load(vn_profile *p, const uint8_t *in, size_t len);
/* Disjoint buffers. No allocation, I/O, cognition, or automatic learning. */
vn_status vn_render(const vn_profile *p, const char *text, char *out, size_t cap, unsigned *edits);
#endif

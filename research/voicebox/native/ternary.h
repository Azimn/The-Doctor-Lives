#ifndef VB_TERNARY_H
#define VB_TERNARY_H
#include <stddef.h>
#include <stdint.h>
/* Five ternary weights per byte, least significant trit first.
 * Trit 0 = zero, 1 = +1, 2 = -1. Unused tail trits must be zero.
 * Caller supplies nonoverlapping buffers; functions allocate no memory. */
size_t vb_tbytes(size_t n);
int vb_tpack(const int8_t *w, size_t n, uint8_t *out, size_t cap);
int vb_tdot(const uint8_t *w, size_t len, const int8_t *x, size_t n, int32_t *out);
#endif

#ifndef MINIMUS_FIRST_PERSON_H
#define MINIMUS_FIRST_PERSON_H
#include <stddef.h>
/* One context per sequential owner. No source, motor or identity authority. */
void *minimus_fp_new(void);
size_t minimus_fp_peak_bytes(void *v);
void minimus_fp_free(void *);
/* Flags: first=1, trimmed=2, leak=4, control=8, engineering=16,
 * blank=32, direct renderer accepted=64. Negative on unsupported input. */
int minimus_fp_flags(void *,const unsigned char *,size_t);
int minimus_fp_prefix(void *,const unsigned char *,size_t);
int minimus_fp_unchanged(void *,const unsigned char *,size_t);
/* Result length, or -1 invalid/blank, -2 unsafe in strict mode, -3 capacity. */
int minimus_fp_project(void *,const unsigned char *,size_t,unsigned char *,size_t,int strict);
/* Certified form v2, including explicitly trusted diary context; no admission authority. */
int minimus_fp_subject_v2(void *,const unsigned char *,size_t,int diary);
#endif

#ifndef MINIMUS_DIALOGUE_MOVES_H
#define MINIMUS_DIALOGUE_MOVES_H
#include <stddef.h>
#define MD_MAX_BYTES 4096u
#define MD_MAX_MOVES 16u
#define MD_QUESTION 1u
#define MD_QUOTED 2u
#define MD_CONTRAST 4u
/* Exact contiguous byte spans, no transformation or authority. */
typedef struct { size_t offset,length; unsigned flags; } MdMove;
/* Positive count, -1 malformed or outside bounded scope. On refusal output
 * remains unchanged. Flags are lexical hints, not semantic classifications. */
int md_segment(const char *text,size_t length,MdMove out[MD_MAX_MOVES]);
#endif

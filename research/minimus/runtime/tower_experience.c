/* Original donor arithmetic:
 * doctor_lives/tower_development.py::_appraise
 * doctor_lives/tower_procedure.py::appraise
 * MIN_PRACTICE=2 from doctor_lives/home_habit_trace.py.
 * These are revisable reliability/preference pressures, not reward or skill.
 */
#include "tower_experience.h"
#include <string.h>

static int tx_id(const char *s,size_t max){
 size_t i;
 if(!s||!*s)return 0;
 for(i=0;i<max&&s[i];i++){
  unsigned char c=(unsigned char)s[i];
  if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||
       (c>='0'&&c<='9')||c=='_'||c=='-'))return 0;
 }
 return i<max;
}
static int tx_bool(int n){return n==0||n==1;}
static int tx_offer(const TxState *s,const char *action){
 size_t i;
 for(i=0;i<s->n;i++)if(!strcmp(s->keys[i],action))return (int)i;
 return -1;
}
static int tx_valid(const TxEpisode *e,uint64_t end){
 if(!e||!e->sequence||e->sequence<=end||!tx_bool(e->valid)||
    !tx_bool(e->success)||!tx_bool(e->same_room)||!tx_bool(e->unchanged))return 0;
 if(!e->valid)return !e->success&&!e->same_room&&!e->unchanged&&!e->rank&&!e->action[0]&&!e->memory[0];
 return e->rank>0&&tx_id(e->action,sizeof e->action)&&tx_id(e->memory,sizeof e->memory)&&
  (!e->unchanged||e->same_room)&&
  (strncmp(e->action,"move_",5)||(!e->same_room&&!e->unchanged));
}
int tx_init(TxState *s,const char *const *keys,size_t n){
 size_t i,j;
 if(!s||!keys||!n||n>TX_OFFERS)return -1;
 for(i=0;i<n;i++){
  if(!tx_id(keys[i],TX_ACTION_SIZE))return -1;
  for(j=0;j<i;j++)if(!strcmp(keys[i],keys[j]))return -1;
 }
 memset(s,0,sizeof *s);
 s->n=n;
 s->phase=1;
 for(i=0;i<n;i++)memcpy(s->keys[i],keys[i],strlen(keys[i])+1);
 return 0;
}
static void tx_recent(TxHistory *h,const TxEpisode *e){
 TxOutcome *outcome;
 if(h->count==TX_RECENT){
  memmove(h->recent,h->recent+1,(TX_RECENT-1)*sizeof h->recent[0]);
  h->count--;
 }
 outcome=&h->recent[h->count++];
 outcome->success=e->success;
 memcpy(outcome->memory,e->memory,strlen(e->memory)+1);
}
int tx_feed(TxState *s,const TxEpisode *e){
 int i;
 if(!s||s->phase!=1||!tx_valid(e,s->end)||s->episodes==SIZE_MAX)return -1;
 s->end=e->sequence;
 s->last=*e;
 s->episodes++;
 if(e->valid&&e->rank<=TX_DEV_LIMIT&&e->same_room&&
    strncmp(e->action,"move_",5)&&(i=tx_offer(s,e->action))>=0)
  tx_recent(&s->history[i],e);
 return 0;
}
int tx_begin_procedure(TxState *s){
 if(!s||s->phase!=1)return -1;
 s->phase=2;
 return 0;
}
static void tx_pair(TxHistory *h,const TxEpisode *previous,const TxEpisode *e){
 TxPair *pair;
 if(h->pair_count==TX_RECENT){
  memmove(h->pairs,h->pairs+1,(TX_RECENT-1)*sizeof h->pairs[0]);
  h->pair_count--;
 }
 pair=&h->pairs[h->pair_count++];
 pair->success=e->success;
 memcpy(pair->first,previous->memory,strlen(previous->memory)+1);
 memcpy(pair->second,e->memory,strlen(e->memory)+1);
}
int tx_feed_procedure(TxState *s,const TxEpisode *e){
 int i;
 size_t j;
 if(!s||s->phase!=2||!tx_valid(e,s->procedure_end)||
    s->procedure_episodes>=s->episodes||e->sequence>s->end)return -1;
 s->procedure_end=e->sequence;
 s->procedure_episodes++;
 if(!e->valid){
  /* Original verified_sequences clears its episode list after a missing
   * or archived provenance binding. Never bridge that discontinuity. */
  for(j=0;j<s->n;j++)s->history[j].pair_count=0;
  memset(&s->previous,0,sizeof s->previous);
  return 0;
 }
 if(s->last.valid&&s->last.success&&s->last.same_room&&
    s->previous.valid&&s->previous.success&&s->previous.same_room&&e->same_room&&
    !strcmp(s->previous.action,s->last.action)&&strcmp(e->action,s->previous.action)&&
    (i=tx_offer(s,e->action))>=0)tx_pair(&s->history[i],&s->previous,e);
 s->previous=*e;
 return 0;
}
static void tx_unique_id(TxAppraisal *out,const char *id){
 unsigned i;
 for(i=0;i<out->procedure_count;i++)if(!strcmp(out->procedure_ids[i],id))return;
 if(out->procedure_count<2*TX_RECENT){
  memcpy(out->procedure_ids[out->procedure_count],id,strlen(id)+1);
  out->procedure_count++;
 }
}
int tx_finish(TxState *s,TxAppraisal *out){
 size_t i;
 unsigned j,wins,losses;
 double weight;
 if(!s||!out||s->phase!=2||s->end!=s->procedure_end||
    s->episodes!=s->procedure_episodes)return -1;
 memset(out,0,s->n*sizeof *out);
 for(i=0;i<s->n;i++){
  TxHistory *h=&s->history[i];
  TxAppraisal *a=&out[i];
  int suppress=s->last.valid&&s->last.success&&s->last.unchanged&&
   !strcmp(s->last.action,s->keys[i]);
  weight=1.;
  for(j=h->count;j>0;j--){
   const TxOutcome *episode=&h->recent[j-1];
   if(!(suppress&&episode->success)){
    a->development+=weight*(episode->success?.015:-.05);
    memcpy(a->development_ids[a->development_count],episode->memory,strlen(episode->memory)+1);
    a->development_count++;
   }
   weight*=.5;
  }
  if(a->development>.08)a->development=.08;
  if(a->development<-.08)a->development=-.08;
  wins=0;
  for(j=0;j<h->pair_count;j++)if(h->pairs[j].success)wins++;
  losses=h->pair_count-wins;
  if(wins>=2&&wins>losses&&h->pairs[h->pair_count-1].success){
   a->procedure=.025*(double)(wins-losses)/(double)h->pair_count;
   for(j=0;j<h->pair_count;j++){
    tx_unique_id(a,h->pairs[j].first);
    tx_unique_id(a,h->pairs[j].second);
   }
  }
 }
 s->phase=3;
 return 0;
}

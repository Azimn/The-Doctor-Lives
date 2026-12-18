/* AS-004: original Tower regulation arithmetic. Caller owns source custody. */
#include <stddef.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#define ROOMS 5
#define OFFERS 32
#define HISTORY 128
static const char *const room_keys[ROOMS]={"bedchamber","garden","kitchen","laboratory","library"};
static const char *const room_text[ROOMS]={"I am in my bedchamber.","I am in my garden path.","I am in my kitchen and hearth.","I am in my laboratory.","I am in my library."};
static const char *const edge_text[ROOMS]={"I can make my way to my bedchamber.","I can make my way to my garden path.","I can make my way to my kitchen and hearth.","I can make my way to my laboratory.","I can make my way to my library."};
static int room(const char *s){int i;for(i=0;i<ROOMS;i++)if(!strncmp(s,room_text[i],strlen(room_text[i])))return i;return -1;}
static int move(const char *s){int i;if(strncmp(s,"move_",5))return -1;for(i=0;i<ROOMS;i++)if(!strcmp(s+5,room_keys[i]))return i;return -1;}
static int first(const unsigned *graph,int start,int target){int q[ROOMS],steps[ROOMS],head=0,tail=0,i,node,step;unsigned seen=1u<<start;if(start==target)return -1;q[tail]=start;steps[tail++]=-1;while(head<tail){node=q[head];step=steps[head++];for(i=0;i<ROOMS;i++)if((graph[node]&(1u<<i))&&!(seen&(1u<<i))){int f=step<0?i:step;if(i==target)return f;seen|=1u<<i;q[tail]=i;steps[tail++]=f;}}return -1;}
static int has(const char *const *offers,size_t n,const char *key){size_t i;for(i=0;i<n;i++)if(!strcmp(offers[i],key))return 1;return 0;}
static void add(const char *const *offers,size_t n,double *scores,const char *key,double value){size_t i;for(i=0;i<n;i++)if(!strcmp(offers[i],key)&&scores[i]<value)scores[i]=value;}
static void route(const unsigned *graph,int start,int target,const char *const *offers,size_t n,double *scores,double value){int r=first(graph,start,target);size_t i;if(r<0)return;for(i=0;i<n;i++)if(move(offers[i])==r&&scores[i]<value)scores[i]=value;}
static int bounded(const char *s,size_t max){size_t n=0;if(!s)return 0;while(n<=max&&s[n])n++;return n<=max;}
/* Fixed provider clauses, not general natural-language parsing. Match
 * the same affirmative boundaries as native public condition expression. */
static int condition_clause(const char *text,const char *phrase){
 size_t n=strlen(phrase),len;const char *p;
 while(*text==' ')text++;
 len=strlen(text);while(len&&text[len-1]==' ')len--;
 if(len==n&&!memcmp(text,phrase,n))return 1;
 for(p=text;p;){
  if(!strncmp(p,phrase,n)&&p[n]=='.'&&(p[n+1]==' '||p[n+1]=='\0'))return 1;
  p=strstr(p,". ");if(p)p+=2;
 }
 return 0;
}
/* Output is aligned to the authenticated offer order. Missing scores are zero.
 * Returns 0 on success; rejects malformed input without writing output.
 * No world map, clock, memory write, selector or motor authority. */
int minimus_tower_regulation(const char *current,const char *const *offers,size_t n,const char *const *remembered,size_t nh,double *out){
 unsigned graph[ROOMS]={0};double scores[OFFERS]={0};size_t i,j;int r,k,severe,tired,hungry,urgent,mental=0;
 if(!bounded(current,4096)||!out||!offers||!n||n>OFFERS||nh>HISTORY||(nh&&!remembered)||(r=room(current))<0)return -1;
 for(i=0;i<n;i++){if(!bounded(offers[i],64)||!*offers[i])return -1;for(j=0;j<i;j++)if(!strcmp(offers[i],offers[j]))return -1;}
 for(i=0;i<nh;i++){if(!bounded(remembered[i],4096))return -1;k=room(remembered[i]);if(k>=0)for(j=0;j<ROOMS;j++)if(strstr(remembered[i],edge_text[j]))graph[k]|=1u<<j;}
 graph[r]=0;for(i=0;i<n;i++){k=move(offers[i]);if(k>=0)graph[r]|=1u<<k;}
 severe=condition_clause(current,"I feel worn out");tired=severe||condition_clause(current,"I am getting tired");
 if(tired){add(offers,n,scores,"rest",severe?.08:.045);add(offers,n,scores,"sleep",severe?.20:.16);if(!has(offers,n,"rest")&&!has(offers,n,"sleep"))route(graph,r,0,offers,n,scores,severe?.20:.16);}
 urgent=condition_clause(current,"I am painfully hungry");hungry=urgent||condition_clause(current,"I could do with something to eat");
 if(hungry){add(offers,n,scores,"eat",urgent?.20:.16);add(offers,n,scores,"cook",urgent?.10:.075);if(!has(offers,n,"eat")&&!has(offers,n,"cook"))route(graph,r,2,offers,n,scores,urgent?.20:.14);}
 else for(i=0;i<n;i++)if(!strcmp(offers[i],"eat")||!strcmp(offers[i],"cook"))scores[i]=-.16;
 if(strstr(current,"I long for something to occupy my mind.")){
  const char *const tasks[]={"read","study","inspect","work"};for(i=0;i<4;i++)if(has(offers,n,tasks[i])){add(offers,n,scores,tasks[i],.09);mental=1;}
  if(!mental){route(graph,r,4,offers,n,scores,.09);route(graph,r,3,offers,n,scores,.09);}
 }
 memcpy(out,scores,n*sizeof *out);return 0;
}

/* Original supply_appraisal and trade_appraisal. Route pressure is evaluated
 * separately, using the remembered garden offer and a proven elapsed bound.
 * Completed bits represent actual attempts since the shelf perception,
 * not proof of adequate hidden stock. */
int minimus_tower_supply(const char *store,unsigned completed,
                         const char *const *offers,size_t n,double *out){
 static const char *const cues[]={"fuel is running low","water is running low",
  "edible provisions are running low"};
 static const char *const actions[]={"gather_fuel","draw_water","tend"};
 static const double pressure[]={.16,.16,.18};
 double scores[OFFERS]={0};
 size_t i,j;
 if(!out||!offers||!n||n>OFFERS||(completed&~7u)||
    (store&&!bounded(store,4096)))return -1;
 for(i=0;i<n;i++){
  if(!bounded(offers[i],64)||!*offers[i])return -1;
  for(j=0;j<i;j++)if(!strcmp(offers[i],offers[j]))return -1;
 }
 if(store&&strstr(store,"I can see Stores shelf.")){
  for(i=0;i<3;i++)
   if(!(completed&(1u<<i))&&strstr(store,cues[i]))
    add(offers,n,scores,actions[i],pressure[i]);
  if(!strstr(store,cues[2])&&
     (strstr(store,cues[0])||strstr(store,"tea is running low")))
   add(offers,n,scores,"trade",.14);
 }
 memcpy(out,scores,n*sizeof *out);
 return 0;
}

/* Original supply_route. The elapsed parameter is an independently established
 * lower bound on physical receipt duration since the last garden choice.
 * A caller without duration custody may pass zero, never a fabricated clock.
 * If there is no prior garden choice, the donor does not defer the route.
 */
int minimus_tower_supply_route(const char *store,unsigned completed,
                              int garden_known,unsigned garden_offers,
                              uint64_t elapsed,const char *const *offers,
                              size_t n,double *out){
 static const char *const cues[]={"fuel is running low","water is running low",
  "edible provisions are running low"};
 static const double pressures[]={.16,.16,.18};
 double scores[OFFERS]={0},pressure=0.;
 size_t i,j;
 if(!out||!offers||!n||n>OFFERS||(completed&~7u)||(garden_offers&~7u)||
    (garden_known!=0&&garden_known!=1)||
    (!garden_known&&(garden_offers||elapsed))||
    elapsed>UINT64_C(9007199254740991)||(store&&!bounded(store,4096)))return -1;
 for(i=0;i<n;i++){
  if(!bounded(offers[i],64)||!*offers[i])return -1;
  for(j=0;j<i;j++)if(!strcmp(offers[i],offers[j]))return -1;
 }
 if(store&&strstr(store,"I can see Stores shelf.")&&has(offers,n,"move_garden")){
  for(i=0;i<3;i++){
   unsigned bit=1u<<i;
   if((completed&bit)||!strstr(store,cues[i]))continue;
   if(garden_known&&!(garden_offers&bit)&&elapsed<100)continue;
   if(pressure<pressures[i])pressure=pressures[i];
  }
  add(offers,n,scores,"move_garden",pressure);
 }
 memcpy(out,scores,n*sizeof *out);return 0;
}

/* Certified V1.0 tower_prospective deferred_need + unavailable_activity.
 * This is a pure appraisal, not a commitment mutation or a motor grant.
 * Caller must establish ownership, exact current offers, prior observation,
 * actual replenishment outcomes and source-ledger elapsed intervals.
 * A missing prior observation is represented by known=0, not a fake zero
 * elapsed interval. Result codes correspond to the original reason strings. */
static int prospective_room(const char *key){
 int i;if(!key)return -1;for(i=0;i<ROOMS;i++)if(!strcmp(key,room_keys[i]))return i;return -1;
}
static int prospective_action(const char *key){
 static const char *const actions[]={"read","work","study","inspect","diary","tea",
 "cook","eat","rest","sleep","tend","prepare","gather_fuel","draw_water","preserve"};
 size_t i;if(!key)return 0;for(i=0;i<sizeof actions/sizeof actions[0];i++)if(!strcmp(key,actions[i]))return 1;return 0;
}
/* Return -1 invalid, 0 no deferral, 1 appetite_satisfied,
 * 2 last_observed_supply_not_low, 3 recently_observed_unavailable,
 * 4 currently_unavailable, 5 awaiting_observed_replenishment. */
int minimus_tower_prospective_defer(const char *action,const char *destination,
 const char *current,const char *store,int feasible,int garden_known,int garden_offered,
 uint64_t garden_elapsed,int known,int offered,uint64_t elapsed,
 const char *observed,int rechecked){
 const char *cue=NULL;int r,target,blocked;
 if(!prospective_action(action)||(target=prospective_room(destination))<0||
    !bounded(current,4096)||(r=room(current))<0||
    (store&&!bounded(store,4096))||(observed&&!bounded(observed,4096))||
    (feasible!=0&&feasible!=1)||(garden_known!=0&&garden_known!=1)||
    (garden_offered!=0&&garden_offered!=1)||(known!=0&&known!=1)||
    (offered!=0&&offered!=1)||(rechecked!=0&&rechecked!=1)||
    (!garden_known&&(garden_offered||garden_elapsed))||
    (!known&&(offered||elapsed||observed||rechecked))||
    garden_elapsed>UINT64_C(9007199254740991)||elapsed>UINT64_C(9007199254740991))return -1;
 if((!strcmp(action,"eat")||!strcmp(action,"cook"))&&
    !condition_clause(current,"I am painfully hungry")&&!condition_clause(current,"I could do with something to eat"))return 1;
 if(!strcmp(action,"gather_fuel"))cue="fuel is running low";
 else if(!strcmp(action,"draw_water"))cue="water is running low";
 else if(!strcmp(action,"tend"))cue="edible provisions are running low";
 if(cue){
  if(store&&*store&&!strstr(store,cue))return 2;
  if(r!=1&&garden_known&&!garden_offered&&garden_elapsed<100)return 3;
 }
 if(target==r)return feasible?0:4;
 if(known&&!offered&&observed&&strstr(observed,"I can see Stores shelf.")){
  blocked=(!strcmp(action,"tea")&&strstr(observed,"I can see Kettle.")&&
       strstr(observed,"I can see that my tea is running low."))||
      (!strcmp(action,"preserve")&&strstr(observed,"I can see Stove."));
  if(blocked&&!rechecked)return 5;
 }
 if(known&&!offered&&elapsed<100)return 3;
 return 0;
}
/* Exact V1.0 remembered task routing. Only the current authenticated
 * move offers authorize the first hop. Sorted room traversal matches the
 * donor's BFS. Return a feasible offer index, -1 no route, -2 invalid. */
int minimus_tower_prospective_step(const char *current,const char *destination,
 const char *action,const char *const *offers,size_t n,
 const char *const *remembered,size_t nh){
 unsigned graph[ROOMS]={0};int r,target,k,step;size_t i,j;
 if(!bounded(current,4096)||(r=room(current))<0||
    (target=prospective_room(destination))<0||!prospective_action(action)||
    !offers||!n||n>OFFERS||nh>HISTORY||(nh&&!remembered))return -2;
 for(i=0;i<n;i++){
  if(!bounded(offers[i],64)||!*offers[i])return -2;
  for(j=0;j<i;j++)if(!strcmp(offers[i],offers[j]))return -2;
 }
 for(i=0;i<nh;i++){
  if(!bounded(remembered[i],4096))return -2;
  k=room(remembered[i]);
  if(k>=0)for(j=0;j<ROOMS;j++)if(strstr(remembered[i],edge_text[j]))graph[k]|=1u<<j;
 }
 if(r==target){for(i=0;i<n;i++)if(!strcmp(offers[i],action))return (int)i;return -1;}
 graph[r]=0;
 for(i=0;i<n;i++){k=move(offers[i]);if(k>=0)graph[r]|=1u<<k;}
 step=first(graph,r,target);
 if(step>=0)for(i=0;i<n;i++)if(move(offers[i])==step)return (int)i;
 return -1;
}

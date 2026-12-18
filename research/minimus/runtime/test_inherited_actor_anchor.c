/* Native donor seam diagnostic; no authenticated admission or motor path.
 * Keep this out of production until historical rows have reliable actor IDs. */
#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
static int person_anchor(const char *actor,const char *observation,const char *key,const char *offer){
 const char *scene=NULL,*want=NULL,*p;
 if(!strcmp(actor,"Rosa Brandl")){
  scene="I see Rosa Brandl here with me.";
  if(!strcmp(key,"converse"))want="I could speak with Rosa Brandl.";
  if(!strcmp(key,"trade"))want="I could exchange provisions with Rosa Brandl.";
  if(!strcmp(key,"settle_account"))want="I could attend to my account with Rosa Brandl.";
 }else if(!strcmp(actor,"Mr. McFeely")){
  scene="I see Mr. McFeely at the garden path.";
  if(!strcmp(key,"meet_carrier"))want="I could speak with Mr. McFeely.";
 }
 if(!scene||!want||strcmp(offer,want))return 0;
 /* Deliberately fail closed on quoted testimony, including nested
  * apparent sighting sentences. Apostrophes in ordinary words are allowed. */
 if(strchr(observation,'"')||strstr(observation,"\xe2\x80\x9c")||strstr(observation,"\xe2\x80\x9d"))return 0;
 for(p=observation;(p=strstr(p,scene))!=NULL;p++){
  size_t n=strlen(scene);
  if((p==observation||(p-observation>=2&&p[-2]=='.'&&p[-1]==' '))&&(!p[n]||(p[n]==' '&&p[n+1]=='I'&&p[n+2]==' ')))return 1;
 }
 return 0;
}
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;char *candidate;
 if(argc!=6)return 2;
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 assert(sqlite3_create_function(db,"rt10_exact_overlap",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_overlap_exact,NULL,NULL)==SQLITE_OK);
 candidate=sqlite3_mprintf("%s %s",argv[3],argv[5]);assert(candidate);
 assert(sqlite3_prepare_v2(db,"SELECT rt10_exact_overlap(?1,?2)",-1,&q,NULL)==SQLITE_OK);
 assert(TEXT(1,argv[2])&&TEXT(2,candidate)&&sqlite3_step(q)==SQLITE_ROW);
 printf("{\"lexical\":%d,\"typed_actor_anchor\":%d}\n",sqlite3_column_int(q,0),person_anchor(argv[1],argv[3],argv[4],argv[5]));
 sqlite3_finalize(q);sqlite3_free(candidate);sqlite3_close(db);return 0;
}

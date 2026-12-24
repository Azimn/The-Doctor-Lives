/* Actual final selector on fixture-ranked rows. No memory admission, changed
 * motor policy, or replay of historical state is claimed. */
#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
static void run(sqlite3 *db,const char *label,const char *text,int winner,int expect){
 sqlite3_stmt *q=NULL; sqlite3_str *out; char *result; int found;
 assert(sqlite3_exec(db,"DROP TABLE IF EXISTS temp.rt10_cue",NULL,NULL,NULL)==SQLITE_OK);
 assert(sqlite3_prepare_v2(db,"UPDATE rt10_ranked SET text=?1 WHERE id='older'",-1,&q,NULL)==SQLITE_OK);
 assert(sqlite3_bind_text(q,1,text,-1,SQLITE_STATIC)==SQLITE_OK&&sqlite3_step(q)==SQLITE_DONE);
 sqlite3_finalize(q);q=NULL;
 out=sqlite3_str_new(db);sqlite3_str_appendall(out,"{\"case\":");
 assert(bridge_json(out,label)&&rt10_selection(db,out,winner));
 sqlite3_str_appendchar(out,1,'}');result=sqlite3_str_finish(out);assert(result);
 assert(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.candidate_record_ids[4]')='older',EXISTS(SELECT 1 FROM json_each(?1,'$.selected_record_ids') WHERE value='older'),json_array_length(?1,'$.selected_record_ids')",-1,&q,NULL)==SQLITE_OK);
 assert(sqlite3_bind_text(q,1,result,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW);
 assert(sqlite3_column_int(q,0)==1&&sqlite3_column_int(q,2)==4);
 found=sqlite3_column_int(q,1);assert(found==expect);
 puts(result);sqlite3_finalize(q);sqlite3_free(result);
}
int main(void){
 sqlite3 *db=NULL;assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 assert(sqlite3_create_function(db,"rt09_overlap",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,bridge_sql_overlap,NULL,NULL)==SQLITE_OK);
 assert(sqlite3_exec(db,"CREATE TABLE relationships(display_name TEXT);CREATE TEMP TABLE rt10_owned(id TEXT);CREATE TEMP TABLE rt10_bonus(memory TEXT);CREATE TEMP TABLE rt10_direct(id TEXT,score REAL,updated_tick INTEGER,created_tick INTEGER);CREATE TEMP TABLE rt10_ranked(id TEXT,activated REAL,updated_tick INTEGER,created_tick INTEGER,kind TEXT,text TEXT,tags_json TEXT,external INTEGER);INSERT INTO rt10_ranked VALUES('first',.84,5,5,'observation','room','[]',0),('second',.83,5,5,'observation','room','[]',0),('third',.82,5,5,'observation','room','[]',0),('fourth',.81,5,5,'observation','room','[]',0),('older',.80,1,1,'observation','room','[]',0);INSERT INTO rt10_direct SELECT id,activated,updated_tick,created_tick FROM rt10_ranked;",NULL,NULL,NULL)==SQLITE_OK);
 run(db,"no-action-cue","I reached the adjoining room.",0,0);
 run(db,"explore-cue","I examined evidence.",0,1);
 run(db,"same-text-different-action","I examined evidence.",2,0);
 run(db,"near-match-not-cue","I examined evidences.",0,0);
 assert(sqlite3_close(db)==SQLITE_OK);return 0;
}

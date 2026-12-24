"""Matched native reply helper, actual lexer, and synthetic authenticated-shape rows."""
import ctypes as C, hashlib,json,pathlib, subprocess,sys,tempfile
R=pathlib.Path(sys.argv[4]).resolve();sys.path.insert(0,str(R))
previous=pathlib.Path(sys.argv[1]);fixture=pathlib.Path(sys.argv[2]).read_text();cc=sys.argv[3]
from test_reply_custody import P
P=P[:P.index('static const char *col_text')]+P[P.index('static void hex_digest'):]
def J(x):return json.dumps(x,separators=(',',':'))
def sql(x):return "'"+str(x).replace("'","''")+"'"
class Move(C.Structure):_fields_=[('offset',C.c_size_t),('length',C.c_size_t),('flags',C.c_uint)]
def cases(lib):
 def make(body,obs='I am in my laboratory. I see Rosa Brandl here with me. I am getting tired.',form=2):
  text=('I hear Rosa Brandl say: '+body if form==1 else 'I heard Rosa Brandl say, “'+body+'”')
  b=text.encode();off=C.c_size_t();n=C.c_size_t()
  m=(Move*16)()
  assert lib.md_tower_speech_bounds(b'Rosa Brandl',b,len(b),C.byref(off),C.byref(n))==form
  count=lib.md_segment(b[off.value:off.value+n.value],n.value,m)
  spans=[dict(offset=off.value+x.offset,length=x.length,flags=x.flags) for x in m[:max(0,count)]]
  questions=[x for x in spans if x['flags']&1]
  h=hashlib.sha256(b).hexdigest()
  updates=[
  f"UPDATE memories SET text={sql(text)} WHERE id='mr'",f"UPDATE events SET payload_json=json_set(payload_json,'$.text',{sql(text)}) WHERE id='r'",
  f"UPDATE meta SET value=json_set(value,'$.content_sha256',{sql(h)},'$.question_spans',json({sql(J(questions))})) WHERE key='expression:event-intent:r'",
  f"UPDATE meta SET value=json_set(value,'$.content_sha256',{sql(h)},'$.spans',json({sql(J(spans))})) WHERE key='expression:heard-moves:mr'",
  f"UPDATE meta SET value=json_set(value,'$.reply_candidate',json_object('event_id','r','memory_id','mr','actor','Rosa Brandl','content_sha256',{sql(h)})) WHERE key='expression:tower-intent:p'",
  f"UPDATE memories SET text={sql(obs)} WHERE id='obs'",f"UPDATE events SET payload_json=json_object('text',{sql(obs)}) WHERE id='eo'",
  "CREATE TEMP TABLE rt10_allowed AS SELECT * FROM rt10_memory_owned"
  ]
  return ';'.join(updates)+';'
 both='I am in my laboratory. I see Rosa Brandl here with me. I feel worn out and find it hard to concentrate. I am painfully hungry.'
 moderate='I see Rosa Brandl here with me. I am getting tired. I could do with something to eat.'
 neg='I see Rosa Brandl here with me. I am not tired. I am painfully hungry.'
 t=make('Are you tired? Are you hungry?',both)
 tests=[
 ('direct retained',make('Are you tired?',both),1,1),
 ('preface retained',make('Good day. Are you tired?',both),1,1),
 ('both severe',t,0,4),
 ('both moderate',make('Are you worn out? Do you need food?',moderate),0,4),
 ('both legacy',make('Are you tired? Are you hungry?',both,form=1),0,4),
 ('negative fatigue',make('Are you tired? Are you hungry?',neg),0,5),
 ('reverse yes',make('Are you hungry? Are you worn out?',both),0,6),
 ('reverse no',make('Do you need food? Are you tired?',neg),0,7),
 ('reverse legacy',make('Are you hungry? Are you tired?',both,form=1),0,6),
 ('only fatigue',make('Are you tired? Are you hungry?'),0,0),
 ('only hunger',make('Are you tired? Are you hungry?','I see Rosa Brandl here with me. I am painfully hungry.'),0,0),
 ('neither',make('Are you tired? Are you hungry?','I see Rosa Brandl here with me.'),0,0),
 ('contradictory fatigue',make('Are you tired? Are you hungry?',both+' I am not tired.'),0,0),
 ('contradictory hunger',make('Are you tired? Are you hungry?',both+' I am not hungry.'),0,0),
 ('duplicate topic',make('Are you tired? Are you worn out?',both),0,0),
 ('unknown topic',make('Are you tired? Is the flask sealed?',both),0,0),
 ('three questions',make('Are you tired? Are you hungry? Is the flask sealed?',both),0,0),
 ('quoted question',make('Are you tired? Henry asked "Are you hungry?"',both),0,0),
 ('contrast',make('Are you tired, and are you hungry?',both),0,0),
 ('preface plus pair',make('Good day. Are you tired? Are you hungry?',both),0,0),
 ('retraction',make('Are you tired? Are you hungry? Never mind.',both),0,0),
 ('partial quoted observation',make('Are you tired? Are you hungry?','Rosa said: I am getting tired. I am painfully hungry.'),0,0),
 ('unowned heard',t+"DELETE FROM rt10_memory_owned WHERE id='mr';",0,0),
 ('conflict heard',t+"DELETE FROM rt10_allowed WHERE id='mr';",0,0),
 ('conflict observation',t+"DELETE FROM rt10_allowed WHERE id='obs';",0,0),
 ('protected observed',t+"UPDATE memories SET tags_json='[\"protected\"]' WHERE id='obs';",0,0),
 ('protected heard',t+"UPDATE memories SET tags_json='[\"private_only\"]' WHERE id='mr';",0,0),
 ('altered second question offset',t+"UPDATE meta SET value=json_set(value,'$.question_spans[1].offset',1) WHERE key='expression:event-intent:r';",0,0),
 ('altered first question offset',t+"UPDATE meta SET value=json_set(value,'$.question_spans[0].offset',1) WHERE key='expression:event-intent:r';",0,0),
 ('altered lexical offset',t+"UPDATE meta SET value=json_set(value,'$.spans[1].offset',1) WHERE key='expression:heard-moves:mr';",0,0),
 ('altered lexical length',t+"UPDATE meta SET value=json_set(value,'$.spans[0].length',1) WHERE key='expression:heard-moves:mr';",0,0),
 ('altered digest',t+"UPDATE meta SET value=json_set(value,'$.content_sha256','forged') WHERE key IN ('expression:heard-moves:mr','expression:event-intent:r');",0,0),
 ('altered candidate digest',t+"UPDATE meta SET value=json_set(value,'$.reply_candidate.content_sha256','wrong') WHERE key='expression:tower-intent:p';",0,0),
 ('wrong source actor',t+"UPDATE events SET payload_json=json_set(payload_json,'$.actor','Henry Frankenstein') WHERE id='r';",0,0),
 ('unsegmented',t+"UPDATE meta SET value=json_set(value,'$.status','unsegmented') WHERE key='expression:heard-moves:mr';",0,0),
 ('truncated question array',t+"UPDATE meta SET value=json_remove(value,'$.question_spans[1]') WHERE key='expression:event-intent:r';",0,0),
 ('wrong question order',t+"UPDATE meta SET value=json_set(value,'$.question_spans',json_array(json_extract(value,'$.question_spans[1]'),json_extract(value,'$.question_spans[0]'))) WHERE key='expression:event-intent:r';",0,0),
 ('float offset',t+"UPDATE meta SET value=json_set(value,'$.question_spans[0].offset',CAST(json_extract(value,'$.question_spans[0].offset') AS REAL)) WHERE key='expression:event-intent:r';",0,0),
 ('missing projection',t+"DELETE FROM meta WHERE key='expression:heard-moves:mr';",0,0),
 ('stale observed',t+"UPDATE memories SET created_tick=3 WHERE id='obs';UPDATE events SET tick=3 WHERE id='eo';",0,0),
 ]
 tests=[(label,setup,new,new) for label,setup,old,new in tests]
 nothungry='I am in my laboratory. I see Rosa Brandl here with me. I am not hungry.'
 notboth=nothungry+' I am not tired.'
 yesfatigue=nothungry+' I am getting tired.'
 n=make('Are you hungry?',nothungry)
 tests.extend([
 ('negative direct',n,0,10),
 ('negative legacy',make('Do you need food?',nothungry,form=1),0,10),
 ('negative preface',make('Good day. Are you hungry?',nothungry),0,10),
 ('fatigue yes hunger no',make('Are you tired? Are you hungry?',yesfatigue),0,11),
 ('reverse fatigue yes hunger no',make('Are you hungry? Are you tired?',yesfatigue),0,12),
 ('both no',make('Are you tired? Are you hungry?',notboth),0,13),
 ('reverse both no',make('Are you hungry? Are you tired?',notboth),0,14),
 ('absence not negative',make('Are you hungry?','I see the hearth.'),0,0),
 ('quoted negative',make('Are you hungry?','I read a card: “Yesterday. I am not hungry. End.”'),0,0),
 ('negative plus positive',make('Are you hungry?',nothungry+' I am painfully hungry.'),0,0),
 ('negative unowned observation',n+ "DELETE FROM rt10_memory_owned WHERE id='obs';",0,0),
 ('negative suppressed observation',n+"DELETE FROM rt10_allowed WHERE id='obs';",0,0),
 ('negative protected observation',n+"UPDATE memories SET tags_json='[\"private_only\"]' WHERE id='obs';",0,0),
 ('negative wrong observation event',n+"UPDATE events SET payload_json='{}' WHERE id='eo';",0,0),
 ('negative stale observation',n+"UPDATE memories SET created_tick=3 WHERE id='obs';UPDATE events SET tick=3 WHERE id='eo';",0,0),
 ('negative external observation',n+"UPDATE memories SET external=1 WHERE id='obs';",0,0),
 ('negative quoted question',make('Henry asked "Are you hungry?"',nothungry),0,0),
 ('negative both contradictory',make('Are you tired? Are you hungry?',notboth+' I am getting tired.'),0,0),
 ])
 return tests
def compile_arm(d,arm,hdr,tests):
 c=d/(arm+'.c');exe=d/arm
 main=r'''
static void sql(sqlite3 *db,const char *s){char *e=NULL;if(sqlite3_exec(db,s,NULL,NULL,&e)!=SQLITE_OK){fprintf(stderr,"%s\n",e);exit(1);}}
static void trial(const char *label,const char *change,int want){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;int got;
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);sql(db,FIXTURE);sql(db,change);
 assert(co_reply_realize(db,"p","k"));
 assert(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.reply_condition'),(SELECT content FROM emissions) FROM meta WHERE key='expression:tower-intent:p'",-1,&q,NULL)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW);
 got=sqlite3_column_int(q,0);printf("%s,%s,%s,%d,%s\n",sqlite3_libversion(),ARM,label,got,sqlite3_column_text(q,1));
 assert(got==want);assert(!strcmp((const char*)sqlite3_column_text(q,1),co_answers[want]));sqlite3_finalize(q);sqlite3_close(db);
}
int main(void){
'''
 for name,setup,b,n in tests:main+=f'trial({J(name)},{json.dumps(setup,ensure_ascii=False)},{b if arm=="prior" else n});\n'
 main+='return 0;}'
 c.write_text(P+hdr.read_text().split('/* The caller owns',1)[0]+'\n#define ARM '+J(arm)+'\n#define FIXTURE '+json.dumps(fixture,ensure_ascii=False)+'\n'+main)
 subprocess.run([cc,'-std=c99','-O1','-I'+str(R),str(c),str(R/'dialogue_moves.c'),'-lsqlite3','-lcrypto','-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp);so=d/'moves.so'
 subprocess.run(['gcc','-std=c99','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(R/'dialogue_moves.c'),'-o',str(so)],check=True)
 lib=C.CDLL(str(so));lib.md_tower_speech_bounds.argtypes=[C.c_char_p,C.c_char_p,C.c_size_t,C.POINTER(C.c_size_t),C.POINTER(C.c_size_t)]
 lib.md_segment.argtypes=[C.c_char_p,C.c_size_t,C.POINTER(Move)]
 f=cases(lib)
 compile_arm(d,'prior',previous,f);compile_arm(d,'candidate',R/'certified_reply.h',f)

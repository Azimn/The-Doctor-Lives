"""Execute the pinned/patched journal-selection SQL and extracted C guards.
Uses the installed SQLite ABI and exact native recall_text, not the Tower host.
Usage: python probe.py old.h new.h ph_recall_native.c
"""
import ctypes as ct
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

STUB = r'''
#include <string.h>
#include <stddef.h>
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
extern int sqlite3_open(const char *,sqlite3 **);
extern int sqlite3_close(sqlite3 *);
extern int sqlite3_exec(sqlite3 *,const char *,void *,void *,char **);
extern int sqlite3_prepare_v2(sqlite3 *,const char *,int,sqlite3_stmt **,const char **);
extern int sqlite3_bind_text(sqlite3_stmt *,int,const char *,int,void (*)(void *));
extern int sqlite3_step(sqlite3_stmt *);
extern int sqlite3_column_type(sqlite3_stmt *,int);
extern int sqlite3_column_bytes(sqlite3_stmt *,int);
extern const unsigned char *sqlite3_column_text(sqlite3_stmt *,int);
extern int sqlite3_finalize(sqlite3_stmt *);
enum { SQLITE_OK=0, SQLITE_TEXT=3, SQLITE_ROW=100, SQLITE_DONE=101 };
extern int ph_recall_text(const char *,char *,size_t);
static const char *col_text(sqlite3_stmt *q,int col) {
 return (const char *)sqlite3_column_text(q,col);
}
int replay(const char *json,char *out,size_t cap) {
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;const char *v=NULL;int result=-2;
 if(sqlite3_open(":memory:",&db)!=SQLITE_OK)goto done;
 if(sqlite3_exec(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT)",NULL,NULL,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO meta VALUES('phantasmagorium:minimus-event:probe',?1)",-1,&q,NULL)!=SQLITE_OK||
    sqlite3_bind_text(q,1,json,-1,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db, QUERY, -1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 result=-1;
 VALIDATE
 if(!(v=col_text(q,2)))goto done;
 result=ph_recall_text(v,out,cap);
 done: sqlite3_finalize(q);sqlite3_close(db);return result;
}
'''
def compile_arm(root, name, src, recall):
    query = re.search(r'("SELECT json_extract\(value,\'\$\.night\'\),json_extract.+?LIMIT 90")',src)[1]
    guard = re.search(r'   if\(sqlite3_column_type\(q,5\).*?goto done;',src,re.S)
    c = STUB.replace("QUERY",query).replace("VALIDATE",guard[0] if guard else "")
    (root/f"{name}.c").write_text(c)
    lib = root/f"{name}.so"
    subprocess.run([os.getenv("CC","cc"),"-shared","-fPIC","-std=c99","-pedantic","-Wall","-Wextra","-Werror",
        str(root/f"{name}.c"),str(recall),"-l:libsqlite3.so.0","-lm","-o",str(lib)],check=True)
    fn=ct.CDLL(str(lib)).replay
    fn.argtypes=[ct.c_char_p,ct.c_void_p,ct.c_size_t]
    fn.restype=ct.c_int
    return fn

with tempfile.TemporaryDirectory() as name:
    root=Path(name)
    old,new=(compile_arm(root,tag,Path(p).read_text(),Path(sys.argv[3]).resolve())
             for tag,p in zip(("old","new"),sys.argv[1:3]))
    fixtures=[
        ("normal","I heard the clock.",1,1),
        ("unicode","I saw Étienne’s lamp. 🌕",1,1),
        ("unicode truncation","🌕"*701,1,1),
        ("number",42,1,-1),
        ("boolean",True,1,-1),
        ("array",["not an account"],1,-1),
        ("object",{"report":"not an account"},1,-1),
        ("empty","",1,-1),
        ("null",None,-1,-1),
    ]
    rows=[]
    for label,report,want_old,want_new in fixtures:
        wire=json.dumps(dict(night=1,operation="sleep",recall_strength=.8,impact=.3,report=report),ensure_ascii=False).encode()
        out=[]
        for f,want in ((old,want_old),(new,want_new)):
            buf=ct.create_string_buffer(b"untouched",2820)
            result=f(wire,buf,len(buf))
            assert result==want,(label,result,want)
            assert ((buf.value!=b"untouched")==(result==1)),label
            out.append(buf.value.decode())
        if want_new==1:
            assert out[0]==out[1]=="I recall a dream: "+report[:700]
        rows.append({"fixture":label,"old":want_old,"patched":want_new,
                     "old_output_changed":out[0]!="untouched","patched_output_changed":out[1]!="untouched"})
    print(json.dumps({"checks":len(rows),"results":rows},indent=2))

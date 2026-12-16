"""Exercise the actual native experience-to-Expression selection over synthetic
receipt rows, using the same terminal-stream query and parser as production."""
import ctypes as C
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile

HERE=pathlib.Path(__file__).resolve().parent
BRIDGE=r'''
#include <sqlite3.h>
#include <string.h>
#include <stdint.h>
#include <stdio.h>
static const char *col_text(sqlite3_stmt *q,int i){
 return (const char *)sqlite3_column_text(q,i);
}
'''
def run(cc):
    progress=(HERE/"tower_source_progress.h").read_text()
    parser=progress[progress.index("static int tsp_hex("):progress.index("static int tsp_world(")]
    source=BRIDGE+"\n#define TSP_MAX_SEQUENCE 9007199254740991LL\n"+parser+r'''
#include "certified_tower_experience.h"
int report(const char *path,const char *epoch,long long wake,long long after,char *out,char *mid){
 sqlite3 *db=NULL;TxEpisode e;const char *text=NULL;int ok;
 if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK){sqlite3_close(db);return -1;}
 if(sqlite3_exec(db,"CREATE TEMP TABLE rt10_memory_owned AS SELECT id FROM fixture_owned",NULL,NULL,NULL)!=SQLITE_OK){sqlite3_close(db);return -2;}
 ok=co_expression_activity(db,epoch,wake,after,&text,&e);
 if(ok&&text){strcpy(out,text);strcpy(mid,e.memory);}
 sqlite3_close(db);
 return !ok?-3:text?1:0;
}
'''
    with tempfile.TemporaryDirectory() as td:
        td=pathlib.Path(td);(td/"bridge.c").write_text(source)
        so=td/"report.so"
        subprocess.run([cc,"-std=c99","-O2","-Wall","-Wextra","-Werror","-pedantic","-Wno-unused-function","-shared","-fPIC","-I",str(HERE),str(td/"bridge.c"),str(HERE/"tower_experience.c"),"-lsqlite3","-o",str(so)],check=True)
        lib=C.CDLL(str(so));lib.report.argtypes=[C.c_char_p,C.c_char_p,C.c_longlong,C.c_longlong,C.c_char_p,C.c_char_p];lib.report.restype=C.c_int
        dbpath=td/"fixture.db"
        db=sqlite3.connect(dbpath)
        db.executescript("""
        CREATE TABLE commitments(id,source,status,outcome,updated_tick);
        CREATE TABLE policy_decisions(id,selected_action,tick,state_pressure_json,trigger);
        CREATE TABLE meta(key PRIMARY KEY,value);
        CREATE TABLE events(id,source,tick,payload_json,kind,external,evidence_class);
        CREATE TABLE memories(id,source,source_event_id,kind,external,evidence_class,text,created_tick,active);
        CREATE TABLE fixture_owned(id PRIMARY KEY);
        """)
        prefix="virtual-world:small-tower:test:"
        def add(n,operation,tick,own=True,status="kept"):
            p="p"+str(n);mid="m"+str(n);origin="o"+str(n);eid="e"+str(n);cid="telos_tower_"+p
            h=("%064x"%n);tag="L"+str(n)+"-"+h[:32]
            kind="virtual_world_action" if status=="kept" else "virtual_world_observation"
            source=prefix+("action:" if status=="kept" else "observation:")+tag
            text="Private words must not be copied." if status=="kept" else "I could not complete my intended activity."
            db.execute("INSERT INTO commitments VALUES(?,?,?,?,?)",(cid,"telos:native:tower:"+p,status,text,tick))
            db.execute("INSERT INTO policy_decisions VALUES(?,?,?,?,?)",(p,operation,tick-1,json.dumps({"observation_memory_id":origin}),"native_situated_source_choice"))
            db.execute("INSERT INTO meta VALUES(?,?)",("telos:tower-outcome:"+p,json.dumps(dict(commitment_id=cid,origin_policy_id=p,status=status,source_event_id=eid,source_memory_id=mid))))
            db.execute("INSERT INTO meta VALUES(?,?)",("small-tower:native-verified-outcome:"+p,json.dumps(dict(status=status,memory_id=mid,event_id=tag,source_sha256=h,operation=operation))))
            db.execute("INSERT INTO events VALUES(?,?,?,?,?,0,'lived_runtime_memory')",(eid,source,tick,json.dumps({"text":text}),kind))
            db.execute("INSERT INTO memories VALUES(?,?,?,?,0,'lived_runtime_memory',?,?,1)",(mid,source,eid,kind,text,tick))
            db.execute("INSERT INTO memories VALUES(?,?,?,?,0,'lived_runtime_memory',?,?,1)",(origin,prefix+"observation:"+"a"*48,"origin"+str(n),"virtual_world_observation","I am in my library.",tick-1))
            db.execute("INSERT INTO fixture_owned VALUES(?)",(origin,))
            if own:db.execute("INSERT INTO fixture_owned VALUES(?)",(mid,))
        def report(after=10,wake=30,epoch="test"):
            db.commit()
            out=C.create_string_buffer(256);mid=C.create_string_buffer(101)
            rc=lib.report(str(dbpath).encode(),epoch.encode(),wake,after,out,mid)
            return rc,out.value.decode(),mid.value.decode()
        assert report()==(0,"","")
        add(1,"read",12)
        intact=(1,"Good day. I have done some reading since we last spoke.","m1")
        assert report()==intact
        db.execute("DELETE FROM fixture_owned WHERE id='m1'")
        assert report()==(0,"","")
        db.execute("INSERT INTO fixture_owned VALUES('m1')")
        assert report()==intact
        db.execute("UPDATE memories SET text=text WHERE id='m1'")
        assert report()==intact
        assert report(after=12)==(0,"","")
        assert report(wake=12)==(0,"","")
        assert report(epoch="foreign")== (0,"","")
        add(2,"diary",14)
        add(3,"read",15,own=False)
        add(4,"tend",16,status="broken")
        assert report()==intact
        add(5,"draw_water",17)
        water=(1,"Good day. I have drawn water since we last spoke.","m5")
        assert report()==water
        db.execute("DELETE FROM fixture_owned WHERE id='o5'")
        assert report()==intact
        db.execute("INSERT INTO fixture_owned VALUES('o5')")
        assert report()==water
        db.execute("UPDATE meta SET value=json_set(value,'$.operation','read') WHERE key='small-tower:native-verified-outcome:p5'")
        assert report()[0]==-3
        db.execute("UPDATE meta SET value=json_set(value,'$.operation','draw_water') WHERE key='small-tower:native-verified-outcome:p5'")
        assert report()==water
        db.close()
        print(json.dumps(dict(compiler=cc,scope="native_receipt_projection_fixture",intact=1,lesion=0,sham=1,restored=1,private_activity_excluded=True,failed_activity_excluded=True,stale_activity_excluded=True,library_bytes=so.stat().st_size)))
if __name__=="__main__":
    assert __debug__
    run(sys.argv[1] if len(sys.argv)>1 else "gcc")

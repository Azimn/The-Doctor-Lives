"""Replay the exact baseline and patched association SQL against SQLite."""
import ast, ctypes, json, math, os, re, sqlite3, subprocess, sys, tempfile
from pathlib import Path

def extract(path):
    s=Path(path).read_text().split("static int dream_association_apply(",1)[1]
    a=s.split("const char *sql_parts[]={",1)[1].split("\n };",1)[0]
    return "".join(ast.literal_eval(x) for x in re.findall(r'^\s*("(?:[^"\\]|\\.)*")',a,re.M))

def fixture(report, recalled, tags, tick, sql, *, cue_ids=("cue","cue")):
    db=sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE memories(id TEXT PRIMARY KEY,created_tick INTEGER,text TEXT,source TEXT,
      active INTEGER,external INTEGER,evidence_class TEXT,kind TEXT,tags_json TEXT);
    CREATE TEMP TABLE rt10_direct(id TEXT PRIMARY KEY,access REAL,query_hits INTEGER,score REAL,dream_bonus REAL);
    CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    CREATE TEMP TABLE rt10_query(word TEXT);
    CREATE TEMP TABLE rt10_scope(required INTEGER);
    INSERT INTO rt10_scope VALUES(1);
    """)
    tag="phantasmagorium:minimus-event:"
    j=dict(recollection_memory_id="recall",source_memory_id="sleep",source_sha256="source",
      version="minimus-compact-native-v1",operation="sleep",epistemic_status="dreamed_not_lived",
      factual_memory_eligible=False,world_authority=False,motor_authority=False,
      night=1,recalled_night=1,recalled_event_key=tag+"source",recalled_source_memory_id="sleep",
      report=report,cue_ids=cue_ids,recalled_cue_ids=("cue","cue"))
    db.execute("INSERT INTO meta VALUES(?,?)",(tag+"source",json.dumps(j,ensure_ascii=False)))
    for row in [("recall",20,recalled,"phantasmagorium:dream-recollection:source",1,1,"dreamed_not_lived","dream_recollection","[]"),
                ("sleep",20,"sleep event","fixture:source",1,0,"lived_runtime_memory","activity","[]"),
                ("cue",18,"lived cue","fixture:source",1,0,"lived_runtime_memory","observation",json.dumps(tags))]:
        db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?)",row)
        db.execute("INSERT INTO rt10_memory_owned VALUES(?)",row[:1])
        db.execute("INSERT INTO rt10_direct VALUES(?,1,0,1,0)",row[:1])
    before=list(db.execute("SELECT * FROM memories ORDER BY id"))
    db.execute(sql,(tick,))
    score, bonus=db.execute("SELECT score,dream_bonus FROM rt10_direct WHERE id='cue'").fetchone()
    assert math.isclose(score,1+bonus)
    assert before==list(db.execute("SELECT * FROM memories ORDER BY id"))
    assert len(list(db.execute("SELECT * FROM meta")))==1
    return bonus

with tempfile.TemporaryDirectory() as temp:
    lib=Path(temp)/"recall.so"
    subprocess.run([os.getenv("CC","cc"),"-shared","-fPIC","-std=c99","-Werror","-Wall","-Wextra","-pedantic",
                   sys.argv[3],"-lm","-o",str(lib)],check=True)
    fn=ctypes.CDLL(str(lib)).ph_recall_text
    fn.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t]
    def native(text):
        b=ctypes.create_string_buffer(2820)
        assert fn(text.encode(),b,len(b))==1
        return b.value.decode()
    old,new=map(extract,sys.argv[1:3])
    short="I saw Étienne’s lamp."
    long="🌕"*699+"é"+"x"
    threshold="🌕"*700
    cases=[
      ("short",short,native(short),[],20,1,1),
      ("700 exact",threshold,native(threshold),[],20,1,1),
      ("701 native text",long,native(long),[],20,0,1),
      ("701 full text",long,"I recall a dream: "+long,[],20,1,0),
      ("altered prefix",long,native(long).replace("é","e"),[],20,0,0),
      ("not a JSON string",42,"I recall a dream: 42",[],20,1,0),
      ("empty", "","I recall a dream: ",[],20,1,0),
      ("protected cue",long,native(long),["protected"],20,0,0),
      ("expiry boundary",long,native(long),[],44,0,0),
      ("one tick before expiry",long,native(long),[],43,0,1),
      ("cue lineage mismatch",long,native(long),[],20,0,0),
    ]
    rows=[]
    for label,report,line,tags,tick,b,a in cases:
        options={"cue_ids":("cue","different")} if label=="cue lineage mismatch" else {}
        lhs,rhs=(fixture(report,line,tags,tick,q,**options) for q in (old,new))
        for got,expected in ((lhs,b),(rhs,a)):
            assert math.isclose(got,(.1*(1-(tick-20)/24)) if expected else 0),(label,got,expected)
        rows.append(dict(case=label,baseline_bonus=lhs,patched_bonus=rhs))
    print(json.dumps(dict(sqlite=sqlite3.sqlite_version,checks=len(rows),results=rows),indent=2))

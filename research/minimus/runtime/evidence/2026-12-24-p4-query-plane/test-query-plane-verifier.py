import copy,json,subprocess,sys,tempfile
from pathlib import Path
data=[json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines()]
verifier=Path(__file__).with_name("verify-query-plane.py")
def reject(label,rows):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"bad.jsonl";p.write_text("\n".join(map(json.dumps,rows)))
        r=subprocess.run([sys.executable,str(verifier),str(p)],capture_output=True)
        assert r.returncode!=0,label
    print("PASS:",label)
reject("missing arm",data[:-1])
reject("duplicate arm",data[:-1]+[data[0]])
edit=copy.deepcopy(data);edit[0]["query"]+=" forged";reject("unmatched source prefix",edit)
edit=copy.deepcopy(data);edit[0]["terms"].append("forged");reject("forged query term",edit)
edit=copy.deepcopy(data);edit[0]["pool"][0]["rank"]=99;reject("missing rank",edit)

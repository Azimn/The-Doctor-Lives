"""04A. Run from repository root with the pinned Small Tower directory."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path.cwd()
runtime = root / "research/minimus/runtime"
sys.path[:0] = [str(root), str(runtime)]
from doctor_lives.small_tower import verify_source, PIN
from test_tower_regulation import oracle

# Only the test host varies needs. Pass the narrative and offer keys alone.
fixture = """
const {externalIdentity,readCanon}=require('./src/history');
const port=require('./src/doctor_world_port');
const identity=externalIdentity('identity.json');
const canon=readCanon('canon/Pretorius_v12_450_Events_Complete.jsonl');
const result=[];
for(const location of ['bedchamber','kitchen']){
  for(const hunger of [39,40,69,70])for(const energy of [29,30,59,60]){
    const s=require('./src/world').initialState(identity,canon);
    s.location=location;
    Object.assign(s.needs,{hunger,energy});
    port.enroll(s,'corpus04a');
    for(const hidden of [false,true]){
      if(hidden)s.perception=s.perception.filter(p=>!['bed','stores','stove'].includes(p.id));
      const o=port.observe(s);
      result.push([location,hunger,energy,hidden,o.narrative,o.offers.map(x=>x.key)]);
    }
  }
}
console.log(JSON.stringify(result));
"""
tower = verify_source(sys.argv[1])
cases = json.loads(subprocess.check_output(["node","-e",fixture], cwd=tower))
ref = oracle(root)["appraisal"]
cc = os.environ.get("CC","gcc")
with tempfile.TemporaryDirectory() as tmp:
    lib = Path(tmp)/"reg.so"
    subprocess.run([cc,"-std=c99","-pedantic-errors","-Wall","-Wextra","-Werror",
                    "-O2","-shared","-fPIC",runtime/"tower_regulation.c","-o",lib],check=True)
    score = C.CDLL(str(lib)).minimus_tower_regulation
    P = C.POINTER(C.c_char_p)
    score.argtypes = [C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(C.c_double)]
    values = {}
    by_need = {}
    hidden_cases = 0
    for room,hunger,energy,hidden,lines,keys in cases:
        text = " ".join(lines)
        arr = (C.c_char_p*len(keys))(*(k.encode() for k in keys))
        out = (C.c_double*len(keys))()
        expected = ref([text],[{"key":k} for k in keys],[])
        if score(text.encode(),arr,len(keys),None,0,out) or list(out)!=[expected.get(k,0.) for k in keys]:
            raise ValueError((lines,keys,list(out),expected))
        for key in ("eat","cook","rest","sleep"):
            if key in keys:
                if hidden:
                    raise ValueError("unseen target offered")
                values.setdefault(key,set()).add(out[keys.index(key)])
                level = hunger if key in ("eat","cook") else energy
                value = out[keys.index(key)]
                if by_need.setdefault((key,level),value) != value:
                    raise ValueError("unrelated need changed score")
        hidden_cases += int(hidden)
    if len(by_need)!=16 or len(cases)!=64 or len(values)!=4 or any(len(v)!=3 for v in values.values()):
        raise ValueError(values)
    print(json.dumps(dict(tower=PIN,compiler=subprocess.check_output([cc,"--version"],text=True).splitlines()[0],
        matched=len(cases),withheld=hidden_cases,scores={k:sorted(v) for k,v in values.items()}),indent=2))

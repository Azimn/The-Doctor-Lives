"""Compare exact native lexical gate and experimental typed social anchor."""
import json
from pathlib import Path
from subprocess import run
import sys
root = Path(__file__).resolve().parent
exe = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/"build/test-inherited-actor-anchor"
source = root/"evidence/2026-12-18-inherited-actor-anchor/source-provider-cues.json"
rosa, carrier = "Rosa Brandl", "Mr. McFeely"
note = "Rosa Brandl praised my garden notes."
letter = "Mr. McFeely discussed my letters."
meet, post = "I could speak with Rosa Brandl.", "I could speak with Mr. McFeely."
scene, seen = "I am in my garden path.", "I see Rosa Brandl here with me."
rows = []
for row in json.loads(source.read_text()):
    for action, offer, typed in (("converse", meet, 1), ("walk", "I could walk in my garden.", 0)):
        rows.append((f"archived_{row['tick']}_{action}", "archived_provider_scene",
                     rosa, note, row["observation"], action, offer, 1, typed))
rows.extend((name, "synthetic", actor, mem, obs, key, offer, lexical, typed)
            for name, actor, mem, obs, key, offer, lexical, typed in [
   ("negated",rosa,note,scene+" I cannot see Rosa Brandl here with me.","converse",meet,1,0),
   ("quoted",rosa,note,scene+" I recalled “not a sighting. "+seen+" I was mistaken.”","converse",meet,1,0),
   ("wrong_person",rosa,note,scene+" I see Edith Brandl here with me.","converse",meet,1,0),
   ("wrong_offer",rosa,note,scene+" "+seen,"converse","I could speak with Edgar Brandl.",1,0),
   ("carrier",carrier,letter,scene+" I see Mr. McFeely at the garden path.","meet_carrier",post,1,1),
   ("carrier_wrong_offer",carrier,letter,scene+" I see Mr. McFeely at the garden path.","converse",meet,1,0),
   ("unrelated",carrier,letter,"I am in my library.","study","I could study specimens.",0,0),
   ("unbound","",note,scene+" "+seen,"converse",meet,1,0),
])
for label, src, actor, mem, obs, key, offer, lexical, typed in rows:
    got=json.loads(run([exe,actor,mem,obs,key,offer],capture_output=True,text=True,check=True).stdout)
    assert got=={"lexical":lexical,"typed_actor_anchor":typed}, (label,got)
    print(json.dumps(dict(case=label,evidence=src,actor=actor,observation=obs,offer_fixture=offer,
                          action=key,history_fixture=mem,**got)))
print(json.dumps(dict(passed=len(rows),unique_archived_scene_texts=len(set(r[4] for r in rows if r[1]=="archived_provider_scene")))))

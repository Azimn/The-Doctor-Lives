import json,sys
data=json.load(open(sys.argv[1]))
assert data["prior_choices"]==["sleep","move_library"]
a=data["arms"]
assert len(a)==6 and len({x["observation_hash"] for x in a.values()})==1
for first,second in (("off","projection_only"),("intact","attention_only"),("intact","sham"),("intact","restored")):
    assert {k:v for k,v in a[first].items() if k!="arm_flags"} == {k:v for k,v in a[second].items() if k!="arm_flags"}
for arm,expected in (("off","read"),("intact","move_bedchamber")):
    row=a[arm]
    assert row["choice"]==expected==min(row["scores"],key=lambda k:(-row["scores"][k],k))
assert a["off"]["scores"].keys()==a["intact"]["scores"].keys()
print("Matched observation, projection pairs, sham/restoration, offer set and top-ranked action verified")

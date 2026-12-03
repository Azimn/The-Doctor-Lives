"""Source-signed situated decision on the actual certified learned cartridge."""
import contextlib, hashlib, hmac, json, shutil, sqlite3
import numpy as np

def exercise(a, native, refdir, event, percept, call, check, sha, original_rows, table):
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.tower_ipseity import TowerIpseity, verify_subject_history
    from doctor_lives import cognition as oc
    from unittest.mock import patch
    start=a.out/"situated-source.sqlite3";shutil.copyfile(native,start);before=sha(start)
    offers=[dict(key="research",text="I could examine evidence of the experiment.",tendency="explore",regulatory=0.0),
            dict(key="admire",text="I could admire a painting.",tendency="explore",regulatory=0.0),
            dict(key="rest",text="I could rest for a while.",tendency="avoid",regulatory=.01)]
    def sign(path,label,values,source="ear",kind="auditory",ev=event):
        state=call("certified-quiet-inspect",path);digest=call("certified-fingerprint",path)["state_sha256"]
        payload=json.dumps(values,ensure_ascii=False,separators=(",",":")).encode()
        msg=("\n".join(["MINIMUS:AS004:situated:v1","pretorius",source,kind,ev,str(state["waking_tick"]),str(state["state_revision"]),state["checkpoint_sha256"],digest])+"\n").encode()+payload
        token=hmac.new(bytes.fromhex(("22" if source=="ear" else "11")*32),msg,hashlib.sha256).hexdigest()
        file=a.out/(label+".offers.json");key=a.out/(label+".situated-token");file.write_bytes(payload);key.write_text(token)
        return ("certified-situated",path,source,kind,ev,file,key)
    branch=a.out/"situated.sqlite3";shutil.copyfile(start,branch)
    args=sign(branch,"choice",offers);state=call("certified-quiet-inspect",branch);got=call(*args);post=call("certified-quiet-inspect",branch)
    app=got["appraisal"];direct=app["shared_direct_memory_scores"];rows=app["offer_appraisals"]
    check("situated same shared retrieval for every offer",all(row["state_pressure"]["history_retrieval_ids"]==[mid for mid,_ in direct] for row in rows.values()))
    for key,row in rows.items():
        fam=row["state_pressure"]["families"];t=row["tendency"]
        pressure=max(-.05,min(.05,max(fam["commitments"][t],fam["commitments"]["persist"])+fam["history"][t]+fam["relationships"][t]+fam["concerns"][t]))
        check("situated original composition "+key,np.isclose(row["base"],.20*app["abstract_action_scores"][t],atol=1e-12) and np.isclose(row["specific_pressure"],pressure,atol=1e-12) and np.isclose(got["action_scores"][key],row["base"]+row["regulatory"]+pressure,atol=1e-12))
    check("situated original lexical tie selection",got["selected_action"]==max(sorted(got["action_scores"]),key=got["action_scores"].get))
    # Run the actual reference thought on a disposable copy, then one shared
    # retrieval and the original per-offer state appraisals on those rows.
    oracle_dir=a.out/"situated-reference";shutil.copytree(refdir,oracle_dir);oracle=PretoriusBrain(oracle_dir)
    query=" ".join([percept]+[o["text"] for o in offers])
    abstract=oracle.think("situated-context",decision_text=query)
    check("situated reference abstract prior",all(np.isclose(app["abstract_action_scores"][k],v,atol=2e-6,rtol=2e-5) for k,v in abstract["action_scores"].items()))
    subject=TowerIpseity(oracle);owned={rid:event[1].subject_text for rid,event in subject.owned_events()}
    with subject.cognitive_access(owned):
        d,r=oracle._ranked_memory_sets(48,query=query,audit=False)
        check("situated reference shared direct IDs and scores",[row["id"] for _,row in d]==[mid for mid,_ in direct] and all(np.isclose(s,observed,atol=2e-6,rtol=2e-5) for (s,_),(_,observed) in zip(d,direct)))
        expected={}
        for o in offers:
            _,_,audit=oracle._state_policy_scores(r,decision_text=o["text"],direct_history_ranked=d)
            actual=rows[o["key"]]["state_pressure"];t=o["tendency"];families=audit["families"]
            check("situated reference per-offer families "+o["key"],actual["source_ids"]==audit["source_ids"] and all(np.isclose(actual["families"][f][k],v,atol=2e-6,rtol=2e-5) for f,vector in families.items() for k,v in vector.items()))
            specific=max(-.05,min(.05,max(families["commitments"][t],families["commitments"]["persist"])+families["history"][t]+families["relationships"][t]+families["concerns"][t]))
            expected[o["key"]]=.20*abstract["action_scores"][t]+o["regulatory"]+specific
        check("situated reference concrete choice",got["selected_action"]==max(sorted(expected),key=expected.get) and all(np.isclose(got["action_scores"][k],v,atol=2e-6,rtol=2e-5) for k,v in expected.items()))
    check("situated no invented physical or neural time",post["waking_tick"]==state["waking_tick"] and post["neural_tick"]==state["neural_tick"] and post["checkpoint_sha256"]==state["checkpoint_sha256"] and post["state_revision"]==state["state_revision"]+5 and not got["motor_authority"])
    with contextlib.closing(sqlite3.connect(branch)) as db:
        db.row_factory=sqlite3.Row;history=verify_subject_history(db)
        item=history[-1];o=next(o for o in offers if o["key"]==got["selected_action"])
        check("situated canonical owned decision",item["phase"]=="decision" and item["content"]==[dict(attribution="self_observed",external=False,mode="intention",organ="Noesis",source_refs=[got["policy_id"],got["thought_id"]],text="I intend to "+o["text"][8:])])
    check("situated inspect exact committed receipt",call("certified-situated-inspect",branch,"ear","auditory",event)==got)
    old=sha(branch);call(*args,code=2);call(*sign(branch,"duplicate-resigned",offers),code=2);check("situated stale and newly signed duplicate blocked",sha(branch)==old)
    for label,values in [("duplicate",offers+[offers[0]]),("unknown",[dict(offers[0],tendency="fabricated")]),("bad-pressure",[dict(offers[0],regulatory=.21)]),("hidden-choice",[dict(offers[0],selected=True)])]:
        p=a.out/("situated-invalid-"+label+".sqlite3");shutil.copyfile(start,p);old=sha(p);call(*sign(p,label,values),code=2);check("situated invalid packet "+label,sha(p)==old)
    p=a.out/"situated-tamper.sqlite3";shutil.copyfile(start,p);old=sha(p);bad=sign(p,"tamper",offers);bad[-2].write_bytes(json.dumps(list(reversed(offers))).encode());call(*bad,code=2);check("situated signed bytes tamper refused",sha(p)==old)
    p=a.out/"situated-stale.sqlite3";shutil.copyfile(start,p);old=sha(p);call(*sign(p,"stale",offers,source="eye",kind="visual",ev="experience-6"),code=2);check("situated old observation refused",sha(p)==old)
    for fault in ("situated-abstract","situated-decision","situated-before-commit","situated-after-commit"):
        p=a.out/("fault-"+fault+".sqlite3");shutil.copyfile(start,p);old=original_rows(p);args=sign(p,fault,offers)
        call(*args,exe=a.fault,code=91,fault=fault);committed=fault=="situated-after-commit"
        call("certified-quiet-inspect",p)
        if not committed:
            check("situated rollback "+fault,original_rows(p)==old);call(*args)
        else:
            call(*args,code=2)
        check("situated exactly one choice "+fault,len(table(p,"SELECT id FROM policy_decisions WHERE trigger='native_situated_source_choice'"))==1 and call("certified-situated-inspect",p,"ear","auditory",event)["selected_action"]==got["selected_action"])
    check("situated original frozen copy unchanged",sha(start)==before)

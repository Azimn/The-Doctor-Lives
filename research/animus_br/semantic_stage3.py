"""Freeze source-aware retrieval and event-role comparisons before execution.

The old cases are retrospective controls. New cases are authored developer
fixtures, not independent human validation. No thresholds are tuned here.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from doctor_lives.cognition import PretoriusBrain
from doctor_lives.models import Experience
from doctor_lives.semantic_grounding import interpret, compare, embedding_relevance
from doctor_lives.semantic_intentions import LocalOllamaEmbeddings
from doctor_lives.semantic_retrieval import RetrievalEmbeddings
from .returning_visitor import config,snapshot
from .grounded_retrieval import CASES,DISTRACTORS

NEW=(
 ("delivery","I received the parcel from Henry.","The package arrived.","I sent the parcel to Henry."),
 ("delay","I deferred the examination.","I put off the inspection.","I completed the examination."),
 ("fatigue","I was weary after the long walk.","I felt exhausted.","I enjoyed the long walk."),
 ("breakage","I noticed the vial had shattered.","The small bottle broke.","I noticed the vial was intact."),
 ("silence","I heard no reply from the visitor.","The guest remained silent.","I heard the visitor speaking."),
 ("fire","I smelled smoke near the stove.","Something was burning in the kitchen.","I cleaned the stove."),
)
EVENTS=(
 ("Henry repaired the handle.","The handle was fixed by Henry.","agreement"),
 ("Elizabeth delivered the parcel.","The parcel was delivered by Elizabeth.","agreement"),
 ("Henry inspected the gauge.","Henry did not inspect the gauge.","conflict"),
 ("I signed your letter.","You signed my letter.","different"),
 ("Henry repairs the handle.","Henry might repair the handle.","uncertain"),
 ("Henry repaired the handle.","Elizabeth repaired the handle.","different"),
 ("Henry recalled the name.","Henry did not recall the name.","conflict"),
 ("Henry repaired it.","Henry repaired the handle.","unresolved"),
 ("Henry repaired the handle after dinner.","Henry repaired the handle.","unresolved"),
 ("The handle was repaired by someone.","Henry repaired the handle.","unresolved"),
)

def result(root,backend):
    arms={"raw":backend,"normalized":RetrievalEmbeddings(backend,prefixed=False),
          "task_prefixed":RetrievalEmbeddings(backend,prefixed=True)}
    rows=[]
    for index,(name,target,question,near) in enumerate((*CASES,*NEW)):
        brain=PretoriusBrain(Path(root)/name,neural_config=config())
        for k,text in enumerate((target,near,*DISTRACTORS)):
            brain.ingest(Experience(text=text,source=f"semantic-stage3:{name}:{k}",kind="observation"))
        brain.save()
        del brain
        brain=PretoriusBrain(Path(root)/name)
        before=snapshot(brain)
        query=brain._project_render_user_input(question).experience.text
        view=brain.cognitive_view(query=query,audit=False,decision_actor="User",conversational=True)
        baseline=brain.render_request(question,behavioral_realism=True).first_person_context
        row={"case":name,"cohort":"original" if index<len(CASES) else "new_authored",
             "query":question,"target":target,"near":near,
             "baseline":list(baseline),"arms":{}}
        for label,encoder in arms.items():
            scores=embedding_relevance(query,view.experiences,encoder)
            frame=brain.render_request(question,behavioral_realism=True,semantic_embeddings=encoder).first_person_context
            target_scores=[scores[i.record_id] for i in view.experiences if target in i.first_person and i.record_id in scores]
            near_scores=[scores[i.record_id] for i in view.experiences if near in i.first_person and i.record_id in scores]
            row["arms"][label]={"target":any(target in line for line in frame),
                "near":any(near in line for line in frame),
                "target_scores":target_scores,"near_scores":near_scores,"frame":list(frame),
                "candidate_scores":[{"text":i.first_person,"score":scores[i.record_id]} for i in view.experiences if i.record_id in scores]}
        assert brain.render_request(question,behavioral_realism=True).first_person_context==baseline
        assert snapshot(brain)==before
        rows.append(row)
    event_rows=[{"left":a,"right":b,"expected":e,"actual":compare(
        interpret(a,speaker="User",source_id="a"),interpret(b,speaker="User",source_id="b"))}
        for a,b,e in EVENTS]
    summary={cohort:{label:{"targets":sum(r["arms"][label]["target"] for r in rows if r["cohort"]==cohort),
                            "near_distractors":sum(r["arms"][label]["near"] for r in rows if r["cohort"]==cohort)}
                     for label in arms} for cohort in ("original","new_authored")}
    return {"schema":"animus-semantic-stage3-v1","cases":rows,"summary":summary,
            "event_cases":event_rows,"event_correct":sum(r["actual"]==r["expected"] for r in event_rows),
            "event_total":len(event_rows),"human_qualification":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    with TemporaryDirectory() as root:
        report=result(root,LocalOllamaEmbeddings(a.model))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("cases","event_cases")}))
if __name__=="__main__":
    main()

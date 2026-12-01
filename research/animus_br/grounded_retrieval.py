"""Actual cold-reopened brain semantic attention experiment.

The encoder is an optional read-only provider. This tests the live frame
selection path, not neural decision changes or independent human realism.
All cases are authored fixture experiences, not verified Tower events.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from doctor_lives.cognition import PretoriusBrain
from doctor_lives.models import Experience
from doctor_lives.semantic_intentions import LocalOllamaEmbeddings
from .returning_visitor import config, snapshot

CASES=(
 ("hunger","I was famished when I woke.","I need something to eat.","I was exhausted when I woke."),
 ("appointment","I postponed the appointment.","I put off our meeting.","I arranged an appointment."),
 ("argument","I heard a furious argument.","Voices were raised in anger.","I heard music in the corridor."),
 ("recall","I could not recall his name.","His name escaped me.","I could recall his name."),
 ("weather","I watched the downpour from the window.","The rain was pouring.","I watched a bird from the window."),
 ("repair","I repaired the fractured handle.","The broken grip was mended.","I inspected the fractured handle."),
)
DISTRACTORS=("I polished the brass telescope.","I folded a clean cloth.",
             "I saw the candle flicker.","I sorted the blank papers.")


def run(root, embeddings):
    rows=[]
    for name,target,question,distractor in CASES:
        brain=PretoriusBrain(Path(root)/name,neural_config=config())
        brain.ingest(Experience(text=target,source="semantic-fixture:target:"+name,kind="observation"))
        brain.ingest(Experience(text=distractor,source="semantic-fixture:near:"+name,kind="observation"))
        for i,text in enumerate(DISTRACTORS):
            brain.ingest(Experience(text=text,source=f"semantic-fixture:distractor:{i}",kind="observation"))
        brain.save()
        del brain
        brain=PretoriusBrain(Path(root)/name)
        before=snapshot(brain)
        projected=brain._project_render_user_input(question)
        view=brain.cognitive_view(query=projected.experience.text,audit=False,
                                  decision_actor="User",conversational=True)
        available=any(target in i.first_person for i in view.experiences)
        baseline=brain.render_request(question,behavioral_realism=True).first_person_context
        learned=brain.render_request(question,behavioral_realism=True,
                                      semantic_embeddings=embeddings).first_person_context
        restored=brain.render_request(question,behavioral_realism=True).first_person_context
        assert snapshot(brain)==before
        assert baseline==restored
        rows.append({"case":name,"query":question,"target":target,"distractor":distractor,
                     "target_in_working_set":available,
                     "baseline_target":any(target in line for line in baseline),
                     "learned_target":any(target in line for line in learned),
                     "baseline_distractor":any(distractor in line for line in baseline),
                     "learned_distractor":any(distractor in line for line in learned),
                     "baseline_frame":baseline,"learned_frame":learned,
                     "restored_equal":baseline==restored,"state_unchanged":True})
    return {"schema":"animus-grounded-retrieval-v1","cases":rows,"case_count":len(rows),
            "working_set_target":sum(r["target_in_working_set"] for r in rows),
            "baseline_target":sum(r["baseline_target"] for r in rows),
            "learned_target":sum(r["learned_target"] for r in rows),
            "baseline_distractor":sum(r["baseline_distractor"] for r in rows),
            "learned_distractor":sum(r["learned_distractor"] for r in rows),
            "scope":"real brain frame retrieval only; authored in-sample fixture cases"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    with TemporaryDirectory() as root:
        result=run(root,LocalOllamaEmbeddings(a.model))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"}))

if __name__=="__main__":
    main()

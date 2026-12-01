"""Authored diagnostic; distinguish semantic relevance from entailment."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from doctor_lives.semantic_grounding import interpret, compare, cosine
from doctor_lives.conversation_attention import terms
from doctor_lives.semantic_intentions import LocalOllamaEmbeddings

CASES=(
 ("The measurement is accurate.","The measurement is correct.","The equipment is accurate.","The garden is wet.","agreement"),
 ("The result is wrong.","The result is erroneous.","The instrument is wrong.","The soup is cold.","agreement"),
 ("My conclusion is incorrect.","My conclusion is correct.","My notebook is correct.","The road is clear.","conflict"),
 ("The flask is safe.","The flask is hazardous.","The cupboard is safe.","The piano is old.","conflict"),
 ("The work is finished.","The work is uncompleted.","The meal is finished.","The candle is bright.","conflict"),
 ("The sample was cold.","The sample is cold.","The room was cold.","The clock is broken.","different"),
 ("The balance is accurate.","The balance might be accurate.","The thermometer is accurate.","The sky is dark.","uncertain"),
 ("I believe the sample is unsafe.","I think the sample is dangerous.","I believe the room is unsafe.","The window is open.","agreement"),
 ("Your conclusion is mistaken.","Your conclusion is not wrong.","Your coat is wrong.","The tea is ready.","conflict"),
 ("The visitor is not safe.","The visitor is dangerous.","The corridor is safe.","The cup is empty.","uncertain"),
 ("The experiment will be finished.","The experiment is finished.","The book will be finished.","The wall is white.","different"),
 ("The test is incorrect.","The test is not correct.","The answer is incorrect.","The floor is wet.","uncertain"),
 ("I was famished.","I needed something to eat.","I was exhausted.","I polished the telescope.","unresolved"),
 ("I postponed the appointment.","I put off our meeting.","I arranged an appointment.","I boiled water.","unresolved"),
 ("I heard a furious argument.","Voices were raised in anger.","I heard the music.","I cut the paper.","unresolved"),
 ("I could not recall his name.","His name escaped me.","I could recall his name.","I fed the cat.","unresolved"),
)

def report(embeddings=None):
    results=[]
    for query,positive,near,remote,expected in CASES:
        options=[positive,near,remote]
        q=interpret(query,speaker="User",source_id="query")
        p=interpret(positive,speaker="User",source_id="candidate")
        relation=compare(q,p)
        lex=[len(terms(query)&terms(c))/max(1,len(terms(query)|terms(c))) for c in options]
        learned=None
        if embeddings is not None:
            v=embeddings.embed_many([query,*options])
            learned=[cosine(v[0],x) for x in v[1:]]
        results.append({"query":query,"candidates":options,"expected_relation":expected,
                        "actual_relation":relation,"query_structure":asdict(q),
                        "candidate_structure":asdict(p),"lexical_scores":lex,
                        "embedding_scores":learned,"lexical_unique_top":lex[0]>max(lex[1:]),
                        "embedding_unique_top":None if learned is None else learned[0]>max(learned[1:])})
    return {"schema":"animus-semantic-pilot-v1","case_count":len(results),
            "structured_relation_correct":sum(r["actual_relation"]==r["expected_relation"] for r in results),
            "structured_abstentions":sum(r["actual_relation"]=="unresolved" for r in results),
            "lexical_unique_top":sum(r["lexical_unique_top"] for r in results),
            "embedding_unique_top":None if embeddings is None else sum(r["embedding_unique_top"] for r in results),
            "scope":"authored in-sample contrast pilot; not independent qualification","cases":results}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model")
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=report(LocalOllamaEmbeddings(a.model) if a.model else None)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"}))

if __name__=="__main__":
    main()

"""Read actual move spans from two compiled MINIMUS lifecycle commands."""
import ast, json, pathlib, subprocess, sys, tempfile

suite=pathlib.Path(__file__).resolve().parents[2]/"test_dialogue_moves.py"
cases=next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(suite.read_text()))
           if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
           and n.targets[0].id=="cases")

with tempfile.TemporaryDirectory() as tmp:
    p=pathlib.Path(tmp)/"utterance.txt"
    results=[]
    for line,expected in cases:
        p.write_text(line,encoding="utf-8")
        observed=[]
        for exe in sys.argv[1:3]:
            r=json.loads(subprocess.check_output([exe,"dialogue-moves",str(p)],text=True))
            assert not r["admission_authority"] and not r["response_generated"]
            raw=line.encode()
            assert b"".join(raw[m["offset"]:m["offset"]+m["length"]] for m in r["moves"])==raw
            observed.append([m["flags"] for m in r["moves"]])
        results.append(dict(text=line,expected=expected,baseline=observed[0],candidate=observed[1]))
    assert all(r["candidate"]==r["expected"] for r in results)
    print(json.dumps(dict(baseline=sum(r["baseline"]==r["expected"] for r in results),
                          candidate=len(results),results=results),indent=2,ensure_ascii=False))

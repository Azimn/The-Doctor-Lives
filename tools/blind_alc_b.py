"""Create unlabelled reviewer material from public exports. Keep the key outside the reviewer packet."""
import argparse
import json
import random
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("directory",type=Path)
parser.add_argument("key",type=Path)
args=parser.parse_args()
grouped={}
for file in sorted((args.directory/"results.json", args.directory/"budget"/"results.json")):
    for row in json.loads(file.read_text(encoding="utf-8")):
        if "turn" in row:
            grouped.setdefault(row["arm"],[]).append(row)
names=sorted(grouped)
random.SystemRandom().shuffle(names)
key={}
parts=["# Return visit", "Read each encounter before scoring naturalness, relevance, continuity and repair, initiative, and character fidelity on the ALC-001 five-point scales. Cite the words behind each score."]
for i,name in enumerate(names):
    label=f"Encounter {i+1}"
    key[label]=name
    parts.append("## "+label)
    for row in sorted(grouped[name],key=lambda r:r["turn"]):
        parts.extend(["**Visitor** "+row["visitor"],"**Reply** "+(row["delivered"] or "[No speech delivered]")])
args.key.write_text(json.dumps(key,indent=2))
(args.directory/"blind-encounters.md").write_text("\n\n".join(parts)+"\n",encoding="utf-8")

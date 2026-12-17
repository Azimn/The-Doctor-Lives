"""Verbatim control on exactly the held-out source spans, without a model or sink."""
import json
import sys
from pathlib import Path
from doctor_lives.first_person_governance import admissible_output

root = Path(sys.argv[1])
for path in sorted(root.glob("heldout-*-smollm2.json")):
    source = json.loads(path.read_text())["request"]["prompt"]
    with (root/path.name.replace("smollm2","verbatim")).open("x") as output:
        json.dump(dict(request=dict(prompt=source),response=dict(response=source),
                       form_accepted=admissible_output(source)),output)

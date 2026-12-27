"""Exercise certified compact fingerprints through the exact common executable."""
import argparse
import hashlib
import json
import math
import pathlib
import random
import sqlite3
import subprocess
import sys

def main():
    p = argparse.ArgumentParser()
    for x in ("exe", "root", "out"):
        p.add_argument("--"+x, required=True, type=pathlib.Path)
    a = p.parse_args()
    sys.path.insert(0, str(a.root))
    from doctor_lives.store import SCHEMA
    from doctor_lives.tower_ipseity import TowerIpseity
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / "fingerprint.sqlite3"
    rng = random.Random(77013)
    values = [0., 1., .1, .7, 1e-4, 1e-5, 1e15, 1e16, 5e-324, 2.2250738585072014e-308,
              math.nextafter(1., 0.), math.nextafter(1., 2.), -0., -1e-12, 1.2345678901234567]
    values += [rng.random() for _ in range(65)]
    texts = ["I remember café.", "I heard 雪 😀.", 'I wrote "tea".', "I remember \x00 \x7f \u2028 \u2029.",
             "I heard \\ \n \r \t \b \f.", "I remember ı İ ſ K.", "I recall e\u0301."]
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
        db.execute("PRAGMA journal_mode=DELETE")
        db.row_factory = sqlite3.Row
        for i, v in enumerate(values):
            mid = f"test-{i}"
            db.execute("""INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,
                           external,confidence,authored,base_salience,tags_json,source_event_id)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (mid, 1, 2, "episodic", texts[i%len(texts)], "source-é", "lived_runtime_memory",
                        i%2, v, (i+1)%2, values[-i-1], json.dumps(["café", "雪"], ensure_ascii=False),
                        None if i%2 else "event-test"))
            if i%3==0:
                db.execute("""INSERT INTO memory_classifications(memory_id,autobiographical_class,event_subtype,
                              canon_rank,continuity,material_category,wording,classification_reasoning_json,
                              classifier,classified_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                           (mid, "lived_runtime_memory", "test", 2, "test", "test", "quoted",
                            '{"why":"雪"}', "test", "2026-12-02"))
            if i%3!=1:
                db.execute("INSERT INTO memory_provenance VALUES(?,?,?)", (mid, "history:"+mid, '{"source":"é"}'))
        db.commit()

        def expected(mid):
            row = db.execute("SELECT * FROM memories WHERE id=?", (mid,)).fetchone()
            return dict(scope="certified_memory_fingerprints_only",
                        memory_sha256=TowerIpseity._memory_fingerprint(row),
                        metadata_sha256=TowerIpseity._canonical_metadata_digest(db, mid),
                        ownership_validated=False)

        def check(mid):
            ref = expected(mid)
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            result = subprocess.run([str(a.exe.resolve()), "certified-memory-fingerprint",
                                     str(path.resolve()), mid], capture_output=True, text=True)
            assert result.returncode == 0, (mid, result.stderr)
            assert json.loads(result.stdout) == ref, (mid, result.stdout, ref)
            assert hashlib.sha256(path.read_bytes()).hexdigest() == before
            return ref

        for i in range(len(values)):
            check(f"test-{i}")
        prior = check("test-0")
        db.execute("UPDATE memories SET rehearsal_count=9,updated_tick=400,active=0 WHERE id='test-0'")
        db.commit()
        assert check("test-0") == prior, "mutable lifecycle fields must not change immutable binding"
        db.execute("UPDATE memories SET text='I recall a different event.' WHERE id='test-0'")
        db.commit()
        changed = check("test-0")
        assert changed["memory_sha256"] != prior["memory_sha256"]
        assert changed["metadata_sha256"] == prior["metadata_sha256"]
        db.execute("UPDATE memory_provenance SET provenance_json='{}' WHERE memory_id='test-0'")
        db.commit()
        last = check("test-0")
        assert last["metadata_sha256"] != changed["metadata_sha256"]
        assert last["memory_sha256"] == changed["memory_sha256"]
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        missing = subprocess.run([str(a.exe.resolve()), "certified-memory-fingerprint",
                                  str(path.resolve()), "missing"], capture_output=True)
        assert missing.returncode == 2 and not missing.stdout
        assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    print(json.dumps({"memory_pairs": len(values), "mutation_controls": 3, "missing_refused": True,
                      "scope": "actual certified compact hashes, no ownership authorization"}))

if __name__ == "__main__":
    main()

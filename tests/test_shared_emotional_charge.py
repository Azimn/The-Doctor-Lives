"""Shared EC-R01/R02: event charge and concern resonance, not behavioral qualification."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "research/minimus/runtime/emotional_charge.h"
PYTHON = ROOT / "doctor_lives/emotional_charge.py"

SCHEMA = """
CREATE TABLE memories(id TEXT PRIMARY KEY,created_tick INTEGER,active INTEGER,
 authored INTEGER,evidence_class TEXT,external INTEGER,source TEXT,kind TEXT,
 text TEXT,tags_json TEXT,source_event_id TEXT);
CREATE TABLE events(id TEXT PRIMARY KEY,tick INTEGER,evidence_class TEXT,
 external INTEGER,source TEXT,kind TEXT,payload_json TEXT);
"""
DRIVER = r"""
#include <stdio.h>
#include "emotional_charge.h"
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;int rc;
 if(argc!=2||sqlite3_open(argv[1],&db)!=SQLITE_OK)return 1;
 if(sqlite3_exec(db,
 "CREATE TEMP TABLE rt10_direct(id TEXT,score REAL,access REAL,query_hits INTEGER,concern_hit INTEGER);"
 "INSERT INTO rt10_direct SELECT id,1.0,1.0,CASE WHEN id='unrelated' THEN 0 ELSE 1 END,CASE WHEN id IN ('charged','unrelated','neutral','unowned') THEN 1 ELSE 0 END FROM memories;"
 "CREATE TEMP TABLE rt10_query(word TEXT);INSERT INTO rt10_query VALUES('folio');"
 "CREATE TEMP TABLE rt10_scope(required INTEGER);INSERT INTO rt10_scope VALUES(1);"
 "CREATE TEMP TABLE rt10_memory_owned(id TEXT);INSERT INTO rt10_memory_owned SELECT id FROM memories WHERE id<>'unowned';",
 NULL,NULL,NULL)!=SQLITE_OK||!ec_apply(db,130))return 2;
 if(sqlite3_prepare_v2(db,"SELECT id,score FROM rt10_direct ORDER BY id",-1,&q,NULL)!=SQLITE_OK)return 3;
 while((rc=sqlite3_step(q))==SQLITE_ROW)
  printf("%s %.12f\n",sqlite3_column_text(q,0),sqlite3_column_double(q,1));
 sqlite3_finalize(q);sqlite3_close(db);return rc==SQLITE_DONE?0:4;
}
"""


def add(db, key, scalars, *, tick=10, evidence="lived_runtime_memory",
        tags=(), authored=0, external=0, mismatched=False, active=1):
    text = "I recall the folio."
    source = "fixture:" + key
    db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?)",
               (key, tick, evidence, external, source, "observation",
                json.dumps({"text": text if not mismatched else "Different text",
                            "scalars": scalars})))
    db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?,?,?)",
               (key, tick, active, authored, evidence, external, source,
                "observation", text, json.dumps(tags), key))


def populate(db):
    db.executescript(SCHEMA)
    high = {"valence": -1, "arousal": 1, "achievement": -1}
    for key in ("charged", "unrelated", "unowned"):
        add(db, key, high)
    add(db, "neutral", {})
    add(db, "weak", {"valence": -.2})
    add(db, "dream", high, evidence="dreamed_not_lived")
    add(db, "authored", high, authored=1)
    add(db, "private", high, tags=("protected",))
    add(db, "mismatch", high, mismatched=True)
    add(db, "inactive", high, active=0)
    add(db, "future", high, tick=131)
    add(db, "testimony", high, evidence="external_statement", external=1)
    add(db, "invalid", {"valence": "1", "arousal": 100, "threat": True})
    db.commit()


class SharedChargeTests(unittest.TestCase):
    @unittest.skipUnless(PYTHON.exists(), "ANIMUS-specific implementation")
    def test_python_event_bound_decay_and_context(self):
        from doctor_lives.emotional_charge import charge_by_memory, contextual_bonus
        with sqlite3.connect(":memory:") as db:
            populate(db)
            before = db.total_changes
            charges = charge_by_memory(db, 130)
            self.assertAlmostEqual(charges["charged"], .15)
            self.assertAlmostEqual(charges["testimony"], .15)
            self.assertAlmostEqual(charges["weak"], .015)
            self.assertEqual(charges["neutral"], 0)
            self.assertEqual(charges["invalid"], 0)
            for excluded in ("dream", "authored", "private", "mismatch", "inactive", "future"):
                self.assertNotIn(excluded, charges)
            self.assertAlmostEqual(charge_by_memory(db, 10)["charged"], .30)
            self.assertLess(charge_by_memory(db, 250)["charged"], charges["charged"])
            self.assertEqual(contextual_bonus(.15, query_present=True, related=False), 0)
            self.assertEqual(contextual_bonus(.15, query_present=True, related=True), .15)
            self.assertAlmostEqual(contextual_bonus(.15, query_present=False, related=False), .06)
            self.assertAlmostEqual(contextual_bonus(.15, query_present=True,
                                    related=True, concern_related=True), .225)
            self.assertEqual(contextual_bonus(.15, query_present=True,
                             related=False, concern_related=True), 0)
            self.assertEqual(contextual_bonus(0, query_present=True,
                             related=True, concern_related=True), 0)
            self.assertAlmostEqual(contextual_bonus(.3, query_present=True,
                                    related=True, concern_related=True), .45)
            self.assertEqual(db.total_changes, before)

    @unittest.skipUnless(NATIVE.exists() and shutil.which("cc"), "MINIMUS C99 compiler required")
    def test_native_scope_and_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "fixture.db"
            with sqlite3.connect(db_path) as db:
                populate(db)
            src, exe = root / "probe.c", root / "probe"
            src.write_text(DRIVER, encoding="utf-8")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(NATIVE.parent), str(src),
                            "-lsqlite3", "-o", str(exe)], check=True, capture_output=True)
            def run(mode, significance="0"):
                env = dict(os.environ, PRETORIUS_EXPERIMENTAL_CHARGE=mode,
                           PRETORIUS_EXPERIMENTAL_SIGNIFICANCE=significance)
                result = subprocess.check_output([str(exe), str(db_path)], env=env, text=True)
                return {k: float(v) for k, v in (line.split() for line in result.splitlines())}
            off, on = run("0"), run("1")
            self.assertTrue(all(v == 1 for v in off.values()))
            self.assertAlmostEqual(on["charged"], 1.15)
            self.assertAlmostEqual(on["testimony"], 1.15)
            self.assertAlmostEqual(on["weak"], 1.015)
            for unchanged in ("unowned", "unrelated", "neutral", "invalid", "dream",
                              "authored", "private", "mismatch", "inactive", "future"):
                self.assertEqual(on[unchanged], 1.0)
            resonant = run("1", "1")
            self.assertAlmostEqual(resonant["charged"], 1.225)
            for key in on:
                if key != "charged":
                    self.assertEqual(resonant[key], on[key])
            self.assertEqual(run("0", "1"), off)
            self.assertEqual(run("1", "0"), on)
            self.assertEqual(run("1", "1"), resonant)
            self.assertEqual(run("1"), on)
            self.assertEqual(run("0"), off)
            with sqlite3.connect(db_path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM memories").fetchone()[0], len(off))
                self.assertEqual(db.execute("SELECT count(*) FROM sqlite_master WHERE name LIKE 'rt10_%'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()

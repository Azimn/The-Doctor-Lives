"""Explain the source query as written, using a disposable benchmark database."""
import argparse
import json
from pathlib import Path
import re
import sqlite3


def fragment(source, start, stop):
    section = source.split(start, 1)[1].split(stop, 1)[0]
    return "".join(json.loads(lit) for lit in re.findall(r'"(?:\\.|[^"\\])*"', section))


def inspect(database, header, wake, omit_one=False):
    source = header.read_text().split("static int co_tx_query(", 1)[1]
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as con:
        con.executescript("CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);"
                          "INSERT INTO rt10_memory_owned SELECT id FROM memories WHERE active=1;")
        if omit_one:
            con.execute("DELETE FROM rt10_memory_owned WHERE id IN "
                        "(SELECT id FROM memories WHERE source LIKE '%:action:%' "
                        "ORDER BY created_tick DESC LIMIT 1)")
        if "const char *load=" in source:
            con.executescript(fragment(source, 'if(!EXEC(', '))return 0;'))
            con.execute(fragment(source, "const char *load=", "const char *sql="), (wake,))
        sql = fragment(source, "const char *sql=", 'sqlite3_stmt *projection'
                       if "const char *load=" in source else "return sqlite3_prepare_v2")
        bindings = ("virtual-world:small-tower:epoch:", wake)
        plan = [r[-1] for r in con.execute("EXPLAIN QUERY PLAN " + sql, bindings)]
        return plan, con.execute(sql, bindings).fetchall()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database", type=Path)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--wake", type=int, required=True)
    a = p.parse_args()
    evidence = []
    for wake, omitted in ((a.wake, False), (a.wake, True), (a.wake // 2, False), (0, False)):
        left_plan, left = inspect(a.database, a.baseline, wake, omitted)
        right_plan, right = inspect(a.database, a.candidate, wake, omitted)
        assert left == right, (wake, omitted, "Receipt projection differs")
        evidence.append(dict(wake=wake, latest_owner_excluded=omitted, identical_rows=len(right),
                             owned_rows=sum(row[7] == 1 for row in right),
                             candidate_plan=right_plan, baseline_plan=left_plan))
    print(json.dumps(dict(sqlite_version=sqlite3.sqlite_version, exact_ordered_stream=True,
                          cases=evidence), indent=2))

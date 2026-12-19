#!/usr/bin/env python3
"""Read-only P4 eligibility diagnosis. Never substitutes for the native acceptance gate."""
import argparse
import json
import sqlite3
from pathlib import Path

SQL = """
WITH base AS (
 SELECT p.id, p.tick, 'selected' AS stage, p.selected_record_ids_json AS ids
 FROM policy_decisions p WHERE p.trigger='situated-context'
 UNION ALL
 SELECT p.id, p.tick, 'ranked', p.candidate_record_ids_json
 FROM policy_decisions p WHERE p.trigger='situated-context'
)
SELECT p.id, p.tick, p.stage, CAST(j.key AS INTEGER) AS slot, m.id AS memory_id,
 CASE WHEN j.key IS NULL THEN 'empty'
      WHEN j.type <> 'text' OR m.id IS NULL THEN 'unknown_record'
      WHEN p.stage='selected' AND j.key NOT IN (0,1,2,3) THEN 'beyond_selected_limit'
      WHEN NOT (m.created_tick < p.tick) OR m.created_tick IS NULL THEN 'not_earlier'
      WHEN m.active IS NOT 1 OR m.external IS NOT 0
        OR m.evidence_class IS NOT 'lived_runtime_memory' THEN 'not_active_internal_lived'
      WHEN (c.autobiographical_class IS NOT NULL AND
            c.autobiographical_class <> 'lived_runtime_memory')
        OR c.material_category IN ('design_material','reference_only') THEN 'classification_excluded'
      WHEN NOT coalesce(e.external=0 AND e.evidence_class=m.evidence_class
         AND e.source=m.source AND e.kind=m.kind AND json_extract(e.payload_json,'$.text')=m.text,0)
        THEN 'event_binding_failed'
      ELSE 'structurally_eligible' END AS reason,
 EXISTS(SELECT 1 FROM meta h WHERE h.key='ipseity:tower-history:acquisition:'||m.id)
   AS acquisition_marker_present
 FROM base p LEFT JOIN json_each(p.ids) j ON 1=1
 LEFT JOIN memories m ON j.type='text' AND m.id=j.value
 LEFT JOIN memory_classifications c ON c.memory_id=m.id
 LEFT JOIN events e ON e.id=m.source_event_id
 ORDER BY p.tick,p.id,p.stage,slot
"""

def audit(db):
    names = ('policy','tick','stage','slot','memory_id','reason','acquisition_marker_present')
    return [dict(zip(names,row)) for row in db.execute(SQL)]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('database', type=Path)
    args=p.parse_args()
    with sqlite3.connect(args.database.resolve().as_uri()+'?mode=ro',uri=True) as db:
        for row in audit(db):
            print(json.dumps(row, sort_keys=True))

if __name__=='__main__':
    main()

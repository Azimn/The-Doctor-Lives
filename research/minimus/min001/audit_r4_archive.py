"""Read-only audit of the original R4 qualification artifact, not neural migration."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib, json, sqlite3, tempfile, zipfile
from pathlib import Path
from test_tower_substitution import verify_kit
from doctor_lives.tower_ipseity import verify_subject_history

EXPECTED='ed596acc9fa1599a3bad7e0d80e8571eafbc62b4d54e34007debb4011c608ebb'


def sha(data):return hashlib.sha256(data).hexdigest()


def run(path):
    verify_kit();raw=path.read_bytes();assert sha(raw)==EXPECTED
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(prefix='minimus-r4-audit-') as tmp:
        assert z.testzip() is None
        manifest=json.loads(z.read('manifest.json'))
        assert manifest['schema']=='pretorius.r4.original-source-evidence.v1'
        for n,f in manifest['files'].items():
            data=z.read(n);assert len(data)==f['bytes'] and sha(data)==f['sha256']
        names=z.namelist();report={'archive_sha256':EXPECTED,'entries':names,'manifest':manifest,'neural_checkpoint_present':any(n.lower().endswith('.npz') for n in names)}
        for name in ('canonical-brain.sqlite3','original-laboratory.sqlite3'):
            p=Path(tmp)/name;p.write_bytes(z.read(name))
            with closing(sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
                db.row_factory=sqlite3.Row;assert [tuple(r) for r in db.execute('PRAGMA integrity_check')]==[('ok',)]
                tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                entry={'integrity':'ok','tables':{t:db.execute('SELECT COUNT(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables}}
                if name.startswith('canonical'):
                    history=verify_subject_history(db)
                    entry.update(history_entries=len(history),history_phases=dict(Counter(x['phase'] for x in history)),history_organ_items=dict(Counter(y['organ'] for x in history for y in x['content'])),meta=dict(db.execute("SELECT key,value FROM meta WHERE key IN ('tick','state_version','schema_version')")),policy_checkpoint_summary=dict(db.execute('SELECT COUNT(*) total,COUNT(DISTINCT neural_checkpoint_sha256) distinct_sha,MIN(neural_tick) min_tick,MAX(neural_tick) max_tick FROM policy_decisions').fetchone()),memory_classes=dict(db.execute('SELECT evidence_class,COUNT(*) FROM memories GROUP BY evidence_class')),commitment_statuses=dict(db.execute('SELECT status,COUNT(*) FROM commitments GROUP BY status')),policy_trigger_families=dict(db.execute("SELECT CASE WHEN trigger LIKE 'nc_feedback_%' THEN 'nc_feedback_*' WHEN trigger LIKE 'conclave_reading_%' THEN 'conclave_reading_*' ELSE trigger END AS family,COUNT(*) FROM policy_decisions GROUP BY family")))
                report[name]=entry
            assert sha(p.read_bytes())==manifest['files'][name]['sha256']
    assert sha(path.read_bytes())==EXPECTED;verify_kit();report['source_unchanged']=True
    return report


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);a=p.parse_args();print(json.dumps(run(a.archive),indent=2,sort_keys=True))

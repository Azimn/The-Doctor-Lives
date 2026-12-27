"""Read-only recovery of original sleep request and independent seed controls."""
import argparse, base64, hashlib, json, sqlite3, tempfile
from pathlib import Path
from contextlib import closing
from doctor_lives.lab_phantasmagorium import _run, _digest, _snapshot, _nonfactual, STATE
from doctor_lives.phantasmagorium_bridge import verify_archive, DONOR_SHA256
from phantasmagorium import Phantasmagorium


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def run(state,world,archive,report_path):
    archive=verify_archive(archive); before=(sha(state),sha(world),sha(archive))
    with closing(sqlite3.connect(state.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        db.row_factory=sqlite3.Row
        reports={a['source_operation']:a for a in (json.loads(x[0]) for x in db.execute("SELECT value FROM meta WHERE key LIKE 'phantasmagorium:tower-event:%'"))}
        assert set(reports)=={'read','rest','sleep'}
        files={};epoch='minimus-nightmare-boundary'
        for op in ('read','rest','sleep'):
            r=reports[op];m=db.execute('SELECT * FROM memories WHERE id=?',(r['source_memory_id'],)).fetchone()
            assert m['source_event_id']==r['source_event_id'] and not m['external'] and m['evidence_class']=='lived_runtime_memory'
            assert hashlib.sha256(m['source'].encode()).hexdigest()==r['source_sha256']
            q={'pin':DONOR_SHA256,'files':files,'day':1,'seed':int(r['source_sha256'][:15],16),'cues':[m['text']],'op':'night' if op=='sleep' else 'fancy'}
            if op=='read':q['scene']={'initial_scene':{'entities':[{'id':'folio','kind':'book','properties':{'form':'historical folio'}},{'id':'page','kind':'page','properties':{'context':m['text']}}],'relations':[]},'max_fragments':4}
            elif op=='rest':
                prev=db.execute("SELECT text FROM memories WHERE active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND source LIKE ? AND created_tick<? ORDER BY created_tick DESC,id DESC LIMIT 1",('virtual-world:small-tower:'+epoch+':observation:%',m['created_tick'])).fetchone()
                impression=prev['text'][:160] if prev else m['text'][:160];q['cues'].insert(0,impression)
                q['scene']={'initial_scene':{'entities':[{'id':'rest','kind':'activity','properties':{'context':m['text'][:160]}},{'id':'impression','kind':'memory','properties':{'context':impression}}],'relations':[]},'max_fragments':4}
            else:
                cues=db.execute("SELECT text FROM memories WHERE active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND source LIKE ? AND created_tick<? ORDER BY created_tick DESC LIMIT 5",('virtual-world:small-tower:'+epoch+':%',m['created_tick'])).fetchall()
                q['cues']=[x['text'][:1000] for x in reversed(cues)]+q['cues']
            out=_run(archive,q);assert _digest(out['result'])==r['fictional_result_sha256'],op;files=out['files']
        raw=db.execute('SELECT value FROM meta WHERE key=?',(STATE,)).fetchone()[0]
        assert _snapshot(raw,epoch)['files']==files
    report={'status':'reconstructed_sleep_verified','source_hashes':list(before),'actual_seed':q['seed'],'actual_nightmare':out['result']['nightmare'],'reconstructed_result_digests':3,'continuity_files_exact':len(files),'cases':[]}
    def save():report_path.write_text(json.dumps(report,indent=2)+'\n')
    save()
    for seed in range(32):
        output=_run(archive,dict(q,seed=seed));r=output['result'];recall=output['recall'];echo=output['echo']
        assert _nonfactual(r,'dreamed_not_lived') and _nonfactual(recall,'dreamed_not_lived')
        with tempfile.TemporaryDirectory(prefix='minimus-echo-') as temp:
            root=Path(temp)
            for name,value in output['files'].items():
                dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(base64.b64decode(value,validate=True))
            organ=Phantasmagorium(root,character_id='pretorius')
            same=organ.morning_echo(day=q['day']);following=organ.morning_echo(day=q['day']+1)
            assert same==echo and following['nightmare']==r['nightmare']
            for e in (same,following):assert _nonfactual(e,'dreamed_not_lived') and e['requests_action'] is False
        report['cases'].append({'seed':seed,'nightmare':r['nightmare'],'recollection':recall['has_recollection'],'same_day_echo':same['nightmare'],'following_day_echo':following['nightmare']});save()
    assert (sha(state),sha(world),sha(archive))==before
    report.update(status='recovery_controls_pass',source_unchanged=True,native_integration_exercised=False);save()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--world',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();run(a.state.resolve(),a.world.resolve(),a.archive.resolve(),a.report.resolve())

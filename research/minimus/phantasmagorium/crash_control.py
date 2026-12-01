"""Abrupt exit after snapshot writes but before canonical SQLite commit."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from ph_scratch import ScratchStore
from bench_scratch import logical
from phantasmagorium import OrganStore

class CrashStore(ScratchStore):
    def _persist_delta(self, con, captured):
        super()._persist_delta(con,captured)
        os._exit(91)

if len(sys.argv)>1:
    CrashStore(sys.argv[1], character_id='pretorius_review').apply('tick',request_id='crash',quiet=True,steps=3)
    raise AssertionError('injection did not run')
with tempfile.TemporaryDirectory() as td:
    root=Path(td);state=root/'state';scratch=root/'scratch';scratch.mkdir()
    a=OrganStore(state,character_id='pretorius_review')
    a.apply('tick',request_id='before',quiet=True,steps=1);before=logical(a)
    p=subprocess.run([sys.executable,__file__,str(state)],env=dict(os.environ,TMPDIR=str(scratch)),timeout=20)
    assert p.returncode==91
    with ScratchStore(state,character_id='pretorius_review') as b:
        assert logical(b)==before
        assert b.verify()['sqlite']=='ok'
        result=b.apply('tick',request_id='crash',quiet=True,steps=3)
        assert result['ticks']==4
        assert b.apply('tick',request_id='crash',quiet=True,steps=3)==result
    print(json.dumps(dict(exit=p.returncode,old_state_unchanged=True,cold_integrity=True,retry_once=True,orphan_scratch_count=len(list(scratch.iterdir())))))

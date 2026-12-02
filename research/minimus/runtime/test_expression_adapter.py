"""EX-N05 matched original journal vs native bridge, including cold reopen.
Requires the exact reviewer speech_emission.py on PYTHONPATH; no brain fixture.
"""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

from expression_adapter import bind, journal_installed
from self_hearing_adapter import blob, span, bind as bind_hearing

CASES = {'ascii': 'I recall the book.', 'unicode': 'I remember café, 骨 and 🧪.',
         'nul': 'a\0b', 'long': '🧪'*4000, 'bad': 'I shall consider it.',
         'lost': 'I shall consider it.', 'wrong_key': 'I shall consider it.'}
OK = {'ascii','unicode','nul','long'}

def worker(a):
    from doctor_lives import speech_emission as sp
    assert blob(Path(sp.__file__)) == '5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2'
    counts = dict(inspect=0, prepare=0, sink=0, ack=0, replay=0)
    calls = 0
    key = 'clé\0'+a.case if a.case == 'nul' else a.case
    text = CASES[a.case]
    stamp = SimpleNamespace(utc_iso='utc', bmt_date='bmt', beat='beat')
    def sink(words, received_key):
        nonlocal calls
        assert not a.resume and received_key == key and words == text
        calls += 1
        with (a.work/'sink').open('ab') as f:
            f.write(words.encode());f.flush();os.fsync(f.fileno())
        if a.case == 'lost': raise OSError('lost ACK')
        return sp.SpeechSinkAck('wrong' if a.case == 'wrong_key' else key,
                               'récepteur 🧪', '0'*64 if a.case == 'bad' else sp.digest(words))
    context = journal_installed(sp,bind(a.lib),counts) if a.arm == 'native' else contextlib.nullcontext()
    with patch.object(sp,'engineer_time',lambda:stamp), context, sp.SpeechEmissionJournal(a.work) as j:
        if not a.resume:
            assert j.prepare(key,text,before_tick=7,before_neural_tick=11)==text
            assert j.prepare(key,text,before_tick=70,before_neural_tick=110)==text
            try: j.prepare(key,'changed',before_tick=7,before_neural_tick=11)
            except sp.SpeechEmissionUncertain: pass
            else: raise AssertionError('conflict accepted')
            assert j.prepared_text(key)==text
        try:
            receipt=j.emit_once(key,sink)
            assert a.case in OK
            outcome='ack'
            data=vars(receipt)
            assert receipt.before_tick==7 and receipt.before_neural_tick==11 and receipt.text==text
            assert j.prepared_text(key)==text
        except (sp.SpeechEmissionUncertain,OSError) as e:
            assert a.case not in OK
            outcome=type(e).__name__;data=None
            try: j.prepared_text(key)
            except sp.SpeechEmissionUncertain: pass
            else: raise AssertionError('uncertain prepared text exposed')
        row=j._row(key)
    assert calls == int(not a.resume)
    assert (a.work/'sink').read_bytes()==text.encode()
    with sqlite3.connect(a.work/'speech_emission.sqlite3') as db:
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        rows=db.execute('SELECT * FROM emissions').fetchall();assert len(rows)==1
    if a.arm=='native':
        check=bind_hearing(a.lib)
        args=(os.fsencode(a.work/'speech_emission.sqlite3'),span('local-emission:'+key),span('confirmed_written_utterance'),span('I see my words appear in the conversation: “'+text+'”'))
        assert (check(*args,0,7,11)==1)==(a.case in OK)
        assert check(*args,0,8,11)!=1
        assert counts['sink']==calls and counts['ack']==int(a.case in OK and not a.resume) and counts['replay']==int(a.case in OK and a.resume)
    return dict(outcome=outcome,receipt=data,row=row,rows=rows,calls=calls,counts=counts)

def run(a):
    a.out.mkdir()
    reports=[]
    for case in CASES:
        for arm in ('reference','native'):
            (a.out/case/arm).mkdir(parents=True)
        for resume in (False,True):
            pair={}
            for arm in ('reference','native'):
                cmd=[sys.executable,str(Path(__file__).resolve()),'--lib',str(a.lib),'--arm',arm,'--case',case,'--work',str(a.out/case/arm)]
                if resume: cmd+=['--resume']
                result=subprocess.run(cmd,capture_output=True,text=True,check=True)
                pair[arm]=json.loads(result.stdout)
            assert {k:v for k,v in pair['reference'].items() if k!='counts'}=={k:v for k,v in pair['native'].items() if k!='counts'}, (case,resume,pair)
            reports.append(dict(case=case,resume=resume,**pair))
    (a.out/'report.json').write_text(json.dumps(reports,ensure_ascii=True,indent=2)+'\n')
    print(f'{len(reports)} matched pairs; {2*len(reports)} cold workers')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser();p.add_argument('--lib',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--arm',choices=('reference','native'));p.add_argument('--case',choices=CASES);p.add_argument('--work',type=Path);p.add_argument('--resume',action='store_true');a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,Path):setattr(a,k,v.resolve())
    if a.arm: print(json.dumps(worker(a),ensure_ascii=True))
    else: run(a)

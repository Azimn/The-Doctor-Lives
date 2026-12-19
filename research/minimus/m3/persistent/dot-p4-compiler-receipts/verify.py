#!/usr/bin/env python3
"""Validate a matched six-job Tower evidence set, without emitting thought text."""
import argparse
import json
from pathlib import Path
import re

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def record(log, key):
    rows=[]
    for line in log.splitlines():
        m=re.match(r'^\S+ (\{.*\})\s*$',line)
        if m:
            try:
                r=json.loads(m[1])
            except ValueError:
                continue
            if key in r:
                rows.append(r)
    require(len(rows)==1, f'{key}: expected one receipt, got {len(rows)}')
    return rows[0]

def verify(sha, p4, prospective, acquisition):
    for log in (p4, prospective, acquisition):
        require(any(line.endswith('Z '+sha) for line in log.splitlines()),'checkout SHA missing')
    p=record(p4,'native_p4_thoughts')
    a=record(p4,'autonomous_completed_activities')
    l=record(prospective,'linked_failure_policy')
    d=record(prospective,'full_deferral_resumption_qualified')
    g=record(acquisition,'authentic_tower_acquisitions')
    require(0<p['distinct_protected_sources']<=p['native_p4_thoughts']<=a['verified_terminal_outcomes'],'P4/source count mismatch')
    require(p['full_organ_qualified'] is False and a['initial_fatigue_fixture'] is False and
            a['no_conversational_prompt'] is True and a['hypothetical_events']==0,'not the natural bounded P4 run')
    require(l['full_failed_goal_recovery_qualified'] is True and
            set(l['failed_goals']) & set(l['retried_failed_goals']) & set(l['completed_failed_goals']),'linked failure did not close')
    require(d['full_deferral_resumption_qualified'] is True and d['resumed_after_deferral']>0,'deferral did not resume')
    require(g['authentic_tower_acquisitions']>0 and g['motor_authority'] is False,'acquisition scope mismatch')
    return dict(p4=p['native_p4_thoughts'],sources=p['distinct_protected_sources'],
                terminal=a['verified_terminal_outcomes'],acquisition=g['authentic_tower_acquisitions'],
                recovered_failed_goal_count=len(set(l['failed_goals']) & set(l['retried_failed_goals']) & set(l['completed_failed_goals'])),
                resumed_after_deferral=d['resumed_after_deferral'],choices=a['choices'])

def matched(sha, six):
    gcc=verify(sha,*six[:3])
    clang=verify(sha,*six[3:])
    require(gcc==clang,'GCC and Clang differ on discrete evidence')
    return gcc

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('sha')
    p.add_argument('logs',type=Path,nargs=6,metavar='LOG',help='GCC then Clang, each in P4/prospective/acquisition order')
    a=p.parse_args()
    print(json.dumps(matched(a.sha,[x.read_text() for x in a.logs]),sort_keys=True))

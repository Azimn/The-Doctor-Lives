"""MIN-001: same original scoring statements, substitute native neural scores only."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import textwrap

from replay import ROOT, HERE, ACTIONS, ATOL, RTOL, PretoriusRecurrentSubstrate, advance, reader, source_check
from durable import import_npz, unpack
from migration import digest
from test_event_replay import fixture, stream

FAMILIES = ('needs', 'relationships', 'commitments', 'history', 'concerns')
LOCAL = ('commitments', 'history', 'relationships', 'concerns')
EXTERNAL = ('regulatory', 'outcome', 'goal', 'procedure')
OFFERS = dict(a_explore='explore', b_explore='explore', c_persist='persist',
              d_persist='persist', e_avoid='avoid', f_avoid='avoid')
CHECKS = ((680, '3d9bb57d'), (658, '6d44a458'), (50, 'f45d02f2'), (20, 'ee726330'))
BLOBS = {'cognition.py': '5d905717a71ec3b403461e8ed667f7b05301e772',
         'noesis_situated_choice.py': 'cca88920ef90f0b3e609f5a674cfc5b36899bd0d'}


def fnv(raw):
    h = 2166136261
    for x in raw:
        h = ((h ^ x) * 16777619) & 0xffffffff
    return f'{h:08x}'


def extract():
    sources = {}
    for name, sha in BLOBS.items():
        raw = (ROOT/'doctor_lives'/name).read_bytes().replace(b'\r\n', b'\n')
        assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest() == sha
        sources[name] = raw.decode('utf-8')
    cog, sel = sources.values()
    i = cog.index('    def _state_policy_scores(')
    j = sel.index('def select_world_affordance(')
    return (cog[cog.index('        for family in families.values():', i):cog.index('        audit = {', i)],
            sel[sel.index('        commitment = max(families["commitments"][tendency]', j):sel.index('        local[key] = {', j)],
            sel[sel.index('    selected = max(sorted(scores), key=scores.get)', j):].split('\n')[0],
            re.search(r'^NEURAL_WEIGHT = .*$', sel, re.M)[0])


def oracle(excerpts):
    if excerpts:
        parts = tuple((HERE/f'situated-{n}-excerpt.txt').read_bytes().decode('ascii') for n in ('abstract','offer','tie','weight'))
        parts = (*parts[:2], parts[2].removesuffix('\n'), parts[3].removesuffix('\n'))
    else:
        parts = extract()
    for p, (n, h) in zip(parts, CHECKS):
        raw = p.encode('ascii'); assert len(raw) == n and fnv(raw) == h
    a, b, tie, weight = parts
    # Execute original arithmetic, not a newly implemented policy. Only the
    # wrapper provides already-resolved synthetic pressures, not source facts.
    ns = {'ACTIONS': ACTIONS}
    exec(weight, ns)
    exec('def abstract(base, families, family_cap, total_cap):\n' + textwrap.indent(textwrap.dedent(a), '    ') + '    return adjusted\n', ns)
    exec('def offer(abstract, key, tendency, families, base, scores, prospective, regulatory_pressure, outcome_scores, procedure_scores):\n' + textwrap.indent(textwrap.dedent(b), '    ') + '    return specific\n', ns)
    exec('def select(scores):\n' + tie + '\n    return selected\n', ns)
    return ns


def zeros():
    return {f: dict.fromkeys(ACTIONS, 0.) for f in FAMILIES}


def scenarios():
    yield 'baseline', None, None, None
    for f in FAMILIES:
        yield 'abstract_'+f, f, None, None
    for f in LOCAL:
        yield 'local_'+f, None, f, None
    for f in EXTERNAL:
        yield 'external_'+f, None, None, f
    yield 'clip_floor', 'all', 'all', None
    yield 'single_offer', None, None, None


def evaluate(ns, probs, scenario):
    name, abstract_family, local_family, external = scenario
    families = zeros()
    if abstract_family:
        for f in FAMILIES if abstract_family == 'all' else (abstract_family,):
            value = .2 if abstract_family == 'all' else .05
            families[f]['persist'] = value; families[f]['explore'] = -value
    adjusted = ns['abstract'](probs, families, .05, .12)
    offers = {'a_explore':'explore'} if name == 'single_offer' else OFFERS
    pressure = {f:dict.fromkeys(offers, 0.) for f in EXTERNAL}
    if external: pressure[external]['f_avoid'] = .18
    base, scores, specific = {}, {}, {}
    for key in sorted(offers):
        local = zeros()
        if key == 'd_persist' and local_family:
            for f in LOCAL if local_family == 'all' else (local_family,):
                local[f]['persist'] = .05
        specific[key] = ns['offer']({'action_scores': adjusted}, key, offers[key], local, base, scores,
            {'scores':pressure['goal']}, pressure['regulatory'], pressure['outcome'], pressure['procedure'])
    return adjusted, scores, ns['select'](scores), specific


def run(work, excerpts):
    source_check(); ns = oracle(excerpts)
    exe = work/'event_replay'
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror',str(HERE/'event_replay.c'),str(HERE/'encoder.c'),'-lm','-o',str(exe)],check=True)
    net = PretoriusRecurrentSubstrate()
    for i in range(96): advance(net,i)
    source = work/'original.npz'; net.save(source); original_hash = digest(source.read_bytes())
    initial = work/'initial.minp'; import_npz(source,initial); before = digest(initial.read_bytes())
    ops = list(fixture()); operation_path = work/'ops'; operation_path.write_bytes(stream(ops,net.encoder.scalar_keys))
    final, trace = work/'final.minp', work/'trace.bin'
    subprocess.run([str(exe),str(initial),str(operation_path),str(final),str(trace)],check=True)
    size = trace.stat().st_size // len(ops); assert size*len(ops) == trace.stat().st_size
    cases = list(scenarios()); assert len(cases) == 16
    counts = {s[0]:{'frames':0,'changed_concrete_vs_baseline':0,'changed_abstract_vs_baseline':0} for s in cases}
    maxima = {}; max_abstract = max_offer = 0.; n_abstract = n_offer = exact_ties = 0
    divergences = []; min_margin = None; floor_count = 0; clipping_count = 0
    def compare(x, y, what, frame, name):
        assert x.keys() == y.keys()
        err = max(abs(x[k]-y[k]) for k in x)
        for k in x:
            if abs(x[k]-y[k]) > ATOL+RTOL*abs(x[k]): divergences.append([frame,name,what,k,x[k],y[k]])
        return err
    with trace.open('rb') as fp, trace.open('rb') as raw:
        check_frame = reader(fp,maxima)
        for j,(code,args) in enumerate(ops):
            if code == 1:
                text,scalars,reward,learn,confidence,action = args
                net.step(text,scalars,reward=reward,learn=learn,confidence=confidence)
            elif code == 2:
                action,strength = args; net.capture_outcome(strength); net.reinforce_action(ACTIONS[action],strength)
            check_frame(net,j,str(code)); frame = raw.read(size)
            ref = net.action_scores(); native = dict(zip(ACTIONS,struct.unpack('<10d',frame[-80:])))
            baseline = evaluate(ns,ref,cases[0]); baseline_abstract = max(baseline[0],key=baseline[0].get)
            for scenario in cases:
                name = scenario[0]; ar,sr,kr,pr = evaluate(ns,ref,scenario); ac,sc,kc,pc = evaluate(ns,native,scenario)
                max_abstract = max(max_abstract,compare(ar,ac,'abstract',j,name)); n_abstract += len(ar)
                max_offer = max(max_offer,compare(sr,sc,'offer',j,name)); n_offer += len(sr)
                abstract_winner = max(ar,key=ar.get)
                if abstract_winner != max(ac,key=ac.get) or kr != kc: divergences.append([j,name,'choice',abstract_winner,max(ac,key=ac.get),kr,kc])
                best = max(sr.values()); ties = sorted(k for k,v in sr.items() if v == best)
                assert kr == ties[0]
                exact_ties += len(ties)>1
                lower = [best-v for v in sr.values() if v<best]
                if lower: min_margin = min(min(lower),min_margin) if min_margin is not None else min(lower)
                entry=counts[name]; entry['frames']+=1; entry['changed_concrete_vs_baseline']+=kr!=baseline[2]; entry['changed_abstract_vs_baseline']+=abstract_winner!=baseline_abstract
                if name.startswith('external_'): assert kr == kc == 'f_avoid'
                if name=='clip_floor':
                    floor_count += ref['explore']-.12<=1e-9
                    assert pr['d_persist']==pc['d_persist']==.05; clipping_count += 1
        assert not fp.read(1) and not raw.read(1)
    assert sum(counts['local_'+f]['changed_concrete_vs_baseline'] for f in LOCAL)>0
    assert digest(source.read_bytes())==original_hash and digest(initial.read_bytes())==before
    assert unpack(initial.read_bytes())[0]==unpack(final.read_bytes())[0]
    report={'status':'composition_component_pass' if not divergences else 'divergence', 'oracle':'connector_excerpt' if excerpts else 'full_blob_verified_extraction','frames':len(ops),'contexts_per_frame':len(cases),'paired_contexts':len(ops)*len(cases),'abstract_scores_compared':n_abstract,'offer_scores_compared':n_offer,'max_abstract_abs':max_abstract,'max_offer_abs':max_offer,'max_neural_abs':maxima,'exact_tied_winners':exact_ties,'min_positive_gap_to_lower_offer':min_margin,'floor_frames':floor_count,'local_clipping_frames':clipping_count,'divergences':divergences,'contexts':counts,'initial_unchanged':True,'final_sha256':digest(final.read_bytes())}
    print(json.dumps(report,indent=2)); assert not divergences


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--connector-excerpts',action='store_true');args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='minimus-situated-') as temp:run(Path(temp),args.connector_excerpts)

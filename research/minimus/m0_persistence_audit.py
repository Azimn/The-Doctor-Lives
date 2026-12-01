"""Conservative source inventory; no runtime writes or claim of SQL authorization."""
import argparse, ast, collections, hashlib, json, re, sqlite3
from pathlib import Path


TABLE_OWNER = {
    'meta':'shared canonical core (key-level ownership required)', 'events':'Synthetic Ipseity / source admission',
    'memories':'Mnemosyne / Synthetic Ipseity admission', 'memory_timecodes':'host audit / Mnemosyne',
    'relationships':'Affectus / Mnemosyne', 'relationship_events':'Affectus / Mnemosyne',
    'concerns':'Affectus / Telos', 'concern_events':'Affectus / Telos', 'commitments':'Telos',
    'self_model':'Synthetic Ipseity / Mnemosyne', 'thoughts':'Noesis / Synthetic Ipseity',
    'policy_decisions':'Noesis', 'associations':'Mnemosyne', 'needs':'Corpus / Affectus',
    'action_values':'Noesis', 'sleep_fragments':'Mnemosyne / Noesis', 'archive':'Mnemosyne',
    'memory_provenance':'Mnemosyne / Synthetic Ipseity', 'memory_classifications':'Mnemosyne / Synthetic Ipseity',
    'canon_authority':'source authority / Mnemosyne', 'synthesis_admissions':'Mnemosyne / Synthetic Ipseity',
    'conflict_resolutions':'Mnemosyne / source authority', 'source_custody':'source authority',
    'withheld_claims':'source authority / Mnemosyne', 'reference_material':'Mnemosyne',
    'retrieval_audits':'Mnemosyne / host audit', 'history_nodes':'Mnemosyne', 'history_edges':'Mnemosyne',
    'host_task_reservations':'host operations', 'operator_conversation_turns':'Expression / host operations',
    'open_proposals':'Telos / Noesis (proposal only)', 'open_wishes':'Telos (proposal only)',
    'open_prompt_evidence':'host audit / Telos', 'turns':'host turn journal', 'lock_seed':'host mutex',
    'emissions':'Expression delivery journal', 'leases':'host background authority', 'wakes':'host background journal',
    'practiced_actions':'host practice sidecar', 'activity_plans':'host activity sidecar',
    'operator_affordances':'external operator world', 'operator_events':'external operator world',
    'doctor_action_intents':'host motor recovery journal', 'doctor_aborted_action_ids':'host motor recovery tombstones',
}
for t in ('meta','readings','support','conflicts','transitions'):
    TABLE_OWNER['conclave_'+t]='Conclave'


def static_prefix(node):
    if isinstance(node,ast.Constant) and isinstance(node.value,str):return node.value,True
    if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):
        a,exact=static_prefix(node.left);b,exact_b=static_prefix(node.right)
        return (a+b,exact_b) if exact else (a,False)
    if isinstance(node,ast.JoinedStr):
        text=''
        for v in node.values:
            if not isinstance(v,ast.Constant):return text,False
            text+=v.value
        return text,True
    return '',False


def statements(text):
    # SQLite complete_statement handles semicolons inside quoted strings.
    buf=''
    for ch in text:
        buf+=ch
        if ch==';' and sqlite3.complete_statement(buf):
            yield buf;buf=''
    if buf.strip():yield buf


def classify(sql):
    s=re.sub(r'(?m)^\s*--[^\n]*','',sql).strip()
    if not s:return 'empty',None
    m=re.match(r'(INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|UPDATE(?:\s+OR\s+\w+)?|DELETE\s+FROM|CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?|ALTER\s+TABLE|DROP\s+TABLE(?:\s+IF\s+EXISTS)?)\s+["`\[]?([A-Za-z_]\w*)',s,re.I)
    if m:return ('schema' if m[1].upper().split()[0] in ('CREATE','ALTER','DROP') else 'row_mutation'),m[2].lower()
    if re.match(r'(SELECT|EXPLAIN)\b',s,re.I):return 'read',None
    if re.match(r'PRAGMA\b',s,re.I):return 'pragma_review',None
    if re.match(r'(BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE)\b',s,re.I):return 'transaction',None
    if re.match(r'(CREATE|DROP)\s+(?:UNIQUE\s+)?INDEX\b',s,re.I):return 'schema_index',None
    return 'unresolved',None


def run(root,prior):
    known={(r['module'],r['line']):r for r in prior['functions']};seen=set();sql_sites=[];meta_sites=[];schema_tables=set()
    for p in sorted((root/'doctor_lives').rglob('*.py')):
        mod=p.relative_to(root).as_posix();tree=ast.parse(p.read_text());constants={}
        for n in ast.walk(tree):
            if isinstance(n,ast.Assign) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str):
                for t in n.targets:
                    if isinstance(t,ast.Name):constants.setdefault(t.id,[]).append(n.value.value)
        class Visit(ast.NodeVisitor):
            def __init__(self):self.scope=[]
            def visit_FunctionDef(self,n):
                assert (mod,n.lineno) in known,(mod,n.lineno);seen.add((mod,n.lineno));self.scope.append(n.lineno);self.generic_visit(n);self.scope.pop()
            visit_AsyncFunctionDef=visit_FunctionDef
            def visit_Call(self,n):
                attr=n.func.attr if isinstance(n.func,ast.Attribute) else ''
                if attr in ('execute','executemany','executescript','set_meta'):
                    owner=known[(mod,self.scope[-1])] if self.scope else None
                    row=dict(module=mod,line=n.lineno,function=owner['name'] if owner else '<module>',observed_function=bool(owner and owner['observed_phases']),receiver=ast.unparse(n.func),argument=ast.unparse(n.args[0]) if n.args else None)
                    a=n.args[0] if n.args else None;text,exact=static_prefix(a)
                    if attr=='set_meta':
                        row.update(key_prefix=text or None,key_exact=exact);meta_sites.append(row)
                    else:
                        # Exact named schema constants and two inspected split-schema loops.
                        name=a.id if isinstance(a,ast.Name) else ''
                        lookup=('_SCHEMA' if name=='statement' and mod in ('doctor_lives/conclave.py','doctor_lives/local_turn_journal.py') else name)
                        if lookup in ('SCHEMA','_SCHEMA') and len(constants.get(lookup,[]))==1:text=constants[lookup][0];exact=True
                        # The two store query builders append only WHERE/ORDER BY clauses.
                        if mod=='doctor_lives/store.py' and name=='sql' and owner and owner['name'] in ('BrainStore.memories_with_classification','BrainStore.memories'):
                            text='SELECT';exact=False
                        # This is a motor API named execute, not a SQL call.
                        if mod=='doctor_lives/open_intentions.py' and ast.unparse(n.func)=='work.execute':parts=[('non_sql_motor',None)]
                        else:parts=[classify(s) for s in statements(text)] if text else [('unresolved',None)]
                        row.update(sql_prefix=text or None,exact=exact,statements=[dict(kind=k,table=t,proposed_owner=TABLE_OWNER.get(t)) for k,t in parts]);sql_sites.append(row)
                        schema_tables.update(t for k,t in parts if k=='schema' and t)
                self.generic_visit(n)
        Visit().visit(tree)
    assert seen==set(known),(len(seen),len(known))
    kinds=collections.Counter(x['kind'] for r in sql_sites for x in r['statements'])
    writers=collections.defaultdict(list)
    for r in sql_sites:
        for x in r['statements']:
            if x['kind']=='row_mutation':writers[x['table']].append(dict(module=r['module'],line=r['line'],function=r['function'],observed_function=r['observed_function']))
    return dict(status='source_persistence_inventory_partial',function_definitions=len(seen),sql_named_calls=len(sql_sites),meta_calls=len(meta_sites),statement_kinds=dict(kinds),schema_tables=sorted(schema_tables),row_mutation_tables=sorted(writers),table_writers={t:dict(proposed_owner=TABLE_OWNER.get(t),sites=v) for t,v in sorted(writers.items())},unresolved_sql=[r for r in sql_sites if any(x['kind']=='unresolved' for x in r['statements'])],sql_sites=sql_sites,meta_sites=meta_sites)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    prior=json.loads(a.prior.read_text());report=run(a.root,prior);report['prior_sha256']=hashlib.sha256(a.prior.read_bytes()).hexdigest();a.report.write_text(json.dumps(report,indent=2)+'\n')

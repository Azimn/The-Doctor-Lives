'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const {TowerReadProvider,source}=require('./tower_read_provider');
const root=process.env.MINIMUS_TOWER_ROOT;
if(!root)throw Error('MINIMUS_TOWER_ROOT required');
function original(world,request){
 const r=spawnSync(process.execPath,[path.join(root,'src/doctor_world_cli.js'),world],{cwd:root,input:JSON.stringify(request),encoding:'utf8',maxBuffer:16_000_000,timeout:60000});
 assert.equal(r.status,0,r.stderr);return JSON.parse(r.stdout);
}
test('real pinned provider: observations, feasible offers, changes, event verification and refusal',()=>{
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'minimus-tower-'));
 try{
  const world=path.join(tmp,'world.json'),epoch='minimus-read-test';
  assert.throws(()=>new TowerReadProvider(root,world,epoch));
  original(world,{op:'init',epoch});
  const p=new TowerReadProvider(root,world,epoch);
  assert.equal(typeof p.pulse,'undefined');assert.equal(typeof p.act,'undefined');
  const a=p.snapshot(),direct=original(world,{op:'observe',after:0});
  assert.equal(a.revision,direct.revision);assert.equal(a.cursor,direct.cursor);
  assert.deepEqual(a.offers.map(({key,text})=>({key,text})),direct.offers);
  const lines=[];for(const line of direct.narrative){if(Array.from([...lines,line].join(' ')).length>500)break;lines.push(line);}
  assert.equal(a.observation.first_person,lines.join(' '));
  assert.equal(a.observation.event_id,a.revision.slice(0,48));assert.ok(p.verifyReceipt(a.observation));
  assert.equal(p.verifyReceipt({...a.observation,first_person:'I witnessed an invented fact.'}),false);
  assert.equal(p.verifyReceipt({...a.observation,world_epoch:'foreign'}),false);
  assert.throws(()=>new TowerReadProvider(root,world,'foreign').snapshot());
  assert.throws(()=>p.snapshot(-1));assert.throws(()=>p.snapshot(a.cursor+1));
  assert.equal(p.verifyReceipt({...a.observation,event_id:'L9999999999999999-'+'0'.repeat(32)}),false);
  assert.deepEqual(p.snapshot(),a);
  // Only the TEST HARNESS commands the genuine provider directly. Production adapter stays read-only.
  const offer=a.offers.find(o=>o.key.startsWith('move_'))||a.offers[0];assert.ok(offer);
  let result=original(world,{op:'pulse',request:{id:'test-1',steps:1000,revision:a.revision,choice:offer.key,policyRef:'test-policy'}});
  let b=p.snapshot(a.cursor),tries=0;
  while(b.busy&&tries++<8){
   result=original(world,{op:'pulse',request:{id:'test-next-'+tries,steps:1000,revision:b.revision,choice:null,policyRef:null}});
   b=p.snapshot(a.cursor);
  }
  assert.notEqual(b.revision,a.revision);
  assert.equal(p.verifyReceipt(a.observation),false);
  assert.ok(p.verifyReceipt(b.observation));
  assert.equal(b.cursor,result.cursor);
  const actual=original(world,{op:'observe',after:a.cursor});
  assert.deepEqual(b.events.map(x=>x.sequence),actual.events.map(x=>x.sequence));
  assert.ok(b.events.length>0,'expected original witnessed events');
  for(const e of b.events){
   assert.ok(p.verifyReceipt(e.receipt));
   assert.equal(p.verifyReceipt({...e.receipt,first_person:'I witnessed an invented fact.'}),false);
   assert.equal(p.verifyReceipt({...e.receipt,operation:'invented'}),false);
  }
  assert.deepEqual(p.snapshot(b.cursor).events,[]);
  const copy=path.join(tmp,'source');
  fs.cpSync(root,copy,{recursive:true,filter:s=>path.basename(s)!=='.git'});
  source(copy);fs.appendFileSync(path.join(copy,'src/doctor_world_cli.js'),'\n// tamper\n');
  assert.throws(()=>source(copy),/Changed pinned source/);
 }finally{fs.rmSync(tmp,{recursive:true,force:true});}
});

'use strict';
// Independent transport controls. These tests exercise ordering, corruption,
// gaps, replay and long histories, not organ-completion claims.
const test=require('node:test');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const {MAX_BATCH,counter,sequence,tagOf,progress,afterCheckpoint,batch,signProgress}=require('./tower_source_progress');

const epoch='test-progress';
const digest='d'.repeat(64);
const state=Object.freeze({checkpoint_sha256:'a'.repeat(64),waking_tick:17,state_revision:23});
const key=Buffer.alloc(32,0x33);
const hash=n=>crypto.createHash('sha256').update(String(n)).digest('hex');

function receipt(n,kind='observation',salt=''){
 return {sequence:n,sha256:hash(n+salt),kind:kind==='action'?'completed':'social',
  operation:kind==='action'?'rest':null,epistemic:'witnessed_experience',policy_ref:null,
  receipt:{world_id:'small-tower',world_epoch:epoch,
   event_id:'L'+n+'-'+hash(n+salt).slice(0,32),kind,first_person:'I witnessed event '+n+'.',
   operation:kind==='action'?'rest':'',successful:true,actor:null,social_valence:0,social_kind:null}};
}

function empty(){
 return {scope:'sealed_tower_source_progress',cursor:0,anchor:'',source_revision:'',seen:false,pending:null};
}

function sealed(cursor,anchor,revision=hash(cursor)){
 return {...empty(),cursor,anchor,source_revision:revision};
}

function provider(events,cursor){
 const history=[...events];
 const calls=[];
 return {epoch,calls,
  snapshot(after=0){
   calls.push(after);
   if(after>cursor)throw Error('Invalid source cursor');
   return {schema:'simple-tower-doctor-world-v1',epoch,revision:hash(cursor),cursor,
    busy:false,deceased:false,observation:{event_id:hash(cursor).slice(0,48)},
    offers:[],events:history.filter(e=>e.sequence>after).map(e=>structuredClone(e))};
  }
 };
}

test('canonical counters are safe, nonnegative integers without alternate decimal encodings',()=>{
 for(const value of [0,1,256,Number.MAX_SAFE_INTEGER])assert.equal(counter(value),value);
 for(const value of ['0','1','256',String(Number.MAX_SAFE_INTEGER)])assert.equal(counter(value),Number(value));
 for(const value of [-1,0.1,NaN,Infinity,Number.MAX_SAFE_INTEGER+1,'01','+1','-0','1.0',' 1','1 ','1e2','',null,undefined,true,{},[]])
  assert.throws(()=>counter(value),/counter/);
});

test('event tag parsing separates revision observations from ordered physical events',()=>{
 assert.equal(sequence('observation:'+'f'.repeat(48)),0);
 assert.equal(sequence(tagOf(receipt(1))),1);
 assert.equal(sequence(tagOf(receipt(Number.MAX_SAFE_INTEGER,'action'))),Number.MAX_SAFE_INTEGER);
 const invalid=[
  'action:'+'a'.repeat(48),'observation:L0-'+'a'.repeat(32),
  'observation:L01-'+'a'.repeat(32),'action:L-1-'+'a'.repeat(32),
  'action:L9007199254740992-'+'a'.repeat(32),'action:L1-'+'A'.repeat(32),
  'action:L1-'+'a'.repeat(31),'action:L1-'+'a'.repeat(33),
  'social:L1-'+'a'.repeat(32),'observation:L1-'+'a'.repeat(32)+'\n',
  'observation:L1-'+'a'.repeat(32)+'x','observation:L1-','',null
 ];
 for(const tag of invalid)assert.throws(()=>sequence(tag),undefined,String(tag));
 const altered=receipt(3);
 altered.sequence=4;
 assert.throws(()=>tagOf(altered),/Inconsistent/);
 assert.throws(()=>tagOf(null),/Missing/);
 assert.throws(()=>tagOf({...receipt(1),receipt:null}),/Missing/);
});

test('only exact native progress status can establish a transport checkpoint',()=>{
 assert.equal(progress(empty()).cursor,0);
 assert.equal(progress(sealed(50,tagOf(receipt(17)))).cursor,50);
 assert.equal(progress(sealed(50,'')).anchor,'');
 const bad=[
  null,{}, {...empty(),scope:'other'}, {...empty(),seen:0},
  {...empty(),cursor:'0'}, {...empty(),cursor:-1}, {...empty(),cursor:1},
  {...empty(),anchor:tagOf(receipt(1))}, {...empty(),source_revision:digest},
  {...sealed(2,tagOf(receipt(1))),source_revision:'bad'},
  sealed(2,tagOf(receipt(3))),sealed(2,'observation:'+'a'.repeat(48)),
  sealed(2,'invented')
 ];
 for(const value of bad)assert.throws(()=>progress(value));
});

test('raw source gaps do not become invented lived memories',()=>{
 const p=provider([receipt(3),receipt(9,'action'),receipt(31)],50);
 const snap=afterCheckpoint(p,empty());
 const next=batch(snap,empty());
 assert.deepEqual(next.tags,[tagOf(receipt(3)),tagOf(receipt(9,'action')),tagOf(receipt(31))]);
 assert.equal(next.cursor,50);
 const first=sealed(50,next.tags.at(-1),snap.revision);
 const p2=provider([receipt(3),receipt(9,'action'),receipt(31)],75);
 const tail=afterCheckpoint(p2,first);
 assert.deepEqual(tail.events,[]);
 assert.equal(batch(tail,first).cursor,75);
 assert.deepEqual(p2.calls,[30]);
 const signed=signProgress(p2,first,tail,state,digest,key);
 assert.equal(signed.manifest,'[]');
 assert.equal(signed.anchor,first.anchor);
 assert.equal(signed.to,75);
});

test('anchor independently rejects changed, absent and rewound original history',()=>{
 const good=receipt(10);
 const prior=sealed(20,tagOf(good));
 for(const p of [
  provider([receipt(10,'observation','changed')],25),
  provider([receipt(11)],25),
  provider([good],19),
  provider([],5)
 ])assert.throws(()=>afterCheckpoint(p,prior));
 const valid=provider([good,receipt(21),receipt(23)],25);
 const snap=afterCheckpoint(valid,prior);
 assert.deepEqual(snap.events.map(e=>e.sequence),[21,23]);
 assert.deepEqual(valid.calls,[9]);
});

test('out-of-order and duplicate source receipts cannot be checkpointed',()=>{
 const prior=sealed(5,'');
 const good=provider([receipt(8),receipt(9)],10).snapshot(5);
 const variants=[
  {...good,cursor:4},
  {...good,revision:'x'},
  {...good,events:null},
  {...good,events:[receipt(9),receipt(8)]},
  {...good,events:[receipt(8),receipt(8)]},
  {...good,events:[receipt(5)]},
  {...good,events:[receipt(11)]}
 ];
 for(const value of variants)assert.throws(()=>batch(value,prior));
});

test('long receipt history passes the former 4096 boundary through ordered batches',()=>{
 const events=Array.from({length:MAX_BATCH*20+17},(_,i)=>receipt(3*i+2,i%9===0?'action':'observation'));
 const cursor=events.at(-1).sequence+7;
 const p=provider(events,cursor);
 let prior=empty(),admitted=[],batches=0;
 while(prior.cursor<cursor){
  const snap=afterCheckpoint(p,prior),next=batch(snap,prior);
  assert.ok(next.tags.length<=MAX_BATCH);
  assert.ok(next.cursor>prior.cursor);
  admitted.push(...next.tags);
  prior=sealed(next.cursor,next.tags.at(-1)||prior.anchor,snap.revision);
  ++batches;
 }
 assert.equal(batches,21);
 assert.equal(admitted.length,events.length);
 assert.equal(new Set(admitted).size,events.length);
 assert.deepEqual(admitted,events.map(tagOf));
 assert.equal(prior.anchor,tagOf(events.at(-1)));
 assert.equal(prior.cursor,cursor);
 assert.ok(p.calls.slice(1).every((n,i)=>n>p.calls[i]));
 assert.deepEqual(afterCheckpoint(p,prior).events,[]);
});

test('restart at every batch boundary retains the exact anchor and next receipt',()=>{
 const events=Array.from({length:MAX_BATCH*3+5},(_,i)=>receipt(i*7+1));
 const cursor=events.at(-1).sequence+9;
 const expected=events.map(tagOf);
 let prior=empty(),seen=new Set();
 while(prior.cursor<cursor){
  const first=provider(events,cursor);
  const next=batch(afterCheckpoint(first,prior),prior);
  // Model only the transport crash: receipts are durable before progress.
  for(const tag of next.tags)seen.add(tag);
  const reopened=provider(events,cursor);
  const replay=batch(afterCheckpoint(reopened,structuredClone(prior)),prior);
  assert.deepEqual(replay,next);
  assert.ok(replay.tags.every(tag=>seen.has(tag)));
  const signed=signProgress(reopened,prior,afterCheckpoint(reopened,prior),state,digest,key);
  assert.deepEqual(JSON.parse(signed.manifest),replay.tags);
  prior=sealed(signed.to,signed.anchor,signed.revision);
 }
 assert.deepEqual([...seen],expected);
});

test('progress HMAC binds the prior anchor, raw cursor, native state and exact manifest bytes',()=>{
 const p=provider([receipt(5),receipt(9,'action')],12);
 const prior=sealed(5,tagOf(receipt(5)),hash(5));
 const snapshot=afterCheckpoint(p,prior);
 const s=signProgress(p,prior,snapshot,state,digest,key);
 const fields=['MINIMUS:AS004:tower-source-progress:v1','pretorius',epoch,'5','12',
  prior.anchor,snapshot.revision,'17','23',state.checkpoint_sha256,digest,s.manifest];
 const independent=crypto.createHmac('sha256',key).update(fields.join('\n')).digest('hex');
 assert.equal(s.token,independent);
 assert.equal(s.anchor,tagOf(receipt(9,'action')));
 assert.deepEqual(JSON.parse(s.manifest),[s.anchor]);
 for(const i of [2,3,4,5,6,7,8,9,10,11]){
  const altered=[...fields];
  altered[i]+='x';
  assert.notEqual(crypto.createHmac('sha256',key).update(altered.join('\n')).digest('hex'),s.token);
 }
 const changedState={...state,waking_tick:18};
 assert.notEqual(signProgress(p,prior,snapshot,changedState,digest,key).token,s.token);
 assert.notEqual(signProgress(p,prior,snapshot,state,'b'.repeat(64),key).token,s.token);
 assert.notEqual(signProgress(p,prior,snapshot,state,digest,Buffer.alloc(32,4)).token,s.token);
});

test('signer re-fetches original suffix and refuses altered observations and manifests',()=>{
 const p=provider([receipt(3),receipt(9)],12);
 const prior=empty(),snapshot=afterCheckpoint(p,prior);
 const variants=[
  {...snapshot,cursor:13},
  {...snapshot,revision:hash(13)},
  {...snapshot,events:snapshot.events.slice(1)},
  {...snapshot,events:[receipt(3,'observation','altered'),receipt(9)]},
  {...snapshot,observation:{event_id:'invented'}},
  {...snapshot,offers:[{key:'invented'}]},
  {...snapshot,busy:true},
  {...snapshot,deceased:true}
 ];
 for(const value of variants)assert.throws(()=>signProgress(p,prior,value,state,digest,key),/changed/);
 for(const invalid of [null,'key',Buffer.alloc(31),Buffer.alloc(33)])
  assert.throws(()=>signProgress(p,prior,snapshot,state,digest,invalid),/context/);
 assert.throws(()=>signProgress(p,prior,snapshot,{...state,checkpoint_sha256:'x'},digest,key),/context/);
 const done=sealed(12,tagOf(receipt(9)),snapshot.revision);
 assert.throws(()=>signProgress(p,done,afterCheckpoint(p,done),state,digest,key),/advance/);
});

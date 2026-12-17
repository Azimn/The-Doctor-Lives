'use strict';
// One externally scheduled cycle at a time. The canonical brain chooses,
// reserves and closes; this host transports its decisions without scoring.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {TowerReadProvider,source}=require('./tower_read_provider');
const {signReceipt,signOffers,signOutcome,signSocial,signFailure}=require('./tower_sign_receipt');
const {progress,afterCheckpoint,batch,tagOf,signProgress}=require('./tower_source_progress');
const {acquireTowerGuard,childStdio}=require('./tower_host_guard');
function run(program,args,options={}){
 const env={...process.env};delete env.NODE_OPTIONS;delete env.NODE_PATH;
 delete env.MINIMUS_RT_FAULT;delete env.MINIMUS_TEST_WEATHER_PAIR;
 const p=spawnSync(program,args,{encoding:'utf8',timeout:120000,maxBuffer:16000000,env,...options});
 if(p.error||p.status!==0)throw Error('Lifecycle command refused: '+args[0]+' '+String(p.error||p.stderr).slice(-500));
 return JSON.parse(p.stdout);
}

// Original request entries are durable in the pinned provider's verified
// save. Re-read under the existing host guard; never estimate from events,
// elapsed wall time or the size of a requested pulse.
function pulseLedger(provider,prior){
 provider.checkWorld();source(provider.root);
 const {load}=require(path.join(provider.root,'src/store'));
 const {externalIdentity,readCanon}=require(path.join(provider.root,'src/history'));
 const port=require(path.join(provider.root,'src/doctor_world_port'));
 const s=load(provider.world,externalIdentity(path.join(provider.root,'identity.json')),
  readCanon(path.join(provider.root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
 if(s.doctorWorld?.epoch!==provider.epoch||!s.doctorWorld.requests||
    typeof s.doctorWorld.requests!=='object'||Array.isArray(s.doctorWorld.requests))
  throw Error('Missing original pulse ledger');
 const hex=/^[a-f0-9]{64}$/;
 let count=0,elapsed=0,chain='0'.repeat(64),matched=prior.count===0&&prior.elapsed===0&&prior.chain===chain;
 for(const [id,entry] of Object.entries(s.doctorWorld.requests)){
  const r=entry?.result;
  if(!/^[a-zA-Z0-9_-]{1,100}$/.test(id)||!hex.test(entry?.signature)||
     !r||r.requestId!==id||!Number.isSafeInteger(r.elapsed)||r.elapsed<1||r.elapsed>1000||
     !Number.isSafeInteger(r.cursor)||r.cursor<0||!hex.test(r.revision)||
     typeof r.busy!=='boolean'||typeof r.deceased!=='boolean'||r.replayed!==false)
   throw Error('Invalid saved original pulse receipt');
  elapsed+=r.elapsed;count++;
  if(!Number.isSafeInteger(elapsed))throw Error('Physical duration overflow');
  chain=crypto.createHash('sha256').update(JSON.stringify([chain,id,entry.signature,r.elapsed,
   r.revision,r.cursor,r.busy,r.deceased])).digest('hex');
  if(count===prior.count)matched=elapsed===prior.elapsed&&chain===prior.chain;
 }
 if(!matched)throw Error('Original physical pulse ledger diverged from sealed prefix');
 return {count,elapsed,chain,revision:port.revision(s)};
}

function cycle({root,world,epoch,db,exe,key},options={}){
 db=fs.realpathSync(db);exe=fs.realpathSync(exe);
 if(!Buffer.isBuffer(key)||key.length!==32)throw Error('Explicit trusted source key required');
 const p=new TowerReadProvider(root,world,epoch);
 const guard=acquireTowerGuard(db,p.world);
 let scratch;
 try{
 p.inheritHostGuards(guard.descriptors);
 const stdio=childStdio(guard.descriptors);
 scratch=fs.mkdtempSync(path.join(os.tmpdir(),'minimus-tower-'));
 const native=(cmd,...args)=>run(exe,[cmd,db,...args.map(String)],{stdio});
 const state=()=>[native('certified-quiet-inspect'),native('certified-fingerprint').state_sha256];
 const status=(tag='-')=>progress(native('certified-tower-progress',epoch,tag));
 const input=(name,value)=>{const f=path.join(scratch,name);fs.writeFileSync(f,value,{mode:0o600});return f;};
 const receipt=(r,event=null)=>{
  const [s,d]=state(),social=r.actor!==null,v=social?signSocial(p,event,s,d,key):event?(event.kind==='action_failed'?signFailure(p,event,s,d,key):signOutcome(p,event,s,d,key)):signReceipt(p,r,s,d,key);
  const args=[v.epoch,v.kind,v.event,v.tick,v.operation,input('text',v.text),input('token',v.token)];
  return social?native('certified-tower-social',...args,v.actor,input('vector',v.vector)):event?native('certified-tower-outcome',...args,v.policy,v.source_hash):native('certified-tower-sense',...args);
 };
 const reconcileCadence=()=>{
  const prior=native('certified-tower-cadence',epoch),next=pulseLedger(p,prior);
  if(next.count===prior.count)return prior;
  const [s,d]=state();
  const fields=['MINIMUS:AS004:tower-pulse-cadence:v1','pretorius',epoch,
   String(prior.count),String(prior.elapsed),prior.chain,String(next.count),String(next.elapsed),
   next.chain,next.revision,String(s.waking_tick),String(s.state_revision),s.checkpoint_sha256,d];
  const token=crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex');
  const got=native('certified-tower-cadence-advance',epoch,next.count,next.elapsed,next.chain,
   next.revision,input('cadence-token',token));
  if(got.count!==next.count||got.elapsed!==next.elapsed||got.chain!==next.chain||
     got.revision!==next.revision||got.motor_authority!==false)
   throw Error('Native physical cadence disagrees with original ledger');
  return got;
 };
 const pulse=request=>{
  p.checkWorld();source(p.root);
  const r=run(process.execPath,[path.join(p.root,'src/doctor_world_cli.js'),p.world],
    {cwd:p.root,input:JSON.stringify({op:'pulse',request}),stdio});
  if(r.requestId!==request.id||!Number.isSafeInteger(r.cursor)||r.cursor<0||
     !Number.isSafeInteger(r.elapsed)||r.elapsed<1||r.elapsed>request.steps||
     !/^[a-f0-9]{64}$/.test(r.revision)||typeof r.busy!=='boolean'||typeof r.deceased!=='boolean'||typeof r.replayed!=='boolean')throw Error('Invalid original pulse result');
  reconcileCadence();
  return r;
 };
 // Real durable written delivery, not simulated speech or a listener reply.
 // A delivery key maps to one immutable file, allowing exact crash replay.
 const deliverExpression=policy=>{
  const r=native('certified-tower-expression-preview',epoch,policy);
  if(r.key==='tower-conversation:'+policy && r.state==='withheld' &&
     r.reason==='no_new_grounded_content' && !('content' in r) && !('digest' in r))return null;
  if(r.key!=='tower-conversation:'+policy||!['prepared','acknowledged'].includes(r.state)||
     typeof r.content!=='string'||crypto.createHash('sha256').update(r.content,'utf8').digest('hex')!==r.digest)
   throw Error('Invalid native public expression');
  const dir=db+'.written-transcript',file=path.join(dir,policy+'.txt');
  fs.mkdirSync(dir,{recursive:true,mode:0o700});
  const data=Buffer.from(r.content,'utf8');
  // Write a complete durable temporary file and publish atomically without replacing.
  const tmp=path.join(dir,'.'+policy+'.'+crypto.randomBytes(12).toString('hex'));
  const fd=fs.openSync(tmp,'wx',0o600);
  try{fs.writeFileSync(fd,data);fs.fsyncSync(fd);}finally{fs.closeSync(fd);}
  try{fs.linkSync(tmp,file);}catch(e){if(e.code!=='EEXIST')throw e;}finally{fs.unlinkSync(tmp);}
  const existing=fs.openSync(file,fs.constants.O_RDONLY|fs.constants.O_NOFOLLOW);
  try{if(!fs.fstatSync(existing).isFile()||!fs.readFileSync(existing).equals(data))throw Error('Written sink conflict');fs.fsyncSync(existing);}finally{fs.closeSync(existing);}
  for(const folder of [dir,path.dirname(dir)]){const dfd=fs.openSync(folder,'r');try{fs.fsyncSync(dfd);}finally{fs.closeSync(dfd);}}
  const msg=['MINIMUS:tower-written-sink:v1',epoch,policy,r.key,r.digest,'local-written-transcript'].join('\n');
  const token=crypto.createHmac('sha256',key).update(msg,'utf8').digest('hex');
  const ack=native('certified-tower-expression-ack',epoch,policy,input('expression-token',token));
  if(!ack.acknowledged||typeof ack.memory_id!=='string')throw Error('Native expression acknowledgment refused');
  return ack;
 };
 const admitted=[];
 function reconcile(){
  // All durable progress is derived from the same sealed native cartridge.
  // A receipt committed just before host failure is detected by exact ID,
  // not by volatile memory, active retrieval state or a host sidecar.
  for(;;){
   const prior=status(),snap=afterCheckpoint(p,prior),next=batch(snap,prior);
   if(next.cursor===prior.cursor)return snap;
   for(const e of next.events){
    const r=e.receipt,tag=tagOf(e);
    const ingress=status(tag);
    if(ingress.cursor!==prior.cursor||ingress.anchor!==prior.anchor)
     throw Error('Concurrent canonical source progress');
    if(ingress.seen)continue;
    if(e.epistemic!=='witnessed_experience'||(r.actor!==null&&r.social_kind!=='social'))
     throw Error('Unsupported source event requires reviewed ingress: '+e.kind);
    if(e.kind==='completed'||e.kind==='action_failed'){
     if(!ingress.pending||ingress.pending.policy!==e.policy_ref)
      throw Error('Completion has no matching pending native intention');
     admitted.push(receipt(r,e));
    }else admitted.push(receipt(r,r.actor!==null?e:null));
   }
   const [s,d]=state(),checkpoint=signProgress(p,prior,snap,s,d,key);
   const result=native('certified-tower-source-advance',epoch,checkpoint.from,
    checkpoint.to,checkpoint.revision,input('source-manifest',checkpoint.manifest),
    input('source-progress-token',checkpoint.token));
   if(result.cursor!==checkpoint.to||result.anchor!==checkpoint.anchor||
      result.admitted!==next.events.length||result.motor_authority!==false)
    throw Error('Native source progress disagrees with authenticated batch');
   if(result.cursor===snap.cursor)return {...snap,events:[]};
  }
 }
 const outcome=()=>{const a=admitted.find(x=>x.intention_closed);if(!a||!['kept','broken'].includes(a.intention_status))throw Error('Missing terminal outcome');return {completed:a.intention_status==='kept',failed:a.intention_status==='broken',terminal:true};};
 reconcileCadence(); // Recover physical pulses committed before a host crash.
 const recovered=status().pending;
 if(options.observeOnly&&recovered)throw Error('Observation-only boundary requires no pending intention');
 let snap=reconcile(),pending=status().pending;
 if(recovered&&!pending)return {policy:recovered.policy,selected:recovered.choice,admitted,...outcome(),recovered:true,revision:snap.revision};
 if(!pending){
  if(snap.busy||snap.deceased)throw Error('No available autonomous activity');
  if(!status('observation:'+snap.observation.event_id).seen)admitted.push(receipt(snap.observation));
  // Stop at a genuine sealed acquisition boundary, before any policy
  // or action selection. A later process resumes through the same receipt.
  if(options.observeOnly)return {pending:null,admitted,observed_only:true,
   observation_event_id:snap.observation.event_id,revision:snap.revision};
  const [s,d]=state(),o=signOffers(p,s,d,key);
  native('certified-tower-situated',epoch,'observation',o.revision,input('offers',o.packet),input('offer-token',o.token));
  pending=status().pending;
  if(!pending)throw Error('Native choice did not reserve its intention');
 }
 if(options.reserveOnly)return {pending,admitted,reserved_only:true};
 if(pending.choice==='converse')deliverExpression(pending.policy);
 // Replay identical original dispatch after any clean process restart.
 // Request ID, revision and action are derived solely from the committed brain.
 if(![100,1000].includes(pending.dispatch_steps))throw Error('Invalid persisted dispatch budget');
 const request={id:'native_'+pending.policy,steps:pending.dispatch_steps,revision:pending.revision,choice:pending.choice,policyRef:pending.policy};
 const pulse_receipt=pulse(request);
 // Original persisted pulse is now attested into sealed native custody.
 if(options.dispatchOnly)return {pending,admitted,dispatched_only:true,pulse_receipt};
 snap=reconcile();
 for(let n=0;snap.busy&&n<64;n++){
  if(!status().pending)throw Error('Physical activity outlived its commitment');
  const id='resume_'+crypto.createHash('sha256').update(pending.policy+'\n'+snap.revision).digest('hex');
  pulse({id,steps:1000,revision:snap.revision,choice:null,policyRef:null});
  snap=reconcile();
 }
 if(snap.busy||status().pending)throw Error('Bounded activity has not reached verified completion');
 return {policy:pending.policy,selected:pending.choice,admitted,...outcome(),revision:snap.revision};
 }finally{
 try{if(scratch)fs.rmSync(scratch,{recursive:true,force:true});}
 finally{guard.release();}
 }
}
if(require.main===module){
 const [root,world,epoch,db,exe,keyFile,mode='cycle']=process.argv.slice(2);
 if(!['cycle','observe','reserve','dispatch'].includes(mode))throw Error('Unknown mode');
 const raw=fs.readFileSync(keyFile,'utf8').trim();
 if(!/^[a-f0-9]{64}$/.test(raw))throw Error('Invalid source key file');
 console.log(JSON.stringify(cycle({root,world,epoch,db,exe,key:Buffer.from(raw,'hex')},{observeOnly:mode==='observe',reserveOnly:mode==='reserve',dispatchOnly:mode==='dispatch'})));
}
module.exports={cycle};

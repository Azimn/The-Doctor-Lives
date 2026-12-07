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
 const pulse=request=>{
  p.checkWorld();source(p.root);
  const r=run(process.execPath,[path.join(p.root,'src/doctor_world_cli.js'),p.world],
    {cwd:p.root,input:JSON.stringify({op:'pulse',request}),stdio});
  if(r.requestId!==request.id||!Number.isSafeInteger(r.cursor)||r.cursor<0||
     !Number.isSafeInteger(r.elapsed)||r.elapsed<1||r.elapsed>request.steps||
     !/^[a-f0-9]{64}$/.test(r.revision)||typeof r.busy!=='boolean'||typeof r.deceased!=='boolean'||typeof r.replayed!=='boolean')throw Error('Invalid original pulse result');
  return r;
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
 const recovered=status().pending;
 let snap=reconcile(),pending=status().pending;
 if(recovered&&!pending)return {policy:recovered.policy,selected:recovered.choice,admitted,...outcome(),recovered:true,revision:snap.revision};
 if(!pending){
  if(snap.busy||snap.deceased)throw Error('No available autonomous activity');
  if(!status('observation:'+snap.observation.event_id).seen)admitted.push(receipt(snap.observation));
  const [s,d]=state(),o=signOffers(p,s,d,key);
  native('certified-tower-situated',epoch,'observation',o.revision,input('offers',o.packet),input('offer-token',o.token));
  pending=status().pending;
  if(!pending)throw Error('Native choice did not reserve its intention');
 }
 if(options.reserveOnly)return {pending,admitted,reserved_only:true};
 // Replay identical original dispatch after any clean process restart.
 // Request ID, revision and action are derived solely from the committed brain.
 if(![100,1000].includes(pending.dispatch_steps))throw Error('Invalid persisted dispatch budget');
 const request={id:'native_'+pending.policy,steps:pending.dispatch_steps,revision:pending.revision,choice:pending.choice,policyRef:pending.policy};
 const pulse_receipt=pulse(request);
 // Diagnostic transport receipt only. Not native authenticated cadence custody.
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
 if(!['cycle','reserve','dispatch'].includes(mode))throw Error('Unknown mode');
 const raw=fs.readFileSync(keyFile,'utf8').trim();
 if(!/^[a-f0-9]{64}$/.test(raw))throw Error('Invalid source key file');
 console.log(JSON.stringify(cycle({root,world,epoch,db,exe,key:Buffer.from(raw,'hex')},{reserveOnly:mode==='reserve',dispatchOnly:mode==='dispatch'})));
}
module.exports={cycle};

'use strict';
// Experimental local operator input, separately provisioned and labeled.
// It neither creates a physical event nor selects or dispatches an action.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {TowerReadProvider}=require('./tower_read_provider');
const {progress,afterCheckpoint}=require('./tower_source_progress');
const {acquireTowerGuard,childStdio}=require('./tower_host_guard');
const ACTOR='Rosa Brandl';
const HEX=/^[a-f0-9]{64}$/;
function parse(raw){
 const obj=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
 if(!obj||Object.getPrototypeOf(obj)!==Object.prototype||
    Object.keys(obj).sort().join(',')!=='request_id,text'||
    typeof obj.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(obj.request_id)||
    typeof obj.text!=='string'||obj.text!==obj.text.trim()||!obj.text||
    Array.from(obj.text).length>400||Buffer.byteLength(obj.text,'utf8')>1500||
    /[\u0000-\u001f\u007f-\u009f]/u.test(obj.text)||
    Buffer.from(obj.text,'utf8').toString('utf8')!==obj.text)throw Error('Invalid authored visitor turn');
 return obj;
}
function integer(value){
 if(typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value))value=Number(value);
 if(!Number.isSafeInteger(value)||value<0)throw Error('Invalid native counter');
 return value;
}
function admit({root,world,epoch,db,exe,key},input){
 if(!Buffer.isBuffer(key)||key.length!==32)throw Error('Separate provisioned visitor credential required');
 const turn=parse(input);
 db=fs.realpathSync(db);exe=fs.realpathSync(exe);
 const p=new TowerReadProvider(root,world,epoch);
 const guard=acquireTowerGuard(db,p.world);
 let scratch;
 try{
  p.inheritHostGuards(guard.descriptors);
  const env={...process.env};delete env.NODE_OPTIONS;delete env.NODE_PATH;
  delete env.MINIMUS_RT_FAULT;delete env.MINIMUS_TEST_WEATHER_PAIR;
  const native=(cmd,...args)=>{
   const result=spawnSync(exe,[cmd,db,...args.map(String)],{env,encoding:'utf8',
    timeout:120000,maxBuffer:16000000,stdio:childStdio(guard.descriptors)});
   if(result.error||result.status!==0)throw Error('Authored visitor lifecycle refused: '+cmd);
   return JSON.parse(result.stdout);
  };
  const prior=progress(native('certified-tower-progress',epoch,'-'));
  const snap=afterCheckpoint(p,prior);
  if(prior.pending||snap.cursor!==prior.cursor||snap.busy||snap.deceased||
    !snap.offers.some(x=>x.key==='converse')||
    !snap.observation.first_person.includes('I see Rosa Brandl here with me.'))
   throw Error('No verified, idle Rosa conversation boundary');
  // Ingress changes the native tick. Do it before the current revision's
  // original observation is acquired, so normal host selection still owns it.
  const ob=progress(native('certified-tower-progress',epoch,'observation:'+snap.revision.slice(0,48)));
  if(ob.seen)throw Error('Current physical observation already admitted; resolve that boundary first');
  const state=native('certified-quiet-inspect'),fp=native('certified-fingerprint').state_sha256;
  if(!HEX.test(state.checkpoint_sha256)||!HEX.test(fp))throw Error('Invalid sealed native state');
  const tick=integer(state.waking_tick)+1,rev=integer(state.state_revision);
  if(!Number.isSafeInteger(tick))throw Error('Native wake overflow');
  const event=crypto.createHash('sha256').update(JSON.stringify(['local-authored-visitor-v1',epoch,turn.request_id])).digest('hex').slice(0,48);
  const text='I heard '+ACTOR+' say, “'+turn.text+'”';
  const vector=JSON.stringify([0.2,0,0.5,0,0,0,0,0,0,0,0,0]);
  const fields=['MINIMUS:AS004:tower-authored-visitor:v1','pretorius',epoch,'observation',event,
   String(tick),String(rev),state.checkpoint_sha256,fp,'authored-visitor',ACTOR,vector,text];
  const token=crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex');
  scratch=fs.mkdtempSync(path.join(os.tmpdir(),'minimus-authored-'));
  const file=(name,data)=>{const f=path.join(scratch,name);fs.writeFileSync(f,data,{mode:0o600});return f;};
  const got=native('certified-tower-authored-visitor',epoch,'observation',event,tick,
   file('text',text),file('receipt',token),ACTOR,file('vector',vector));
  if(got.scope!=='certified_tower_authored_visitor_ingress'||got.motor_authority!==false)
   throw Error('Unexpected authored visitor receipt');
  return {request_id:turn.request_id,attribution:'local_operator_authored_roleplay',actor:ACTOR,
   exact_text:turn.text,source_id:event,physical_revision:snap.revision,receipt:got};
 }finally{
  try{if(scratch)fs.rmSync(scratch,{recursive:true,force:true});}
  finally{guard.release();}
 }
}
if(require.main===module){
 const [root,world,epoch,db,exe,keyFile]=process.argv.slice(2);
 const raw=fs.readFileSync(keyFile,'utf8').trim();
 if(!HEX.test(raw))throw Error('Invalid separately provisioned source credential');
 try{console.log(JSON.stringify(admit({root,world,epoch,db,exe,key:Buffer.from(raw,'hex')},fs.readFileSync(0))));}
 catch(e){console.error(e.message);process.exitCode=2;}
}
module.exports={parse,admit};

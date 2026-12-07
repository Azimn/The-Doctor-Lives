'use strict';
// Read-only trusted host adapter for the original physical world.
// No cognitive authority, signing key, policy selection or motor execution.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {isDeepStrictEqual}=require('node:util');
const {childStdio}=require('./tower_host_guard');
const PIN='2e2ffb0658dea77da4b6cece1b783ad236bf30ff';
const MANIFEST='2c995769410fb0f84955e20066d7526d20ca4310';
const EPOCH=/^[a-zA-Z0-9_-]{1,63}$/;
const HEX=/^[a-f0-9]{64}$/;
const MAX=16_000_000;
const MAP=Object.freeze({
 sleep:'avoid',rest:'avoid',eat:'avoid',cook:'persist',tea:'persist',prepare:'persist',diary:'create',read:'explore',
 work:'create',inspect:'explore',study:'explore',walk:'explore',tend:'persist',gather_fuel:'persist',draw_water:'persist',
 converse:'approach',trade:'cooperate',settle_account:'cooperate',meet_carrier:'approach',check_mail:'explore',
 read_letter:'explore',write_reply:'create',post_reply:'persist',open_parcel:'explore',preserve:'persist',
 move_bedchamber:'avoid',move_library:'explore',move_kitchen:'persist',move_laboratory:'create',move_garden:'explore'
});
const VALENCE=Object.freeze({greeting:.15,conversation:.20,trade:.25,negotiation:.10,friction:-.40,insult:-.60,gift:.35});
const SOCIAL=new Set(['social','visitor_conversation','carrier_conversation','letter_read','merchant_settlement']);
const ID=/^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$/;
function fail(message){throw new Error(message);}
function blob(raw){return crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');}
function source(root){
 const manifestRaw=fs.readFileSync(path.join(__dirname,'source-manifest.json'));
 if(blob(manifestRaw)!==MANIFEST)fail('Manifest changed');
 const manifest=JSON.parse(manifestRaw);
 if(manifest.commit!==PIN)fail('Unexpected provider pin');
 const base=fs.realpathSync(root);
 for(const [relative,expected] of Object.entries(manifest.files)){
  const f=path.join(base,relative);
  // Reject linked parents as well as final links.
  if(fs.realpathSync(f)!==f||!fs.lstatSync(f).isFile()||blob(fs.readFileSync(f))!==expected)fail('Changed pinned source: '+relative);
 }
 return base;
}
function firstPerson(text){return typeof text==='string'&&/^(I |My |Mine |Me )/.test(text)&&!/[\u0000-\u001f\u007f]/.test(text);}
function length(s){return Array.from(s).length;}
function observation(s){
 let text='';
 for(const line of s.narrative){
  const next=text?text+' '+line:line;
  if(length(next)>500)break;
  text=next;
 }
 if(!firstPerson(text))fail('No bounded first-person observation');
 return {world_id:'small-tower',world_epoch:s.epoch,event_id:s.revision.slice(0,48),kind:'observation',
 first_person:text,operation:'',successful:true,actor:null,social_valence:0,social_kind:null};
}
function eventReceipt(epoch,e){
 if(!e||!Number.isSafeInteger(e.sequence)||e.sequence<1||e.id!=='L'+e.sequence||!HEX.test(e.sha256)||
    !firstPerson(e.text)||length(e.text)>500||typeof e.kind!=='string')fail('Malformed original event');
 const action=e.kind==='completed';
 if(action&&(!ID.test(e.operation)||typeof e.operation!=='string'))fail('Missing action operation');
 const actor=SOCIAL.has(e.kind)?e.actor:null;
 if(actor!==null&&(typeof actor!=='string'||!/^[A-Za-z0-9][A-Za-z0-9 .,'’_-]{0,79}$/.test(actor)))fail('Invalid actor');
 const id=e.id+'-'+e.sha256.slice(0,32);
 if(!ID.test(id))fail('Oversized event id');
 return {world_id:'small-tower',world_epoch:epoch,event_id:id,kind:action?'action':'observation',
 first_person:e.text,operation:action?e.operation:'',successful:true,actor,
 social_valence:actor&&Object.hasOwn(VALENCE,e.socialKind)?VALENCE[e.socialKind]:0,
 social_kind:actor?(e.kind==='letter_read'?'communication':'social'):null};
}
class TowerReadProvider {
 constructor(root,world,epoch){
  if(typeof epoch!=='string'||!EPOCH.test(epoch))fail('Explicit bounded epoch required');
  this.root=source(root);
  this.world=path.resolve(world);
  this.epoch=epoch;
  this.cursorFloor=0;
  this.hostGuards=[];
  // Do not implicitly enroll, create or migrate a world.
  this.checkWorld();
 }
 inheritHostGuards(descriptors){
  childStdio(descriptors);
  if(this.hostGuards.length)fail('Host guard is already attached');
  this.hostGuards=Object.freeze([...descriptors]);
 }
 checkWorld(){
  if(fs.realpathSync(this.world)!==this.world||!fs.lstatSync(this.world).isFile())fail('Dedicated regular world save required');
 }
 snapshot(after=0){
  if(!Number.isSafeInteger(after)||after<0)fail('Invalid source cursor');
  this.checkWorld();source(this.root);
  const env={...process.env};delete env.NODE_OPTIONS;delete env.NODE_PATH;
  const r=spawnSync(process.execPath,[path.join(this.root,'src/doctor_world_cli.js'),this.world],{
   cwd:this.root,env,input:JSON.stringify({op:'observe',after}),encoding:'utf8',timeout:60000,maxBuffer:MAX,stdio:childStdio(this.hostGuards)
  });
  if(r.error||r.status!==0)fail('Original provider failed: '+String(r.error||r.stderr).slice(-400));
  const s=JSON.parse(r.stdout);
  if(s.schema!=='simple-tower-doctor-world-v1'||s.epoch!==this.epoch||!HEX.test(s.revision)||
     !Number.isSafeInteger(s.cursor)||s.cursor<after||typeof s.busy!=='boolean'||typeof s.deceased!=='boolean'||
     !Array.isArray(s.narrative)||!s.narrative.length||!s.narrative.every(firstPerson)||
     !Array.isArray(s.offers)||s.offers.length>32||!Array.isArray(s.events))fail('Unexpected source snapshot');
  const keys=new Set();
  const offers=s.offers.map(o=>{
   if(!o||typeof o.key!=='string'||!Object.hasOwn(MAP,o.key)||keys.has(o.key)||
     typeof o.text!=='string'||!o.text.startsWith('I could ')||!firstPerson(o.text))fail('Invalid offer');
   keys.add(o.key);return {key:o.key,text:o.text,tendency:MAP[o.key]};
  });
  if((s.busy||s.deceased)&&offers.length)fail('Infeasible active-world offers');
  let last=after;
  const events=s.events.map(e=>{
   if(!e||!Number.isSafeInteger(e.sequence)||e.sequence<=last||e.sequence>s.cursor)fail('Out of order source events');
   last=e.sequence;
   if(e.policyRef!==null&&(typeof e.policyRef!=='string'||!/^[A-Za-z0-9_-]{1,100}$/.test(e.policyRef)))fail('Invalid policy reference');
   if(e.operation!==null&&(typeof e.operation!=='string'||!ID.test(e.operation)))fail('Invalid physical operation');
   if(!['witnessed_experience','received_testimony'].includes(e.epistemic))fail('Unknown event provenance');
   return {sequence:e.sequence,sha256:e.sha256,kind:e.kind,operation:e.operation,policy_ref:e.policyRef,epistemic:e.epistemic,receipt:eventReceipt(s.epoch,e)};
  });
  this.cursorFloor=Math.max(this.cursorFloor,s.cursor);
  return {schema:s.schema,epoch:s.epoch,revision:s.revision,cursor:s.cursor,busy:s.busy,deceased:s.deceased,
   observation:observation(s),offers,events};
 }
 current(){return this.snapshot(this.cursorFloor);}
 // Re-fetch and compare the whole event, including engineering fields
 // absent from VirtualWorldReceipt. Never infer policyRef from receipt text.
 verifyEvent(event){
  if(!event||!Number.isSafeInteger(event.sequence)||event.sequence<1||
     !event.receipt||event.receipt.world_epoch!==this.epoch)return false;
  const latest=this.current();
  if(event.sequence>latest.cursor)return false;
  const found=this.snapshot(event.sequence-1).events.find(e=>e.sequence===event.sequence);
  return !!found&&isDeepStrictEqual(found,event);
 }
 verifyReceipt(receipt){
  if(!receipt||receipt.world_id!=='small-tower'||receipt.world_epoch!==this.epoch||typeof receipt.event_id!=='string')return false;
  if(/^[a-f0-9]{48}$/.test(receipt.event_id))return isDeepStrictEqual(this.current().observation,receipt);
  const m=/^L([1-9][0-9]*)-[a-f0-9]{32}$/.exec(receipt.event_id);
  if(!m)return false;
  const seq=Number(m[1]);
  if(!Number.isSafeInteger(seq))return false;
  const latest=this.current();
  if(seq>latest.cursor)return false;
  const event=this.snapshot(seq-1).events.find(e=>e.sequence===seq);
  return !!event&&isDeepStrictEqual(event.receipt,receipt);
 }
}
module.exports={TowerReadProvider,source,PIN};

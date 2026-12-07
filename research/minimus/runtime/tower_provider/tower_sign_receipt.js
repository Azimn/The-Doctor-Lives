'use strict';
// Trusted host handoff for the existing pinned Tower read provider.
// No motor operation, enrollment, source key discovery or cognition.
const crypto=require('node:crypto');
const {TowerReadProvider}=require('./tower_read_provider');
const HEX=/^[a-f0-9]{64}$/;
const ID=/^[A-Za-z0-9_-]{1,64}$/;
function integer(value){
 if(typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value))value=Number(value);
 if(!Number.isSafeInteger(value)||value<0)throw Error('Invalid native state counter');
 return value;
}
function signReceipt(provider,receipt,state,digest,key){
 if(!(provider instanceof TowerReadProvider)||!Buffer.isBuffer(key)||key.length!==32||
    !receipt||receipt.world_id!=='small-tower'||receipt.world_epoch!==provider.epoch||
    !ID.test(receipt.event_id)||!['observation','action'].includes(receipt.kind)||
    receipt.successful!==true||receipt.actor!==null||receipt.social_valence!==0||receipt.social_kind!==null||
    typeof receipt.first_person!=='string'||Array.from(receipt.first_person).length>500||
    Buffer.byteLength(receipt.first_person,'utf8')>2000||
    (receipt.kind==='observation'?receipt.operation!=='':!ID.test(receipt.operation)))
  throw Error('Unsupported Tower receipt');
 if(!state||!HEX.test(state.checkpoint_sha256)||!HEX.test(digest))throw Error('Invalid native state fingerprint');
 const tick=integer(state.waking_tick)+1,revision=integer(state.state_revision);
 if(!Number.isSafeInteger(tick))throw Error('Native waking tick overflow');
 // Re-fetch the original source before signing. An observation is current
 // only at its exact revision; historic event receipts are source verified.
 if(!provider.verifyReceipt(receipt))throw Error('Unverified Tower receipt');
 const fields=['MINIMUS:AS004:tower-receipt:v1','pretorius',receipt.world_epoch,receipt.kind,
  receipt.event_id,String(tick),String(revision),state.checkpoint_sha256,digest,receipt.operation,receipt.first_person];
 return {epoch:receipt.world_epoch,kind:receipt.kind,event:receipt.event_id,tick,operation:receipt.operation,
  text:receipt.first_person,token:crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex')};
}
// Sign only an actual current full revision and its feasible offers.
function signOffers(provider,state,digest,key){
 if(!(provider instanceof TowerReadProvider)||!Buffer.isBuffer(key)||key.length!==32||
    !state||!HEX.test(state.checkpoint_sha256)||!HEX.test(digest))throw Error('Invalid situated source context');
 const s=provider.snapshot();
 if(s.busy||s.deceased||!s.offers.length)throw Error('No feasible physical offers');
 const packet=JSON.stringify(s.offers.map(o=>({...o,regulatory:0})));
 const fields=['MINIMUS:AS004:tower-situated:v1','pretorius',s.epoch,'observation',s.revision,
  String(integer(state.waking_tick)),String(integer(state.state_revision)),state.checkpoint_sha256,digest,packet];
 return {epoch:s.epoch,revision:s.revision,packet,token:crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex')};
}
// The full original event, not merely its subjective receipt, establishes
// policy origin. This is a trusted host seam, not a motor operation.
function signOutcome(provider,event,state,digest,key){
 if(!event||event.kind!=='completed'||!ID.test(event.policy_ref||'')||
    !HEX.test(event.sha256||'')||!event.receipt||event.receipt.kind!=='action'||
    event.operation!==event.receipt.operation||!provider.verifyEvent(event))
  throw Error('Unverified policy-linked completion');
 const result=signReceipt(provider,event.receipt,state,digest,key);
 const fields=['MINIMUS:AS004:tower-outcome:v1','pretorius',result.epoch,result.kind,
  result.event,String(result.tick),String(integer(state.state_revision)),state.checkpoint_sha256,
  digest,event.policy_ref,event.sha256,result.operation,result.text];
 return {...result,policy:event.policy_ref,source_hash:event.sha256,
  token:crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex')};
}
// Original witnessed social projection. Source supplies actor and valence.
function signSocial(provider,event,state,digest,key){
 const r=event&&event.receipt;
 if(!(provider instanceof TowerReadProvider)||!Buffer.isBuffer(key)||key.length!==32||
    !state||!HEX.test(state.checkpoint_sha256)||!HEX.test(digest)||!r||
    event.epistemic!=='witnessed_experience'||r.kind!=='observation'||r.operation!==''||
    r.social_kind!=='social'||typeof r.actor!=='string'||!/^[A-Za-z0-9][A-Za-z0-9 .,'_-]{0,79}$/.test(r.actor)||
    !Number.isFinite(r.social_valence)||Math.abs(r.social_valence)>1||
    r.world_epoch!==provider.epoch||!ID.test(r.event_id)||!r.successful||
    typeof r.first_person!=='string'||Buffer.byteLength(r.first_person,'utf8')>2000||!provider.verifyEvent(event))
  throw Error('Unverified witnessed social receipt');
 const tick=integer(state.waking_tick)+1,revision=integer(state.state_revision);
 const vector=JSON.stringify([r.social_valence,0,.5,0,0,0,0,0,0,0,0,0]);
 const fields=['MINIMUS:AS004:tower-social:v1','pretorius',r.world_epoch,r.kind,r.event_id,
  String(tick),String(revision),state.checkpoint_sha256,digest,'',r.actor,vector,r.first_person];
 return {epoch:r.world_epoch,kind:r.kind,event:r.event_id,tick,operation:'',actor:r.actor,vector,
  text:r.first_person,token:crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex')};
}
// A failed activity is a witnessed observation, never completed experience.
function signFailure(provider,event,state,digest,key){
 const r=event&&event.receipt;
 if(!r||event.kind!=='action_failed'||event.epistemic!=='witnessed_experience'||
    !ID.test(event.policy_ref||'')||!ID.test(event.operation||'')||!HEX.test(event.sha256||'')||
    r.kind!=='observation'||r.operation!==''||r.first_person!=='I could not complete my intended activity.'||
    !provider.verifyEvent(event))throw Error('Unverified policy-linked failure');
 const result=signReceipt(provider,r,state,digest,key);
 const fields=['MINIMUS:AS004:tower-failure:v1','pretorius',result.epoch,result.kind,
  result.event,String(result.tick),String(integer(state.state_revision)),state.checkpoint_sha256,
  digest,event.policy_ref,event.sha256,event.operation,result.text];
 return {...result,operation:event.operation,policy:event.policy_ref,source_hash:event.sha256,
  token:crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex')};
}
module.exports={signReceipt,signOffers,signOutcome,signSocial,signFailure};

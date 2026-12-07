'use strict';
// Pure transport validation for the pinned provider and canonical receipts.
// No independent clock, cognitive state, action selection or state file.
const crypto=require('node:crypto');
const {isDeepStrictEqual}=require('node:util');
const HEX=/^[a-f0-9]{64}$/;
const MAX_BATCH=256;

function counter(value){
 if(typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value))value=Number(value);
 if(!Number.isSafeInteger(value)||value<0)throw Error('Invalid source progress counter');
 return value;
}

function sequence(tag){
 if(typeof tag!=='string')throw Error('Invalid source receipt tag');
 if(/^observation:[a-f0-9]{48}$/.test(tag))return 0;
 const m=/^(?:action|observation):L([1-9][0-9]*)-[a-f0-9]{32}$/.exec(tag);
 if(!m)throw Error('Invalid ordered source receipt tag');
 return counter(m[1]);
}

function tagOf(event){
 if(!event||!event.receipt)throw Error('Missing original receipt');
 const tag=event.receipt.kind+':'+event.receipt.event_id;
 if(sequence(tag)!==counter(event.sequence)||event.sequence===0)
  throw Error('Inconsistent original sequence');
 return tag;
}

function progress(value){
 if(!value||value.scope!=='sealed_tower_source_progress'||
    typeof value.anchor!=='string'||typeof value.source_revision!=='string'||
    typeof value.seen!=='boolean')
  throw Error('Invalid canonical source progress');
 const cursor=counter(value.cursor);
 if(cursor!==value.cursor||(!cursor&&(value.anchor||value.source_revision))||
    (cursor&&!HEX.test(value.source_revision))||
    (value.anchor&&(!sequence(value.anchor)||sequence(value.anchor)>cursor)))
  throw Error('Malformed canonical source progress');
 return value;
}

function afterCheckpoint(provider,prior){
 progress(prior);
 // An anchor check is deliberately independent of the suffix watermark.
 // Fetch only from just before the last admitted visible event.
 const after=prior.anchor?sequence(prior.anchor)-1:prior.cursor;
 const snapshot=provider.snapshot(after);
 if(snapshot.cursor<prior.cursor)throw Error('Original source rewound behind sealed progress');
 if(prior.anchor&&!snapshot.events.some(event=>tagOf(event)===prior.anchor))
  throw Error('Original source no longer contains the sealed receipt anchor');
 return {...snapshot,events:snapshot.events.filter(event=>event.sequence>prior.cursor)};
}

function batch(snapshot,prior){
 progress(prior);
 const end=counter(snapshot.cursor);
 if(end<prior.cursor||!HEX.test(snapshot.revision)||!Array.isArray(snapshot.events))
  throw Error('Invalid original source batch');
 let last=prior.cursor;
 for(const event of snapshot.events){
  tagOf(event);
  if(event.sequence<=last||event.sequence>end)
   throw Error('Nonmonotonic original source batch');
  last=event.sequence;
 }
 const events=snapshot.events.slice(0,MAX_BATCH);
 const cursor=snapshot.events.length>events.length?events.at(-1).sequence:end;
 return {cursor,events,tags:events.map(tagOf)};
}

// The signer independently re-fetches the exact original suffix after the
// native checkpoint. Native verifies the manifest against its own events.
function signProgress(provider,prior,snapshot,state,digest,key){
 if(!Buffer.isBuffer(key)||key.length!==32||!state||
    !HEX.test(state.checkpoint_sha256)||!HEX.test(digest))
  throw Error('Invalid authenticated source progress context');
 const actual=afterCheckpoint(provider,prior);
 if(!isDeepStrictEqual(actual,snapshot))
  throw Error('Original source changed while reconciling progress');
 const next=batch(actual,prior);
 if(next.cursor<=prior.cursor)throw Error('Source progress must advance');
 const manifest=JSON.stringify(next.tags);
 const fields=['MINIMUS:AS004:tower-source-progress:v1','pretorius',
  provider.epoch,String(prior.cursor),String(next.cursor),prior.anchor,
  actual.revision,String(counter(state.waking_tick)),
  String(counter(state.state_revision)),state.checkpoint_sha256,digest,manifest];
 return {epoch:provider.epoch,from:prior.cursor,to:next.cursor,
  revision:actual.revision,manifest,anchor:next.tags.at(-1)||prior.anchor,
  token:crypto.createHmac('sha256',key).update(fields.join('\n'),'utf8').digest('hex')};
}

module.exports={MAX_BATCH,counter,sequence,tagOf,progress,afterCheckpoint,batch,signProgress};

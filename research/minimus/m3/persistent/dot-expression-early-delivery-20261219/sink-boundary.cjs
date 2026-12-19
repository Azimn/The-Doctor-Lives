'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const crypto = require('node:crypto'), {spawnSync} = require('node:child_process');
const hash = x => crypto.createHash('sha256').update(x).digest('hex');
const sourcePath=path.resolve(process.argv[2]||'tower_lifecycle.js');
const mode=process.argv[3], root=process.argv[4];
const policy='test-native-policy-3', epoch='isolated-sink-fixture';
const content='Good day. What brings you to the tower today?';
const deliveryKey='tower-conversation:'+policy;
const syntheticKey=Buffer.alloc(32, 42);
const snippet=fs.readFileSync(sourcePath,'utf8').split(' const deliverExpression=policy=>{')[1]?.split('\n const admitted=[];')[0];
assert.ok(snippet, 'Pinned production function boundary missing');
const source='return (policy=>{'+snippet.trimEnd().replace(/;$/,'')+');';
const db=path.join(root||os.tmpdir(),'fixture.sqlite3');
const sink=db+'.written-transcript';
const dest=path.join(sink,policy+'.txt');
if (mode) {
  const calls=path.join(root,'adapter.ndjson');
  const journal=info=>fs.appendFileSync(calls, JSON.stringify(info)+'\n');
  const input=(_name,value)=>value; // Test double for scratch-token transport.
  const native=(command, passedEpoch, passedPolicy, token)=>{
    assert.equal(passedEpoch,epoch);assert.equal(passedPolicy,policy);
    journal(command);
    if (command==='certified-tower-expression-preview') {
      return {key:mode==='bad-preview-key'?'other':deliveryKey,
        content,digest:mode==='bad-digest'?'0'.repeat(64):hash(content),
        state:mode==='cold-after-commit'?'acknowledged':'prepared'};
    }
    assert.equal(command,'certified-tower-expression-ack');
    assert.equal(fs.readFileSync(dest,'utf8'),content);
    const message=['MINIMUS:tower-written-sink:v1',epoch,policy,deliveryKey,hash(content),'local-written-transcript'].join('\n');
    assert.equal(token,crypto.createHmac('sha256',syntheticKey).update(message).digest('hex'));
    if (mode==='die-before-ack') process.exit(77);
    if (mode==='decline-ack') return {acknowledged:false};
    return {acknowledged:true,memory_id:'test-double-memory-id'};
  };
  const fn=new Function('fs','path','crypto','db','key','epoch','native','input',source)(
    fs,path,crypto,db,syntheticKey,epoch,native,input);
  try { process.stdout.write(JSON.stringify(fn(policy))); }
  catch (e) { console.error(e.message); process.exit(2); }
} else {
  const top=fs.mkdtempSync(path.join(os.tmpdir(),'minimus-written-sink-'));
  const results=[];
  const scenario=(name, pre, sequence)=>{
    const home=path.join(top,name);fs.mkdirSync(home);
    const dir=path.join(home,'fixture.sqlite3.written-transcript');
    const file=path.join(dir,policy+'.txt'), log=path.join(home,'adapter.ndjson');
    if(pre!==null){fs.mkdirSync(dir);fs.writeFileSync(file,pre);}
    let inode=null;
    for(const [arm,status,hasAck,expectedBytes] of sequence){
      const before=fs.existsSync(log)?fs.readFileSync(log,'utf8').trim().split('\n').length:0;
      const p=spawnSync(process.execPath,[__filename,sourcePath,arm,home],{encoding:'utf8',timeout:10000});
      assert.equal(p.status,status,p.stderr);
      const commands=fs.readFileSync(log,'utf8').trim().split('\n').slice(before).map(JSON.parse);
      assert.deepEqual(commands,hasAck?['certified-tower-expression-preview','certified-tower-expression-ack']:['certified-tower-expression-preview']);
      const files=fs.existsSync(dir)?fs.readdirSync(dir):[];
      if(expectedBytes===null)assert.deepEqual(files,[]);
      else{
        assert.deepEqual(files,[policy+'.txt']);
        assert.equal(fs.readFileSync(file,'utf8'),expectedBytes);
        const newInode=fs.statSync(file).ino;
        if(inode!==null) assert.equal(newInode,inode);
        inode=newInode;
      }
      results.push({name,arm,status,ack_boundary_called:hasAck,sink_files:files.length,
        verified_content:expectedBytes===content,retained_conflicting_bytes:expectedBytes!==null&&expectedBytes!==content});
    }
  };
  try {
    scenario('cold replay',null,[['normal',0,true,content],['cold-after-commit',0,true,content]]);
    scenario('process exit at delivery-to-ack seam',null,[['die-before-ack',77,true,content],['normal',0,true,content]]);
    scenario('native refusal',null,[['decline-ack',2,true,content],['normal',0,true,content]]);
    scenario('conflicting prior bytes','Different previously delivered line.',[['normal',2,false,'Different previously delivered line.']]);
    scenario('invalid preview',null,[['bad-digest',2,false,null],['bad-preview-key',2,false,null]]);
    console.log(JSON.stringify({production_scope:'verbatim host sink function; native process replaced with test double',source_sha256:hash(fs.readFileSync(sourcePath)),node:process.version,results},null,2));
  } finally {fs.rmSync(top,{recursive:true,force:true});}
}

'use strict';
// Process-level controls against actual Linux advisory locks. These tests
// never launch the cognitive runtime or alter the original physical world.
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {acquireTowerGuard,childStdio}=require('./tower_host_guard');

const linux=process.platform==='linux';
const moduleFile=path.join(__dirname,'tower_host_guard.js');

function fixture(t){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'minimus-guard-test-'));
 t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
 const db=path.join(root,'brain.sqlite3'),world=path.join(root,'world.json');
 fs.writeFileSync(db,'brain',{mode:0o600});
 fs.writeFileSync(world,'world',{mode:0o600});
 return {root,db,world};
}

function probe(db,world){
 const code=String.raw`const {acquireTowerGuard}=require(process.argv[1]);
try{
 const guard=acquireTowerGuard(process.argv[2],process.argv[3]);
 guard.release();
 process.stdout.write('acquired');
}catch(e){process.stderr.write(e.message);process.exitCode=9;}`;
 return spawnSync(process.execPath,['-e',code,moduleFile,db,world],{
  encoding:'utf8',timeout:10000
 });
}

function expectAvailable(db,world){
 const p=probe(db,world);
 assert.equal(p.status,0,p.stderr);
 assert.equal(p.stdout,'acquired');
}

function expectBusy(db,world){
 const p=probe(db,world);
 assert.equal(p.status,9,p.stderr);
 assert.match(p.stderr,/already active/);
}

async function line(child){
 let output='';
 return await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{cleanup();reject(Error('Child did not send readiness'));},10000);
  function cleanup(){
   clearTimeout(timer);
   child.stdout.off('data',onData);
   child.off('exit',onExit);
   child.off('error',onError);
  }
  function onData(chunk){
   output+=chunk.toString();
   if(output.includes('\n')){cleanup();resolve(output.trim());}
  }
  function onExit(code,signal){cleanup();reject(Error('Child exited '+code+' '+signal));}
  function onError(error){cleanup();reject(error);}
  child.stdout.on('data',onData);
  child.once('exit',onExit);
  child.once('error',onError);
 });
}

test('exclusive brain/world pair and idempotent release', {skip:!linux},t=>{
 const {db,world}=fixture(t);
 const guard=acquireTowerGuard(db,world);
 try{
  assert.equal(guard.descriptors.length,2);
  assert.ok(Object.isFrozen(guard.descriptors));
  expectBusy(db,world);
  assert.throws(()=>acquireTowerGuard(db,world),/already active/);
  assert.ok(fs.existsSync(db+'.tower-host.lock'));
 }finally{guard.release();}
 assert.doesNotThrow(()=>guard.release());
 assert.equal(fs.existsSync(db+'.tower-host.lock'),false);
 assert.ok(fs.existsSync(db+'.tower-host.guard'));
 assert.ok(fs.existsSync(world+'.tower-host.guard'));
 expectAvailable(db,world);
});

test('overlapping physical world cannot be driven by a second cartridge', {skip:!linux},t=>{
 const {root,db,world}=fixture(t);
 const db2=path.join(root,'brain2.sqlite3'),world2=path.join(root,'world2.json');
 fs.writeFileSync(db2,'brain2',{mode:0o600});
 fs.writeFileSync(world2,'world2',{mode:0o600});
 const guard=acquireTowerGuard(db,world);
 try{
  expectBusy(db2,world);
  expectBusy(db,world2);
  expectAvailable(db2,world2);
 }finally{guard.release();}
 expectAvailable(db2,world);
 expectAvailable(db,world2);
});

test('PID-less foreign legacy locks are not removed or adopted', {skip:!linux},t=>{
 const {db,world}=fixture(t);
 const marker=db+'.tower-host.lock';
 fs.writeFileSync(marker,'',{mode:0o600});
 assert.throws(()=>acquireTowerGuard(db,world),/Unowned legacy host lock/);
 assert.equal(fs.readFileSync(marker,'utf8'),'');
 fs.writeFileSync(marker,'not a MINIMUS guard\n');
 assert.throws(()=>acquireTowerGuard(db,world),/Unowned legacy host lock/);
 assert.equal(fs.readFileSync(marker,'utf8'),'not a MINIMUS guard\n');
 fs.unlinkSync(marker);
 expectAvailable(db,world);
});

test('symlink and hardlink substitutions are refused without changing their targets', {skip:!linux},t=>{
 const {root,db,world}=fixture(t);
 const target=path.join(root,'untouched');
 fs.writeFileSync(target,'untouched',{mode:0o600});
 const guardFile=db+'.tower-host.guard';
 fs.symlinkSync(target,guardFile);
 assert.throws(()=>acquireTowerGuard(db,world));
 assert.equal(fs.readFileSync(target,'utf8'),'untouched');
 fs.unlinkSync(guardFile);
 fs.linkSync(target,guardFile);
 assert.throws(()=>acquireTowerGuard(db,world),/Unsafe/);
 assert.equal(fs.readFileSync(target,'utf8'),'untouched');
 fs.unlinkSync(guardFile);
 const marker=db+'.tower-host.lock';
 fs.symlinkSync(target,marker);
 assert.throws(()=>acquireTowerGuard(db,world),/Unowned/);
 assert.equal(fs.readFileSync(target,'utf8'),'untouched');
 fs.unlinkSync(marker);
 expectAvailable(db,world);
});

test('unsafe writable and nonempty permanent lock files fail closed', {skip:!linux},t=>{
 const {db,world}=fixture(t);
 const guard=db+'.tower-host.guard';
 fs.writeFileSync(guard,'',{mode:0o600});
 fs.chmodSync(guard,0o666);
 assert.throws(()=>acquireTowerGuard(db,world),/Unsafe/);
 fs.chmodSync(guard,0o600);
 fs.writeFileSync(guard,'not empty');
 assert.throws(()=>acquireTowerGuard(db,world),/Nonempty/);
 fs.writeFileSync(guard,'');
 expectAvailable(db,world);
});

test('genuine host SIGKILL is recoverable without deleting the permanent guard', {skip:!linux},async t=>{
 const {db,world}=fixture(t);
 const code=String.raw`const {acquireTowerGuard}=require(process.argv[1]);
const g=acquireTowerGuard(process.argv[2],process.argv[3]);
process.stdout.write('ready\n');
setInterval(()=>{},1000);`;
 const child=spawn(process.execPath,['-e',code,moduleFile,db,world],{stdio:['ignore','pipe','pipe']});
 t.after(()=>{if(child.exitCode===null&&child.signalCode===null)child.kill('SIGKILL');});
 assert.equal(await line(child),'ready');
 const old=fs.statSync(db+'.tower-host.guard',{bigint:true});
 expectBusy(db,world);
 const exited=once(child,'exit');
 child.kill('SIGKILL');
 await exited;
 assert.ok(fs.existsSync(db+'.tower-host.lock'));
 expectAvailable(db,world);
 const current=fs.statSync(db+'.tower-host.guard',{bigint:true});
 assert.equal(current.ino,old.ino);
 assert.equal(current.dev,old.dev);
 assert.equal(fs.existsSync(db+'.tower-host.lock'),false);
});

test('inheriting an active native child prevents premature crash recovery', {skip:!linux},async t=>{
 const {db,world}=fixture(t);
 // The parent starts a long-running stand-in child, passing the same guard
 // descriptors as production spawnSync. After parent SIGKILL the child is
 // still an owner of the same kernel open-file-description locks.
 const code=String.raw`const {spawn}=require('node:child_process');
const {acquireTowerGuard,childStdio}=require(process.argv[1]);
const guard=acquireTowerGuard(process.argv[2],process.argv[3]);
const child=spawn(process.execPath,['-e','setTimeout(()=>{},30000)'],{stdio:childStdio(guard.descriptors)});
child.once('spawn',()=>process.stdout.write(String(child.pid)+'\n'));
setInterval(()=>{},1000);`;
 const parent=spawn(process.execPath,['-e',code,moduleFile,db,world],{stdio:['ignore','pipe','pipe']});
 let childPid;
 t.after(()=>{
  if(parent.exitCode===null&&parent.signalCode===null)parent.kill('SIGKILL');
  if(childPid)try{process.kill(childPid,'SIGKILL');}catch(error){if(error.code!=='ESRCH')throw error;}
 });
 childPid=Number(await line(parent));
 assert.ok(Number.isSafeInteger(childPid)&&childPid>0);
 expectBusy(db,world);
 const exited=once(parent,'exit');
 parent.kill('SIGKILL');
 await exited;
 expectBusy(db,world);
 process.kill(childPid,'SIGKILL');
 childPid=undefined;
 // The OS may still be finishing child teardown. Bounded probe, not a
 // timeout-based lock deletion: the kernel alone decides when it is free.
 let acquired=false;
 for(let i=0;i<100;i++){
  const p=probe(db,world);
  if(p.status===0){acquired=true;break;}
  assert.equal(p.status,9,p.stderr);
  assert.match(p.stderr,/already active/);
  await new Promise(resolve=>setTimeout(resolve,20));
 }
 assert.ok(acquired,'all inherited descriptors should eventually close');
});

test('child stdio inherits guard descriptors without replacing standard streams',()=>{
 assert.deepEqual(childStdio(),['pipe','pipe','pipe']);
 assert.deepEqual(childStdio([6,9]),['pipe','pipe','pipe',6,9]);
 for(const bad of [null,{},[NaN],[-1],['3'],[3.5]])assert.throws(()=>childStdio(bad));
});

test('interrupted atomic marker publication recovers only its own stage link', {skip:!linux},t=>{
 const {db,world}=fixture(t);
 const guard=acquireTowerGuard(db,world);
 const marker=db+'.tower-host.lock';
 const bytes=fs.readFileSync(marker);
 guard.release();
 const stage=marker+'.'+'f'.repeat(32)+'.stage';
 fs.writeFileSync(stage,bytes,{mode:0o600});
 fs.linkSync(stage,marker);
 assert.equal(fs.statSync(marker).nlink,2);
 expectAvailable(db,world);
 assert.equal(fs.existsSync(stage),false);
 assert.equal(fs.existsSync(marker),false);
 // An extra link with no recognized staging identity remains untouched.
 fs.writeFileSync(marker,bytes,{mode:0o600});
 const unknown=marker+'.foreign';
 fs.linkSync(marker,unknown);
 assert.throws(()=>acquireTowerGuard(db,world),/Unowned additional/);
 assert.equal(fs.statSync(marker).nlink,2);
 assert.deepEqual(fs.readFileSync(unknown),bytes);
 fs.unlinkSync(unknown);
 expectAvailable(db,world);
});

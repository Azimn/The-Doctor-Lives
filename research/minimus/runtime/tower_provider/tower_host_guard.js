'use strict';
// The host guard protects a physical-world/native-cartridge pair. It is
// purely a process-lifetime lease, never a cognitive clock or state store.
// Linux flock attaches to an open file description and is released by the
// kernel after the last inheriting process closes it, including SIGKILL.
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {randomBytes}=require('node:crypto');

const FLOCK='/usr/bin/flock';
const FORMAT='minimus-tower-host-guard-v1';
const O=fs.constants;

function statOrNull(file){
 try{return fs.lstatSync(file,{bigint:true});}
 catch(error){if(error.code==='ENOENT')return null;throw error;}
}

function sameInode(a,b){
 return !!a&&!!b&&a.dev===b.dev&&a.ino===b.ino;
}

function privateFile(s){
 return !!s&&s.isFile()&&(s.mode&0o077n)===0n&&
  (typeof process.getuid!=='function'||s.uid===BigInt(process.getuid()));
}

function privateRegular(s){
 return privateFile(s)&&s.nlink===1n;
}

function checkIdentity(file,fd){
 const st=fs.fstatSync(fd,{bigint:true});
 if(!privateRegular(st)||!sameInode(st,statOrNull(file)))
  throw Error('Unsafe or replaced host guard: '+file);
 return st;
}

function closeQuiet(fd){
 try{fs.closeSync(fd);}catch(error){if(error.code!=='EBADF')throw error;}
}

function acquireKernel(file){
 const fd=fs.openSync(file,O.O_RDWR|O.O_CREAT|O.O_NOFOLLOW|O.O_NONBLOCK,0o600);
 try{
  const st=checkIdentity(file,fd);
  if(st.size!==0n)throw Error('Nonempty permanent host guard: '+file);
  const lock=spawnSync(FLOCK,['--nonblock','--exclusive','3'],{
   stdio:['ignore','pipe','pipe',fd],
   encoding:'utf8',
   timeout:5000,
   env:{PATH:'/usr/bin:/bin'}
  });
  if(lock.error||lock.status!==0){
   if(lock.status===1)throw Error('Tower host is already active: '+file);
   throw Error('Kernel host guard unavailable: '+String(lock.error||lock.stderr));
  }
  checkIdentity(file,fd);
  return {file,fd,st};
 }catch(error){
  closeQuiet(fd);
  throw error;
 }
}

function markerBytes(guard){
 return Buffer.from(JSON.stringify({format:FORMAT,device:String(guard.st.dev),
  inode:String(guard.st.ino)})+'\n','utf8');
}

function recoverPublishedStage(file,actual){
 // If death occurs immediately after link(), the fully written marker has
 // exactly two names. Recover only the one staging name with our format
 // and inode. An arbitrary additional hardlink is not ours to delete.
 const dir=path.dirname(file),prefix=path.basename(file)+'.';
 const candidates=[];
 for(const entry of fs.readdirSync(dir)){
  if(!entry.startsWith(prefix)||!/^[a-f0-9]{32}\.stage$/.test(entry.slice(prefix.length)))continue;
  const candidate=path.join(dir,entry),st=statOrNull(candidate);
  if(sameInode(actual,st)&&privateFile(st))candidates.push(candidate);
 }
 if(candidates.length!==1)throw Error('Unowned additional marker link requires explicit recovery');
 const stage=candidates[0];
 if(!sameInode(actual,statOrNull(stage))||!sameInode(actual,statOrNull(file)))
  throw Error('Published marker identity changed during recovery');
 fs.unlinkSync(stage);
}

function readOwnedMarker(file,expected){
 const before=statOrNull(file);
 if(!before)return null;
 const refuse=()=>Error('Unowned legacy host lock requires explicit operator recovery: '+file);
 if(!privateFile(before)||![1n,2n].includes(before.nlink)||before.size!==BigInt(expected.length))
  throw refuse();
 const fd=fs.openSync(file,O.O_RDONLY|O.O_NOFOLLOW|O.O_NONBLOCK);
 try{
  const actual=fs.fstatSync(fd,{bigint:true});
  if(!privateFile(actual)||!sameInode(before,actual)||!sameInode(actual,statOrNull(file))||
     !fs.readFileSync(fd).equals(expected))throw refuse();
  if(actual.nlink===2n)recoverPublishedStage(file,actual);
  return checkIdentity(file,fd);
 }finally{closeQuiet(fd);}
}

function unlinkOwned(file,st){
 const now=statOrNull(file);
 if(!sameInode(now,st)||!privateRegular(now))
  throw Error('Host lock identity changed; refusing to unlink: '+file);
 fs.unlinkSync(file);
}

function publishMarker(file,bytes){
 // The complete marker is linked atomically. An interrupted marker writer
 // cannot leave an empty lock that looks like an old active host's lock.
 const temporary=file+'.'+randomBytes(16).toString('hex')+'.stage';
 let fd,linked=false,st;
 try{
  fd=fs.openSync(temporary,O.O_CREAT|O.O_EXCL|O.O_WRONLY|O.O_NOFOLLOW,0o600);
  fs.writeFileSync(fd,bytes);
  fs.fsyncSync(fd);
  st=fs.fstatSync(fd,{bigint:true});
  closeQuiet(fd);
  fd=undefined;
  fs.linkSync(temporary,file);
  linked=true;
  fs.unlinkSync(temporary);
  if(!privateRegular(statOrNull(file))||!sameInode(st,statOrNull(file)))
   throw Error('Published host lock changed');
  return st;
 }catch(error){
  if(fd!==undefined)closeQuiet(fd);
  const stage=statOrNull(temporary);
  if(stage&&(!st||sameInode(stage,st)))fs.unlinkSync(temporary);
  // If publication succeeded, leave the authenticated marker in place.
  // The next kernel-guard owner can recover it safely.
  if(linked)throw Error('Host marker published but setup did not finish: '+error.message);
  throw error;
 }
}

function compatibilityMarker(db,dbGuard){
 const file=db+'.tower-host.lock',bytes=markerBytes(dbGuard);
 const stale=readOwnedMarker(file,bytes);
 if(stale)unlinkOwned(file,stale);
 return {file,st:publishMarker(file,bytes)};
}

function legacyGuard(file){
 const fd=fs.openSync(file,O.O_CREAT|O.O_EXCL|O.O_RDWR,0o600);
 try{return {file,fd,st:checkIdentity(file,fd)};}
 catch(error){closeQuiet(fd);throw error;}
}

function acquireTowerGuard(db,world){
 const canonicalDb=fs.realpathSync(db);
 const canonicalWorld=fs.realpathSync(world);
 if(canonicalDb===canonicalWorld)throw Error('Brain and world must be distinct files');
 const guards=[];
 let marker=null,released=false;
 const linux=process.platform==='linux';
 try{
  if(linux){
   // Sort guard paths so overlapping resource pairs cannot invert lock order.
   const files=[canonicalDb+'.tower-host.guard',canonicalWorld+'.tower-host.guard'].sort();
   for(const file of files)guards.push(acquireKernel(file));
   const dbGuard=guards.find(g=>g.file===canonicalDb+'.tower-host.guard');
   marker=compatibilityMarker(canonicalDb,dbGuard);
  }else{
   // Preserve the explicit-recovery behavior on platforms without flock.
   // Never infer that a surviving PID-less lock is abandoned.
   for(const file of [canonicalDb+'.tower-host.lock',canonicalWorld+'.tower-host.lock'].sort())
    guards.push(legacyGuard(file));
  }
 }catch(error){
  for(const guard of guards.reverse()){
   try{if(!linux)unlinkOwned(guard.file,guard.st);}finally{closeQuiet(guard.fd);}
  }
  throw error;
 }
 const descriptors=Object.freeze(guards.map(g=>g.fd));
 return Object.freeze({
  descriptors,
  release(){
   if(released)return;
   released=true;
   let failure=null;
   try{if(marker)unlinkOwned(marker.file,marker.st);}
   catch(error){failure=error;}
   for(const guard of [...guards].reverse()){
    try{if(!linux)unlinkOwned(guard.file,guard.st);}
    catch(error){failure||=error;}
    finally{try{closeQuiet(guard.fd);}catch(error){failure||=error;}}
   }
   if(failure)throw failure;
  }
 });
}

function childStdio(descriptors=[]){
 if(!Array.isArray(descriptors)||descriptors.some(fd=>!Number.isInteger(fd)||fd<0))
  throw Error('Invalid inherited host guards');
 return ['pipe','pipe','pipe',...descriptors];
}

module.exports={acquireTowerGuard,childStdio};

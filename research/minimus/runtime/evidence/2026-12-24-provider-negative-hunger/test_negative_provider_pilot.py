"""Native matched controlled fixture with verified ORIGINAL provider observations.
Synthetic provider-shaped actor questions and constrained offer, not authentic visitor questions or natural motor selection."""
import argparse, contextlib, hashlib, hmac, json, os, pathlib, shutil, sqlite3, subprocess, sys
from dataclasses import asdict
from test_rt_n01 import envelope
from test_rt_n06 import frozen_copy, table
HERE=pathlib.Path(__file__).resolve().parent
KEY='33'*32
p=argparse.ArgumentParser()
for k in ('root','tower','before','after','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
a=p.parse_args()
for k,v in vars(a).items():setattr(a,k,v.resolve())
sys.path.insert(0,str(a.root))
from doctor_lives.small_tower import initialize_tower, SmallTowerSource
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.neural import ACTIONS
a.out.mkdir()
epoch='minimus-autonomous-life'
world=a.out/'world.json'
SmallTowerSource(a.tower,world).initialize(epoch)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(exe,*args,code=0):
 env=dict(os.environ,PATH='/nonexistent')
 q=subprocess.run([str(exe),*map(str,args)],env=env,capture_output=True,timeout=60)
 assert q.returncode==code,(args,q.returncode,q.stderr.decode(errors='replace'))
 return json.loads(q.stdout) if not code else None
initial=a.out/'initial.sqlite3'
shutil.copyfile(os.environ['MINIMUS_SYNTHETIC_INITIAL'],initial)
# Manipulate disposable physical starting conditions only. The checked-in
# world generates narrative, revision and receipts; no authored observation.
js="""const path=require('node:path'),root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store')),H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
if(s.activity)throw Error('busy');
s.location='laboratory';s.needs.energy=+process.argv[3];s.needs.hunger=+process.argv[4];
s.people.visitor_01.present=true;s.people.visitor_01.room='laboratory';S.save(file,s);"""
sign_js="""const {TowerReadProvider}=require(process.argv[1]+'/tower_read_provider.js');
const {signReceipt}=require(process.argv[1]+'/tower_sign_receipt.js');
const fs=require('node:fs'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const p=new TowerReadProvider(v.root,v.world,v.epoch);
console.log(JSON.stringify(signReceipt(p,v.receipt,v.state,v.digest,Buffer.from(v.key,'hex'))));"""
def token(domain,*fields):return hmac.new(bytes.fromhex(KEY),'\n'.join((domain,'pretorius',*map(str,fields))).encode(),hashlib.sha256).hexdigest()
rows=[]
cases=[('low',75,0,'Are you hungry?'),('boundary',75,20,'Are you hungry?'),('uncertain',75,20.01,'Are you hungry?'),('mid',75,39.99,'Do you need food?'),('hungry',75,40,'Are you hungry?'),('urgent',12,75,'Do you need food?'),('fatigue',12,18,'Are you tired?'),('other',75,18,'Is the flask sealed?')]
for name,energy,hunger,question in cases:
 w=a.out/(name+'.world.json');shutil.copyfile(world,w)
 # The original store saves a paired archive. Create independent source
 # via initialization instead of copying a potentially detached save.
 w.unlink()
 SmallTowerSource(a.tower,w).initialize(epoch)
 subprocess.run(['node','-e',js,str(a.tower),str(w),str(energy),str(hunger)],check=True)
 provider=SmallTowerSource(a.tower,w);snap=provider.snapshot(); receipt=provider.observe()
 assert provider.verify_receipt(receipt)
 assert 'I see Rosa Brandl here with me.' in receipt.first_person,receipt
 for arm,exe in [('baseline',a.before),('candidate',a.after)]:
  out=a.out/(name+'-'+arm);out.mkdir();db=out/'db.sqlite3';shutil.copyfile(initial,db)
  def native(*args,**kw):return call(exe,*args,**kw)
  def file(name,text):p=out/name;p.write_text(text);return p
  def state():
   s=native('certified-quiet-inspect',db)
   return s,native('certified-fingerprint',db)['state_sha256']
  def social(seq,actor,body):
   s,fp=state();tick=s['waking_tick']+1;tag='L'+str(seq)+'-'+hashlib.sha256(body.encode()).hexdigest()[:32]
   text='I heard '+actor+' say, “'+body+'”'; vector=json.dumps([.2,0,.5,0,0,0,0,0,0,0,0,0],separators=(',',':'))
   sig=token('MINIMUS:AS004:tower-social:v1',epoch,'observation',tag,tick,s['state_revision'],s['checkpoint_sha256'],fp,'',actor,vector,text)
   args=('certified-tower-social',db,epoch,'observation',tag,tick,'',file('text-'+str(seq),text),file('token-'+str(seq),sig),actor,file('vector-'+str(seq),vector))
   got=native(*args);old=sha(db);native(*args,code=2);assert sha(db)==old
   return got
  def intent(event):
   x=table(db,'SELECT value FROM meta WHERE key=?',('expression:event-intent:'+event,))
   return json.loads(x[0][0]) if x else None
  henry=social(14,'Henry Frankenstein','Is the flask sealed?');rosa=social(15,'Rosa Brandl',question)
  ar,ah=intent(rosa['event_id']),intent(henry['event_id'])
  if True:
   for obj,original,body in [(ar,rosa,question),(ah,henry,'Is the flask sealed?')]:
    assert obj and obj['memory_id']==original['memory_id'] and obj['actor'] in ('Rosa Brandl','Henry Frankenstein')
    raw=table(db,'SELECT text FROM memories WHERE id=?',(obj['memory_id'],))[0][0].encode()
    assert hashlib.sha256(raw).hexdigest()==obj['content_sha256']
    span=obj['question_spans'][0]
    assert span['flags']==1 and raw[span['offset']:span['offset']+span['length']].decode()==body
  eligible=bool(ar and ar['intent']=='consider_reply')
  s,fp=state()
  q=subprocess.run(['node','-e',sign_js,str(HERE/'tower_provider')],input=json.dumps(dict(root=str(a.tower),world=str(w),epoch=epoch,receipt=asdict(receipt),state=s,digest=fp,key=KEY)),capture_output=True,text=True,check=True)
  signed=json.loads(q.stdout);assert signed['text']==receipt.first_person
  obs=native('certified-tower-sense',db,epoch,'observation',signed['event'],signed['tick'],'',file('observation',signed['text']),file('observation-token',signed['token']))
  s,fp=state()
  # Explicit controlled single-offer seam as in original test_tower_two_speaker.
  offer=next(o for o in snap['offers'] if o['key']=='converse')
  assert offer['text']=='I could speak with Rosa Brandl.'
  packet=json.dumps([dict(key='converse',text=offer['text'],tendency='approach',regulatory=0)],separators=(',',':'))
  sig=token('MINIMUS:AS004:tower-situated:v1',epoch,'observation',snap['revision'],s['waking_tick'],s['state_revision'],s['checkpoint_sha256'],fp,packet)
  result=native('certified-tower-situated',db,epoch,'observation',snap['revision'],file('offers',packet),file('offers-token',sig))
  assert result['selected_action']=='converse'
  policy=result['policy_id'];preview=native('certified-tower-expression-preview',db,epoch,policy)
  assert preview['state']=='prepared' and intent(rosa['event_id'])==ar and intent(henry['event_id'])==ah
  text=preview['content'];assert hashlib.sha256(text.encode()).hexdigest()==preview['digest']
  unc='I heard your question, but I cannot give you a reliable answer.'
  expected='Yes, I am tired.' if name=='fatigue' else 'Yes, I am hungry.' if name in ('hungry','urgent') else 'No, I am not hungry.' if name in ('low','boundary') and arm=='candidate' else unc
  if eligible:assert text==expected,(name,arm,text,expected,receipt.first_person)
  else:assert not text.startswith(('Yes,','No,')),(name,arm,text,ar)
  sink=out/'transcript.txt'
  with sink.open('xb') as f:f.write(text.encode());f.flush();os.fsync(f.fileno())
  sig=hmac.new(bytes.fromhex(KEY),'\n'.join(('MINIMUS:tower-written-sink:v1',epoch,policy,preview['key'],preview['digest'],'local-written-transcript')).encode(),hashlib.sha256).hexdigest()
  old=sha(db);native('certified-tower-expression-ack',db,epoch,policy,file('forged','0'*64),code=2);assert sha(db)==old
  args=('certified-tower-expression-ack',db,epoch,policy,file('ack',sig))
  got=native(*args);assert got['acknowledged'] and not got['replayed']
  old=sha(db);replayed=native(*args);assert replayed['replayed'] and replayed['memory_id']==got['memory_id'] and sha(db)==old
  assert intent(henry['event_id'])==ah
  final=intent(rosa['event_id'])
  if eligible:assert final['status']=='responded' and final['reply_memory_id']==got['memory_id']
  else:assert final==ar
  assert len(table(db,'SELECT id FROM memories WHERE source=?',('local-emission:'+preview['key'],)))==1
  rows.append(dict(case=name,arm=arm,energy=energy,hunger=hunger,provider_observation=signed['text'],provider_revision=snap['revision'],provider_offer=offer,question=question,eligible=eligible,rosa_initial=ar,preview=preview,ack=got,rosa_final=final,henry_intact=True,replayed=True,observation=obs['memory_id']))
print(json.dumps(rows,indent=2))

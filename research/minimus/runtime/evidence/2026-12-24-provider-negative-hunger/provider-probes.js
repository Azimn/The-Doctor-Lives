'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const [base,candidate,out]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
function cli(root,file,req){const r=cp.spawnSync(process.execPath,[path.join(root,'src/doctor_world_cli.js'),file],{input:JSON.stringify(req),encoding:'utf8'});assert.equal(r.status,0,r.stderr);return JSON.parse(r.stdout);}
function state(root,file){const S=require(root+'/src/store'),H=require(root+'/src/history');return S.load(file,H.externalIdentity(root+'/identity.json'),H.readCanon(root+'/canon/Pretorius_v12_450_Events_Complete.jsonl'));}
function save(root,file,s){require(root+'/src/store').save(file,s);}
function strip(s){return {...s,narrative:s.narrative.filter(x=>x!=='I am not hungry.')};}
const rows=[];
for(const room of ['laboratory','kitchen','bedchamber','garden','library'])for(const hunger of [0,19.99,20,20.01,39.99,40,69.99,70,100]){
 const file=path.join(out,room+'-'+hunger+'.json');cli(base,file,{op:'init',epoch:'negative_hunger_fixture'});
 const s=state(base,file);s.location=room;s.needs.hunger=hunger;s.needs.energy=15;s.people.visitor_01.present=true;s.people.visitor_01.room=room;save(base,file,s);
 const a=cli(base,file,{op:'observe'}),b=cli(candidate,file,{op:'observe'});
 assert.deepEqual(a,strip(b));assert.equal(b.narrative.includes('I am not hungry.'),hunger<=20);
 const cap=lines=>{let t='';for(const l of lines){let n=t?t+' '+l:l;if([...n].length>500)break;t=n;}return t;};
 rows.push({room,hunger,base:a,candidate:b,boundedA:cap(a.narrative),boundedB:cap(b.narrative)});
}
for(const root of [base,candidate]){
 const file=path.join(out,path.basename(root)+'-meal.json');let snap=cli(root,file,{op:'init',epoch:'meal_fixture'});
 for(const [id,choice] of [['move1','move_library'],['move2','move_kitchen']]){cli(root,file,{op:'pulse',request:{id,revision:snap.revision,choice,policyRef:'test-'+id,steps:1000}});snap=cli(root,file,{op:'observe'});}
 let s=state(root,file);s.needs.hunger=50;save(root,file,s);
 snap=cli(root,file,{op:'observe'});assert(snap.offers.some(o=>o.key==='eat'));assert(snap.narrative.includes('I could do with something to eat.'));
 const req={id:'meal-1',revision:snap.revision,choice:'eat',policyRef:'test-meal',steps:1000};
 const before=state(root,file).stores.food;
 const result=cli(root,file,{op:'pulse',request:req});
 const after=cli(root,file,{op:'observe'});s=state(root,file);
 assert.equal(s.stores.food,before-1);assert(s.needs.hunger<=20);
 assert(after.events.some(e=>e.operation==='eat'&&e.policyRef==='test-meal'));
 assert.equal(after.narrative.includes('I am not hungry.'),root===candidate);
 assert(cli(root,file,{op:'pulse',request:req}).replayed);assert.equal(state(root,file).stores.food,before-1);
 rows.push({arm:path.basename(root),before:snap,after,result,hunger:s.needs.hunger,foodConsumed:1,replay:true});
}
console.log(JSON.stringify(rows,null,2));

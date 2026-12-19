'use strict';
const path=require('node:path');
const root=path.resolve(process.argv[2]);
const {initialState}=require(path.join(root,'src/world'));
const {readCanon,externalIdentity}=require(path.join(root,'src/history'));
const port=require(path.join(root,'src/doctor_world_port'));
const identity=externalIdentity(path.join(root,'identity.json'));
const archive=readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl'));
const result={};
for(const energy of [29,30,59,60]){
 const s=port.enroll(initialState(identity.sha,archive.sha),'reply-fixture');
 s.needs.energy=energy;
 s.needs.hunger=18;
 const rosa=s.people.visitor_01; rosa.present=true;rosa.room=s.location;
 const o=port.observe(s,0);
 result[energy]={firstPerson:o.narrative.join(' '),offers:o.offers.map(x=>x.key)};
}
console.log(JSON.stringify(result,null,2));

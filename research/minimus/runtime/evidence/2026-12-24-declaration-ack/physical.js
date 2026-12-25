const r=process.cwd(),S=require(r+'/donor/src/store'),H=require(r+'/donor/src/history');
const rows={};
for(const a of ['old','new']){
 const s=S.load(r+'/'+a+'-endurance/world.json',H.externalIdentity(r+'/donor/identity.json'),H.readCanon(r+'/donor/canon/Pretorius_v12_450_Events_Complete.jsonl'));
 rows[a]={needs:s.needs,location:s.location,clock:s.clock,provisions:s.provisions,stock:s.stock,events:s.events.length};
}
console.log(JSON.stringify(rows,null,2));

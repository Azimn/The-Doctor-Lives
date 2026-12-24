const r=process.cwd(),assert=require('node:assert/strict');
const rows={};
for(const x of ['old-founder','new-founder']){
 const base=x==='old-founder'?r+'/donor/original':r+'/donor';
 const S=require(base+'/src/store'),H=require(base+'/src/history');
 const s=S.load(r+'/'+x+'/world.json',H.externalIdentity(base+'/identity.json'),H.readCanon(base+'/canon/Pretorius_v12_450_Events_Complete.jsonl'));
 rows[x]={needs:s.needs,location:s.location,clock:s.clock,provisions:s.provisions,stock:s.stock,events:s.events.length};
}
assert.deepEqual(rows['old-founder'],rows['new-founder']);console.log(JSON.stringify(rows,null,2));

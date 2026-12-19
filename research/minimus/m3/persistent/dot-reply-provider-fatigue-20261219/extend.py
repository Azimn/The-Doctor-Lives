from pathlib import Path
import json,sys
p=Path(sys.argv[1]);o=json.loads(Path(sys.argv[2]).read_text())
s=p.read_text()
def quoted(sql): return "'"+sql.replace("'","''")+"'"
cases=[]
for name,obs,expected in [
 ("provider:29",o['29']['firstPerson'],1),("provider:30",o['30']['firstPerson'],1),
 ("provider:59",o['59']['firstPerson'],1),("provider:60",o['60']['firstPerson'],0),
 ("provider:29 plus explicit contradiction",o['29']['firstPerson']+" I am not tired.",0),
 ("reported severe phrase","Rosa said: I feel worn out and find it hard to concentrate.",0),
 ("hypothetical severe phrase","I feel worn out and find it hard to concentrate only in dreams.",0)]:
 text=quoted(obs)
 sql=f"UPDATE memories SET text={text} WHERE id='obs';UPDATE events SET payload_json=json_object('text',{text}) WHERE id='eo';"
 cases.append(f" grounded_case({json.dumps(name)},{json.dumps(sql)},{expected});")
n=' grounded_case("known current fatigue",NULL,1);'
assert s.count(n)==1;s=s.replace(n,n+'\n'+'\n'.join(cases))
s=s.replace("str(c),'-lsqlite3'","'-I'+sys.argv[0].rsplit('/',1)[0]+'/include',str(c),'-l:libsqlite3.so.0'")
s="import sys\n"+s
p.write_text(s)

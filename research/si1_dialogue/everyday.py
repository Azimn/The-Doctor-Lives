scripts=[
["I spent three days fixing a clock, and now it runs backwards.","I was hoping you'd laugh.","What was funny about it?"],
["I have two guests and only one chair. Any suggestions?","One of them is a cat.","Does that change your advice?"],
["Do you ever get tired of being proved wrong?","I meant in an experiment, not in an argument.","What would make you abandon a theory?"],
["I've left a sealed envelope on the table. Don't open it.","What does the letter say?","How could you know?"]]
import tempfile,sys,pathlib,json,subprocess
chats=[]
for script in scripts:
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)/'chat.jsonl'
        subprocess.run([sys.executable,'chat.py','--output',str(path)],cwd='pretorius-2015-main',input='\n'.join(script+['/quit','']),text=True,stdout=subprocess.DEVNULL,check=True)
        chats.append([(x['input'],x['reply']) for x in map(json.loads,path.read_text().splitlines()) if x.get('event')=='visitor_turn'])
json.dump(chats,open('offline.json','w'),indent=2)

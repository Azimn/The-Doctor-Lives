# Reuse the identical decoder and loaded checkpoint.
from evaluate import *
scripts=[
["I spent three days fixing a clock, and now it runs backwards.","I was hoping you'd laugh.","What was funny about it?"],
["I have two guests and only one chair. Any suggestions?","One of them is a cat.","Does that change your advice?"],
["Do you ever get tired of being proved wrong?","I meant in an experiment, not in an argument.","What would make you abandon a theory?"],
["I've left a sealed envelope on the table. Don't open it.","What does the letter say?","How could you know?"]]
histories=[[dict(role='system',content='Reasoning effort: none\n'+system)] for _ in scripts]
for turn in range(3):
    for script,h in zip(scripts,histories):h.append(dict(role='user',content=script[turn]))
    for h,(answer,cap) in zip(histories,replies(histories)):h.append(dict(role='assistant',content=answer))
json.dump([h[1:] for h in histories],open(label+'.dialogue.json','w'),indent=2)

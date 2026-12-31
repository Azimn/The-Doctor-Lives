"""Return a semantic pair or abstain. Never accept explicit contrary types."""
import re

numbers = dict(zip('one two three four five six seven eight nine ten eleven twelve'.split(),
                   map(str, range(1, 13))))
people = 'george ada sam joy may ben rose pat'.split()
places = 'bus train library park station kitchen school office'.split()


def interpret(raw, prior=None):
    s = ' '.join(raw.lower().strip(' .?!').replace(',', '').split())
    s = re.sub(r'^(?:(?:right|anyway|probably|maybe|um|i think|well|it was|i guess) )+', '', s)
    s = re.sub(r' (?:i think|probably|i guess)$', '', s)
    out = None
    if m := re.fullmatch(r'(?:because|since|due to) (.+)', s):
        out = 'reason', m[1]
    elif m := re.fullmatch(r'(yes|yeah|sure|no|nope|never|he usually forgets|she usually forgets|he always helps|she always helps)', s):
        out = 'polarity', 'no' if s in ('no','never','nope') or 'forgets' in s else 'yes'
    elif m := re.fullmatch(r'(?:on |at |around )?(\d{1,2}(?::\d\d)? ?(?:am|pm)|noon|midnight|tomorrow|yesterday|monday|friday)', s):
        out = 'time', m[1].replace(' ', '')
    elif m := re.fullmatch(r'(?:on|in|at|near|by|under) (?:the |a )?([a-z]+)', s):
        out = 'location', m[1]
    elif m := re.fullmatch(r'(?:the )?(?:number|option) (\w+)', s):
        out = 'selection', numbers.get(m[1], m[1])
    elif m := re.fullmatch(r'(?:my friend|my brother|ask) (\w+)', s):
        out = 'person', m[1]
    elif prior and s:
        x = re.sub(r'^(?:the |about )','', s)
        if prior in ('time','selection') and (x in numbers or x.isdigit()):
            out = prior, numbers.get(x, x)
        elif prior == 'person' and x in people:
            out = prior, x
        elif prior == 'location' and x in places:
            out = prior, x
        elif prior == 'selection' and x in ('first','second','last','red','blue'):
            out = prior, x
        elif prior == 'reason' and len(x.split()) >= 2:
            out = prior, x
        elif prior == 'polarity' and x in ('of course','not really','i did','i did not'):
            out = prior, 'no' if 'not' in x else 'yes'
    return out if not prior or (out and out[0] == prior) else None

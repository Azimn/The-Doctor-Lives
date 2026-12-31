"""Fixed-image controller. Only the returned bytes survive each call."""
import ctypes as C
import re
import pilot
from interpret import interpret, people, places

lib = C.CDLL('./bridge.so')
lib.payload.restype = C.c_size_t
N = lib.payload()
objects = ['umbrella', 'bag', 'coat', 'hat']
sizes = dict(full=32, relation=16, judgment=8, bit=1, none=0)


def idx(seq, x):
    return seq.index(x)+1 if x in seq else 0


class Agent:
    def __init__(self, social='full', pending=True, facts=True):
        self.social, self.p, self.f = social, 5*pending, N*facts
        self.size = self.f+self.p+sizes[social]+int(social == 'full')

    def step(self, image, raw):
        assert len(image) == self.size
        facts = C.create_string_buffer(image[:self.f], N)
        obj, place, tentative, route, helper = image[self.f:self.f+self.p] or bytes(5)
        mem = bytearray(image[self.f+self.p:])
        if self.social == 'full':
            mem[-1] = (mem[-1]+1) % 256
        state = pilot.fresh()
        if obj:
            state['pending'] = [objects[obj-1]]
        s = raw.lower().strip('.?! ')

        def finish(action, text):
            head = bytes([obj, place, tentative, route, helper])[:self.p]
            return facts.raw[:self.f]+head+mem, action, text

        def repair():
            return finish('repair', pilot.render(('repair','-')))

        def fact(line):
            out = C.create_string_buffer(256)
            lib.fact(facts, C.create_string_buffer(line.encode()), out)
            return out.value.decode()

        def trust(i, event=0):
            width = sizes[self.social]//8
            j = (i-1)*width
            if width:
                if event:
                    mem[j:j+width] = bytes([event, event, 1, mem[-1]])[:width]
                if not mem[j]: return 0
                scratch = (C.c_ubyte*1)()
                return 1 if lib.last(scratch,i-1,mem[j]) else 2
            if self.social == 'bit':
                buf = (C.c_ubyte*1).from_buffer(mem)
                return 1 if lib.last(buf,i-1,event) else 2
            return event

        if m := re.fullmatch(r'(?:i used to|now i|i) prefer (tea|coffee)', s):
            drink = m[1]
            other = 'coffee' if drink == 'tea' else 'tea'
            if fact('do i like '+other).startswith('Yes'):
                fact('i dislike '+other)
            return finish('prefer/'+drink, fact('i like '+drink))
        if 'favorite drink' in s:
            ds = ['tea','coffee']
            positive = [x for x in ds if fact('do i like '+x).startswith('Yes')]
            past = [x for x in ds if fact('do i dislike '+x).startswith('Yes')]
            if not positive:
                return repair()
            return finish('recall/'+'/'.join(positive+past), 'You prefer '+positive[0]+
                          (', previously '+past[0] if past else '')+'.')
        if m := re.fullmatch(r'(why|source|when|trust) (\w+)', s):
            i = idx(people,m[2])
            if not i:
                return repair()
            field = ['trust','why','source','when'].index(m[1])
            width = sizes[self.social]//8
            v = trust(i) if not field else mem[(i-1)*width+field] if width>field else 0
            label = [['unknown','reliable','unreliable'],['unknown','helps','forgets'],
                     ['unknown','speaker']][field][v] if field<3 else str(v or 'unknown')
            return finish(m[1]+'/'+label, m[2].title()+', '+m[1]+': '+label+'.')
        if m := re.fullmatch(r'(\w+) (usually forgets|always helps)', s):
            i = idx(people,m[1])
            if i:
                event = 2 if 'forgets' in s else 1
                trust(i,event)
                return finish('update/'+str(event), 'I will take that into account.')
        act, x = pilot.parse(s.replace('i lost my ', 'where is my '))
        if act in ('seek','resume'):
            if act == 'seek' and x not in objects:
                return repair()
            plan = pilot.update(state,(act,x),'full')
            if plan[0] == 'seek':
                obj = idx(objects,plan[1])
                place = tentative = route = helper = 0
                return finish('seek/'+plan[1],pilot.render(plan))
        if not obj:
            return repair()
        item = objects[obj-1]
        if not place:
            a = interpret(s.replace('.', ' '),'location')
            if not a or a[1] not in ('bus','train'):
                return repair()
            place = idx(places,a[1])
            tentative = int(any(w in s for w in ('probably','maybe','i think')))
            return finish(f'route/{item}/{a[1]}/{tentative}',f'Which {a[1]} were you on?')
        vehicle = places[place-1]
        if not route:
            parts = s.split('. ',1)
            a = interpret(parts[0],'selection')
            m = re.fullmatch(r"(\w+) said (?:he|she)'d look for it",parts[-1])
            if not (a and a[1].isdigit() and 0<int(a[1])<256 and m and m[1] in people):
                return repair()
            route, helper = int(a[1]), idx(people,m[1])
            return finish(f'ask/{route}/{m[1]}',f'Can you count on {m[1].title()}?')
        a = interpret(s,'polarity')
        if not a:
            return repair()
        judgment = trust(helper, 1 if a[1]=='yes' else 2)
        name = people[helper-1]
        policy = 'contact' if judgment==2 else 'coordinate'
        reply = (f"Contact lost property for {vehicle} {route} about your {item}."
                 if judgment==2 else f"Check with {name.title()} about your {item} on {vehicle} {route}.")
        action = f'{policy}/{name}/{vehicle}/{route}/{item}'
        obj = place = tentative = route = helper = 0
        return finish(action,reply)

"""Bounded native move segmentation. Archive replay measures coverage, not response quality."""
import argparse, collections, ctypes as C, json, pathlib, subprocess, tempfile, zipfile
HERE=pathlib.Path(__file__).resolve().parent
class Move(C.Structure):
    _fields_=[('offset',C.c_size_t),('length',C.c_size_t),('flags',C.c_uint)]

def test(lib,archive=None):
    f=lib.md_segment;f.argtypes=[C.c_char_p,C.c_size_t,C.POINTER(Move)];f.restype=C.c_int
    def parse(raw):
        out=(Move*16)();out[0].offset=9999
        n=f(raw,len(raw),out)
        if n<0:
            assert out[0].offset==9999;return None
        assert n<=16
        at=0;parts=[]
        for m in out[:n]:
            assert m.offset==at and m.length>0 and m.flags&~7==0
            parts.append((raw[at:at+m.length].decode(),m.flags));at+=m.length
        assert at==len(raw) and ''.join(t for t,_ in parts).encode()==raw
        return parts
    cases=[
        ('Good morning. I must repair the clock.',[0,0]),
        ('Dr. Vale arrived. Can you see him?',[0,1]),
        ('I paid 2.50 for the paper. It was worth it.',[0,0]),
        ('She said, "Are you certain?"',[2]),
        ('She said, "Ask him." Then he left.',[2]),
        ("I don't object. What's the difficulty?",[0,1]),
        ("James' coat is here. His gloves are missing.",[0,0]),
        ('I am cold, but would you close the window?',[0,5]),
        ('I have a letter, and could you read it?',[0,5]),
        ('I was invited, but I do not wish to attend.',[0]),
        ('If I were tired, I would rest.',[0]),
        ('My sister is tired. I am not.',[0,0]),
        ('“Do you agree?” he said.',[2]),
        ('I read “a strange account.” Do you know it?',[2,1]),
        ('I heard a voice; then the door shut.',[0,0]),
        ('I saw a café. Have you been there?',[0,1]),
        ('She said "It was sealed." Is the flask empty?',[2,1]),
        ("She said “It was sealed.” Is Edith’s flask empty?",[2,1]),
        ('She said "Is the flask empty?" I do not know.',[2]),
        ('The flask is blue, but is the lid sealed?',[0,5]),
        ('The flask is blue, but is the lid sealed.',[0]),
        ('I hear Rosa Brandl say: “It was sealed.” Have you seen Dr. Vale?',[2,1]),
        ('She said “It was sealed.” Is Dr. Vale here?',[2,1]),
        ('She said “It was sealed.” Have you seen Edith’s flask?',[2,1]),
        ('She said “Is Dr. Vale here?” I do not know.',[2]),
        ('She said “It was sealed.” Have you seen Dr. Vale.',[2]),
        ('She said “It was sealed.” Is 2.50 enough?',[2,1]),
        ('She said “It was sealed.” Where is Edith’s flask?',[2,1]),
        ('She said “It was sealed.” When did it happen?',[2,1]),
        ('She said “It was sealed.” Who saw it last?',[2,1]),
        ('She said “It was sealed.” Whom did you tell?',[2,1]),
        ('She said “It was sealed.” Whose flask is this?',[2,1]),
        ('She said “It was sealed.” Which flask was yours?',[2,1]),
        ('She said “It was sealed.” What’s the difficulty?',[2,1]),
        ("She said 'It was sealed.' Where's the key?",[2,1]),
        ('She asked “Where is the key?” I did not know.',[2]),
        ('She said “It was sealed.” Who saw it remains unclear.',[2]),
        ('She said “It was sealed.” Whose account quoted “Why?”',[2]),
        ('Wait... Are you leaving?!',[0,1]),
        ('I see.  ',[0]),
    ]
    for text,flags in cases:
        got=parse(text.encode());assert got is not None and [v for _,v in got]==flags,(text,got,flags)
    bad=[b'',b'   ',b'a\0b',b'\xff',b'\xc0\x80',b'"unclosed',b'a'*4097,b'Word. '*17,b'hello\x01']
    for raw in bad:assert parse(raw) is None,raw[:80]
    result=dict(structural_cases=len(cases),refusal_controls=len(bad))
    if archive:
        with zipfile.ZipFile(archive) as z:
            paths=[n for n in z.namelist() if n.endswith('ordinary-offline.jsonl') or n.endswith('live.jsonl')]
            groups={}
            for name in paths:
                stats=collections.Counter()
                for line in z.read(name).splitlines():
                    row=json.loads(line);got=parse(row['input'].encode());stats['turns']+=1
                    if got is None:stats['refused']+=1;continue
                    stats['spans']+=len(got);stats['multi']+=len(got)>1
                    stats['questions']+=sum(bool(v&1) for _,v in got)
                    stats['quotes']+=sum(bool(v&2) for _,v in got)
                    stats['repair_multi']+=len(got)>1 and row['trace']['route']=='repair'
                groups[name]=dict(stats)
            result['archive_groups']=groups
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cc',default='gcc');p.add_argument('--archive',type=pathlib.Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as t:
        lib=pathlib.Path(t)/'moves.so';subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(HERE/'dialogue_moves.c'),'-o',str(lib)],check=True)
        print(json.dumps(test(C.CDLL(str(lib)),a.archive),sort_keys=True))

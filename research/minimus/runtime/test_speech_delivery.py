"""EX-N03: independent cold process controls; Python only drives fixtures."""
import hashlib, os, pathlib, sqlite3, subprocess, sys, tempfile

def run(exe):
    exe = str(pathlib.Path(exe).resolve())
    env = dict(os.environ, PATH='/nonexistent')
    checks = 0
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d); db=root/'speech.sqlite3'
        def call(*args, code=0):
            r=subprocess.run([exe,*map(str,args)],capture_output=True,env=env,check=False)
            assert r.returncode==code,(args,r.returncode,r.stderr)
            return r.stdout.decode().splitlines()
        assert call('init',db)==['0']
        for mode in ['normal','bad','lost','crash']:
            key=mode; text='I remember the café 🧪.'; sink=root/key
            assert call('prepare',db,key,text)==['0']
            assert call('inspect',db,key)==['1']
            result=call('deliver',db,key,sink,mode,code=91 if mode=='crash' else 0)
            if mode=='normal':
                assert result==['1']
                assert call('inspect',db,key)==['3','7 11 11 3 3 4']
                assert call('deliver',db,key,sink,'normal')==['3','7 11 11 3 3 4']
            else:
                assert result==([] if mode=='crash' else ['-2'])
                assert call('inspect',db,key)==['2']
                assert call('deliver',db,key,sink,'normal')==['-2']
            assert sink.read_bytes()==text.encode()
            with sqlite3.connect(db) as conn:
                row=conn.execute('SELECT content,content_sha256,state,before_tick,before_neural_tick FROM emissions WHERE delivery_key=?',(key,)).fetchone()
                assert row==(text,hashlib.sha256(text.encode()).hexdigest(),'acknowledged' if mode=='normal' else 'emitting',7,11)
            checks+=1
        # A mutation during the begin transition must roll back before output.
        assert call('prepare',db,'begin-retick','I consider.')==['0']
        with sqlite3.connect(db) as conn:
            conn.execute("""CREATE TRIGGER retick_begin AFTER UPDATE OF state ON emissions
                WHEN NEW.delivery_key='begin-retick' AND NEW.state='emitting'
                BEGIN UPDATE emissions SET before_neural_tick=before_neural_tick+1
                WHERE delivery_key=NEW.delivery_key; END""")
        assert call('deliver',db,'begin-retick',root/'begin-retick','normal')==['-2']
        assert not (root/'begin-retick').exists()
        assert call('inspect',db,'begin-retick')==['1']
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT before_neural_tick FROM emissions WHERE delivery_key='begin-retick'").fetchone()==(11,)
            conn.execute('DROP TRIGGER retick_begin')
        assert call('deliver',db,'begin-retick',root/'begin-retick','normal')==['1']
        assert (root/'begin-retick').read_bytes()==b'I consider.'
        checks+=1
        # A post-update trigger must not commit a corrupted acknowledgement.
        assert call('prepare',db,'ack-retick','I recall.')==['0']
        with sqlite3.connect(db) as conn:
            conn.execute("""CREATE TRIGGER retick_ack AFTER UPDATE OF state ON emissions
                WHEN NEW.delivery_key='ack-retick' AND NEW.state='acknowledged'
                BEGIN UPDATE emissions SET before_neural_tick=before_neural_tick+1
                WHERE delivery_key=NEW.delivery_key; END""")
        assert call('deliver',db,'ack-retick',root/'ack-retick','normal')==['-2']
        assert (root/'ack-retick').read_bytes()==b'I recall.'
        assert call('inspect',db,'ack-retick')==['2']
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT before_neural_tick FROM emissions WHERE delivery_key='ack-retick'").fetchone()==(11,)
            conn.execute('DROP TRIGGER retick_ack')
        assert call('deliver',db,'ack-retick',root/'ack-retick','normal')==['-2']
        checks+=1
        # A changed intent during sink execution must not become acknowledged.
        assert call('prepare',db,'retick','I remember.')==['0']
        assert call('deliver',db,'retick',root/'retick','retick')==['-2']
        assert call('inspect',db,'retick')==['2']
        assert call('deliver',db,'retick',root/'retick','normal')==['-2']
        assert (root/'retick').read_bytes()==b'I remember.'
        checks+=1
        with sqlite3.connect(db) as conn:
            text='Previously acknowledged'; digest=hashlib.sha256(text.encode()).hexdigest()
            conn.execute('INSERT INTO emissions VALUES(?,?,?,?,?,?,?,?,?,?)',('legacy',text,digest,'acknowledged','legacy-sink',1,2,None,None,None))
        assert call('inspect',db,'legacy')==['3','1 2 11 -1 -1 -1']
        assert call('deliver',db,'legacy',root/'never','normal')==['3','1 2 11 -1 -1 -1']
        assert not (root/'never').exists(); checks+=1
        assert call('deliver',db,'absent',root/'never','normal')==['-2']; assert not (root/'never').exists(); checks+=1
        for field,value in [('before_tick',-1),('sink_id','unexpected'),('content','tampered')]:
            key='bad-'+field
            assert call('prepare',db,key,'original')==['0']
            with sqlite3.connect(db) as conn: conn.execute(f'UPDATE emissions SET {field}=? WHERE delivery_key=?',(value,key))
            assert call('inspect',db,key)==['-2']; assert call('deliver',db,key,root/'never','normal')==['-2']; assert not (root/'never').exists(); checks+=1
        with sqlite3.connect(db) as conn:
            assert conn.execute('PRAGMA integrity_check').fetchone()==('ok',)
    print(f'{checks} cold-process scenario groups passed')
if __name__=='__main__': run(sys.argv[1])

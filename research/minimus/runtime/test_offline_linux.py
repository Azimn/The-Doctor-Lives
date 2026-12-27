"""Linux qualification only: deny network syscalls for native commands via seccomp."""
import argparse,ctypes as C,errno,hashlib,json,os,pathlib,socket,subprocess

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',type=pathlib.Path,required=True);p.add_argument('--fixture',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();a.out.mkdir();exe=a.exe.resolve();f=a.fixture.resolve();db=a.out/'offline.sqlite3';pack=f/'start.minp';sha=lambda b:hashlib.sha256(b).hexdigest()
    lib=C.CDLL('libseccomp.so.2');lib.seccomp_init.argtypes=[C.c_uint32];lib.seccomp_init.restype=C.c_void_p;lib.seccomp_syscall_resolve_name.argtypes=[C.c_char_p];lib.seccomp_syscall_resolve_name.restype=C.c_int;lib.seccomp_rule_add.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_uint];lib.seccomp_rule_add.restype=C.c_int;lib.seccomp_load.argtypes=[C.c_void_p];lib.seccomp_load.restype=C.c_int;lib.seccomp_release.argtypes=[C.c_void_p];lib.seccomp_release.restype=None
    deny=('socket','socketpair','connect','accept','accept4','bind','listen','sendto','sendmsg','sendmmsg','recvfrom','recvmsg','recvmmsg','shutdown','getsockopt','setsockopt','getsockname','getpeername','socketcall');numbers={k:lib.seccomp_syscall_resolve_name(k.encode()) for k in deny};applied={k:n for k,n in numbers.items() if n>=0};assert 'socket' in applied
    def filter_network():
        ctx=lib.seccomp_init(0x7fff0000);assert ctx
        for n in applied.values():assert lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,n,0)==0
        assert lib.seccomp_load(ctx)==0;lib.seccomp_release(ctx)
    # Prove that the test constraint is actually in force on a sacrificial child.
    pid=os.fork()
    if pid==0:
        try:
            filter_network()
            try:socket.socket()
            except OSError as e:os._exit(0 if e.errno==errno.EPERM else 3)
            os._exit(4)
        except BaseException:os._exit(5)
    assert os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])==0
    env={**os.environ,'PATH':'/nonexistent'};results=[]
    def call(*args,binary=False):
        q=subprocess.run([str(exe),*map(str,args)],env=env,preexec_fn=filter_network,capture_output=True,timeout=30);assert q.returncode==0,q.stderr;results.append(str(args[0]));return q.stdout if binary else json.loads(q.stdout)
    call('init',db,f/'frozen.sqlite3',pack,sha(pack.read_bytes()));s=call('inspect',db);w,n=s['waking_tick'],s['neural_tick'];call('heartbeat',db,'offline-heartbeat',w);call('advance',db,'offline-replay',n,f/'full.mint');after=call('inspect',db);image=call('export',db,binary=True);assert after['waking_tick']==w+1 and after['neural_tick']==n+24 and sha(image)==sha((f/'legacy-final.minp').read_bytes());report=dict(status='pass',socket_denial_control=True,blocked_syscalls=list(applied),commands=results,final=after,final_envelope_sha256=sha(image),PATH=env['PATH']);(a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
from pathlib import Path
import subprocess, sys, tempfile

root, host, cc = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
prefix = root / 'research/minimus'
s = host.read_text()
parts = s[s.index('/* ABI'):s.index('static int mn_p4_candidate')]
sd = (prefix/'m2/state_digest.h').read_text()
th = (prefix/'runtime/thought_lifecycle.h').read_text()
a=sd.index('static int sd_utf8')
b=th.index('static int rt11_space')
with tempfile.TemporaryDirectory() as tmp:
    dst=Path(tmp)
    (dst/'extract.h').write_text(sd[a:sd.index('\n',a)]+'\n'+th[b:th.index('\n}',b)+2]+'\n'+parts)
    subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','-fno-sanitize-recover=all','-I'+tmp,str(Path(__file__).with_name('probe.c')),str(prefix/'m3/mn_reconstruct.c'),'-lm','-o',str(dst/'probe')],check=True)
    sys.exit(subprocess.run([str(dst/'probe')]).returncode)

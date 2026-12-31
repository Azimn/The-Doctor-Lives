from pathlib import Path
import subprocess,csv
src=Path('donors/repay_min.c').read_text()
src=src.replace('static void day',Path('social.c').read_text()+'\nstatic void day')
src=src.replace('decision[ALWAYS]=1;', '''if(trace)observe(seed>=48611,w->scenario,d,i,truth,e);
        decision[ALWAYS]=1;''')
src=src.replace('Run a,b;', 'Run a,b;memset(loops,0,sizeof loops);')
src=src.replace('    puts("210', '''    for(s=0;s<2;s++)for(c=0;c<7;c++)for(n=0;n<3;n++)for(k=0;k<4;k++){
        Count x=totals[s][c][n][k];
        printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\\n",s,c,n,k,x.n,x.correct,x.loans,
               x.defaults,x.unseen,x.eligible,x.recovered);
    }
    puts("210''')
Path('hook.c').write_text(src)
subprocess.run('gcc -std=c99 -O2 -Wall -Wextra -Werror -pedantic -fsigned-char -Idonors hook.c -o social'.split(),check=True)
subprocess.run(['./social','proof'],check=True)
rows=[list(map(int,x.split(','))) for x in subprocess.check_output(['./social'],text=True).splitlines()[:-1]]
assert len(rows)==168
with open('results/social.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('held scenario mode policy opportunities correct loans defaults unseen eligible recovered'.split())
    w.writerows(rows)
ref={(r[0],r[1]):r for r in (list(map(int,row)) for row in csv.reader(open('donors/expected.csv')))}
results={}
for split,c,m,k,n,h,l,d,u,e,r in rows:
    if not m:
        old=ref[split,c]
        assert n==old[2] and h==old[[3,6,9,6][k]]
    if split:
        results[c,m,k]=h/n*100
        if m==0 or (c in [1,2,3] and k in [1,2]):
            print(c,m,k,round(h/n*100,4),l,d,e,r)
for weights in [[1]*7,[20,10,15,15,20,5,15]]:
    print(weights,[sum(results[c,0,k]*v for c,v in enumerate(weights))/sum(weights) for k in range(4)])

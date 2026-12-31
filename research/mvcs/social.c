/* event hook generated inside the donor's day() after exogenous sampling */
typedef struct {
    unsigned char last[13],orig[50],neutral[50];
    unsigned bad[4][100],eligible[4][100],paid[4][100];
} Loop;
typedef struct {U n,correct,loans,defaults,unseen,eligible,recovered;} Count;
static Loop loops[3];
static Count totals[2][7][3][4];
static void observe(U split,U c,U d,U i,U truth,U event){
    U mode,k;
    for(mode=0;mode<3;mode++){
        Loop *w=&loops[mode];
        U ops[]={1,!bits(w->last,i,1),repay_lend(repay_get(w->orig,i)),
                 repay_lend(repay_get(w->neutral,i))};
        assert(ops[1]==ops[3]);
        for(k=0;k<4;k++){
            Count *a=&totals[split][c][mode][k];
            U forced=mode==2 && d%10==9;
            U lend=ops[k]||forced;
            U e=(mode==0||lend)?event:MISSING;
            a->n++;
            a->correct+=lend==truth;
            a->loans+=lend;
            a->defaults+=lend && e==DEFAULT;
            a->unseen+=lend && e==MISSING;
            if(c==2||c==3){
                if(d%15==0){
                    w->eligible[k][i]=truth&&w->bad[k][i]&&d+14<1095;
                    a->eligible+=w->eligible[k][i];
                    w->bad[k][i]=w->paid[k][i]=0;
                }
                if(e==DEFAULT)w->bad[k][i]=1;
                if(w->eligible[k][i] && w->paid[k][i] && ops[k] && !forced){
                    a->recovered++;
                    w->eligible[k][i]=0;
                }
                if(e==REPAY)w->paid[k][i]=1;
            }
            if(k==1 && e)put(w->last,i,1,e==DEFAULT);
            if(k==2)repay_put(w->orig,i,repay_next[repay_get(w->orig,i)][e]);
            if(k==3 && e)repay_put(w->neutral,i,repay_next[repay_get(w->neutral,i)][e]);
        }
    }
}

/* Independent Affectus and Sensus fallback. No Tower or memory dependencies. */
#include "../m3/weather_sensus.c"
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"failed line %d\n",__LINE__); exit(1); } } while (0)

static void identity(void) {
    const uint32_t original[] = {1,2,3,4}, changed[] = {1,2,3,5};
    double s[2];
    REQUIRE(!m3_similarity(original,4,original,4,&s[0]));
    REQUIRE(!m3_similarity(original,4,changed,4,&s[1]));
    REQUIRE(s[0] == 1. && s[1] == .6);
    REQUIRE(m3_identity(s,2,.75,.1) == 0);
    double reversed[] = {s[1],s[0]};
    REQUIRE(m3_identity(reversed,2,.75,.1) == 1);
    s[0] = s[1];
    REQUIRE(m3_identity(s,2,.5,.1) == -2);
    REQUIRE(m3_identity(NULL,0,.5,.1) == -1);
    puts("{\"identity_checks\":7}");
}

static void conflict(void) {
    uint32_t values[] = {1,2};
    double conf[] = {.75,.75};
    int seen[] = {1,1};
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 2);
    seen[1] = 0;
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 1);
    seen[1] = 1;
    conf[1] = nextafter(.75,0.);
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 1);
    values[1] = values[0];
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 0);
    puts("{\"conflict_checks\":4}");
}

static void rollback(void) {
    Weather w = {0}, before;
    /* The first twist discards the low 31 bits of word zero. Keep the
     * degenerate single-low-word state as a late rollback control. */
    w.rng.mt[0] = 1234;
    w.rng.index = 624;
    for (unsigned i=0; i<8; ++i) w.sens[i]=1.;
    Driver drivers[] = {{0,.5},{1,.5}};
    Receipt receipts[2], saved[2];
    memset(receipts,0xa5,sizeof receipts);
    memcpy(saved,receipts,sizeof receipts);
    memcpy(&before,&w,sizeof w);
    REQUIRE(m3_weather_step(&w,1,drivers,2,receipts) == -1);
    REQUIRE(!memcmp(&w,&before,sizeof w));
    REQUIRE(!memcmp(receipts,saved,sizeof receipts));
    w.rng.mt[0]=UINT32_C(0x80000000);
    memcpy(&before,&w,sizeof w);
    drivers[1].magnitude=NAN;
    REQUIRE(m3_weather_step(&w,1,drivers,2,receipts) == -1);
    REQUIRE(!memcmp(&w,&before,sizeof w));
    REQUIRE(!memcmp(receipts,saved,sizeof receipts));
    drivers[1].magnitude=.5;
    REQUIRE(!m3_weather_step(&w,1,drivers,2,receipts));
    REQUIRE(w.seq==2 && w.tick==1 && w.count==1);
    memcpy(saved,receipts,sizeof receipts);
    drivers[0].magnitude=-.75;
    memcpy(&before,&w,sizeof w);
    REQUIRE(m3_weather_step(&w,1,drivers,2,receipts) == -1);
    REQUIRE(!memcmp(&w,&before,sizeof w));
    REQUIRE(!memcmp(receipts,saved,sizeof receipts));
    puts("{\"atomicity_checks\":11}");
}

static void runner_margin(void) {
    double scores[MAX_CAND] = {0};
    scores[0]=.75;
    scores[MAX_CAND-1]=.875;
    REQUIRE(m3_identity(scores,MAX_CAND,.875,.125)==MAX_CAND-1);
    scores[0]=.875;
    scores[MAX_CAND-1]=.75;
    REQUIRE(m3_identity(scores,MAX_CAND,.875,.125)==0);
    scores[MAX_CAND-1]=nextafter(.75,1.);
    REQUIRE(m3_identity(scores,MAX_CAND,.875,.125)==-2);
    scores[MAX_CAND-1]=NAN;
    REQUIRE(m3_identity(scores,MAX_CAND,.875,.125)==-3);
    puts("{\"margin_checks\":4}");
}

static void habituation(void) {
    Weather w={0};
    w.rng.mt[0]=UINT32_C(0x80000000);
    w.rng.index=624;
    for(unsigned i=0;i<8;i++) w.sens[i]=1.;
    Driver d[]={{0,.5},{0,.5},{1,.5}};
    Receipt r[3];
    REQUIRE(!m3_weather_step(&w,1,d,3,r));
    REQUIRE(r[0].sensitivity==1. && r[1].sensitivity==.9 && r[2].sensitivity==1.);
    REQUIRE(fabs(w.sens[0]-.81)<1e-12 && w.seq==3);
    REQUIRE(!m3_weather_step(&w,2,NULL,0,NULL));
    REQUIRE(fabs(w.sens[0]-.8157)<1e-12 && fabs(w.sens[1]-.903)<1e-12);
    REQUIRE(w.seq==3 && w.count==2 && w.sens[2]==1.);
    puts("{\"habituation_checks\":6}");
}

static void feature_match(void) {
    const uint32_t ids[]={1,2,3,4,5,6,7,8}, unrelated[]={9};
    M3FeatureSet cue={ids,8}, partial={ids,7}, other={unrelated,1};
    M3FeatureSet prior[MAX_CAND];
    unsigned matches=0, ties=0;
    for (int i=0;i<MAX_CAND;i++) prior[i]=other;
    REQUIRE(m3_match_features(cue,prior,MAX_CAND,.875,.125)==-1);
    for (int i=0;i<MAX_CAND;i++) {
        prior[i]=cue;
        for (int j=0;j<MAX_CAND;j++) {
            if (i==j) continue;
            prior[j]=partial;
            REQUIRE(m3_match_features(cue,prior,MAX_CAND,.875,.125)==i);
            matches++;
            prior[j]=cue;
            REQUIRE(m3_match_features(cue,prior,MAX_CAND,.875,.125)==-2);
            ties++;
            prior[j]=other;
        }
        prior[i]=other;
    }
    printf("{\"matches\":%u,\"ambiguous\":%u,\"disjoint_new\":1}\n",matches,ties);
}

static void feature_invalid(void) {
    const uint32_t ids[]={1,2}, duplicate[]={1,1}, reversed[]={2,1}, zero[]={0};
    M3FeatureSet cue={ids,2}, prior[]={cue,cue};
    const M3FeatureSet bad[]={{duplicate,2},{reversed,2},{zero,1},{NULL,1},{ids,MAX_SET+1}};
    unsigned rejected=0;
    for (size_t i=0;i<sizeof bad/sizeof bad[0];i++) {
        prior[1]=bad[i];
        REQUIRE(m3_match_features(cue,prior,2,.75,.1)==-3);
        REQUIRE(m3_match_features(bad[i],NULL,0,.75,.1)==-3);
        rejected+=2;
    }
    REQUIRE(m3_match_features(cue,NULL,0,.75,.1)==-1);
    REQUIRE(m3_match_features(cue,prior,1,.75,.1)==0);
    printf("{\"rejected\":%u,\"valid_controls\":2}\n",rejected);
}

static void eligible_match(void) {
    const uint32_t ids[]={1,2,3,4};
    M3FeatureSet cue={ids,4};
    M3IdentityRow rows[]={
        {"obj1",cue,0},{"obj10",{ids,3},0},{"obj2",cue,0},{"obj3",{ids,3},0}
    };
    unsigned matched=0, ambiguous=0, fresh=0;
    for(unsigned mask=0;mask<16;mask++){
        for(unsigned i=0;i<4;i++) rows[i].eligible=(mask>>i)&1;
        int result=m3_match_eligible(cue,rows,4,.75,.125);
        /* Two exact matches tie. Without either, the partials compete. */
        unsigned contenders=(mask&5)?(mask&5):mask;
        if(!contenders){
            REQUIRE(result==-1);
            fresh++;
        }else if(contenders&(contenders-1)){
            REQUIRE(result==-2);
            ambiguous++;
        }else{
            REQUIRE(result>=0 && result<4 && (1u<<result)==contenders);
            matched++;
        }
    }
    printf("{\"original_rows\":%u,\"ambiguous\":%u,\"new\":%u}\n",matched,ambiguous,fresh);
}

static void identity_rows(void) {
    const uint32_t ids[]={1,2};
    M3FeatureSet cue={ids,2};
    M3IdentityRow rows[]={{"b",cue,1},{"c",{NULL,2},0}};
    REQUIRE(m3_match_eligible(cue,rows,2,.75,.1)==0);
    rows[1].eligible=1;
    REQUIRE(m3_match_eligible(cue,rows,2,.75,.1)==-3);
    rows[1].features=cue;
    rows[1].eligible=2;
    REQUIRE(m3_match_eligible(cue,rows,2,.75,.1)==-3);
    rows[1].eligible=0;
    const char *bad[]={NULL,"","a","b"};
    for(unsigned i=0;i<4;i++){
        rows[1].object_id=bad[i];
        REQUIRE(m3_match_eligible(cue,rows,2,.75,.1)==-3);
    }
    puts("{\"rejected\":6,\"excluded_without_storage\":1}");
}

static void identity_capacity(void) {
    const uint32_t id=1;
    M3FeatureSet cue={&id,1};
    M3IdentityRow rows[MAX_CAND+1];
    char names[MAX_CAND+1][8];
    for(int i=0;i<=MAX_CAND;i++){
        snprintf(names[i],sizeof names[i],"%03d",i);
        rows[i]=(M3IdentityRow){names[i],cue,i==MAX_CAND-1};
    }
    REQUIRE(m3_match_eligible(cue,rows,MAX_CAND,.75,.1)==MAX_CAND-1);
    REQUIRE(m3_match_eligible(cue,rows,MAX_CAND+1,.75,.1)==-3);
    rows[MAX_CAND-1].eligible=0;
    REQUIRE(m3_match_eligible(cue,rows,MAX_CAND,.75,.1)==-1);
    puts("{\"capacity_checks\":3}");
}

static void checked_match(int invalid) {
    const uint32_t ids[]={1,2,3,4};
    M3FeatureSet cue={ids,4};
    M3IdentityRow rows[]={{"a",cue,0},{"b",{ids,3},1},{"c",cue,1}};
    uint32_t values[]={1,2}, stable[]={3,3};
    int seen[]={1,1};
    double conf[]={.75,.75};
    M3AttributeEvidence groups[]={{values,seen,conf,2},{stable,seen,conf,2}};
    M3RowEvidence evidence[]={{NULL,0},{NULL,0},{groups,2}};
    int status=-1;
    if(invalid){
        /* A veto in the first group cannot conceal a corrupt second group. */
        stable[1]=0;
        REQUIRE(m3_match_checked(cue,rows,3,.75,.125,evidence,.75,&status)==-3);
        REQUIRE(status==-1);
        stable[1]=3;
        rows[0].eligible=1;
        REQUIRE(m3_match_checked(cue,rows,3,.75,.125,evidence,.75,&status)==-2);
        REQUIRE(status==-1);
        rows[0].eligible=0;
        REQUIRE(m3_match_checked(cue,rows,3,.75,.125,evidence,.75,&status)==-4);
        REQUIRE(status==2);
        puts("{\"unchanged_outputs\":2,\"retry_veto\":1}");
        return;
    }
    unsigned results[3]={0};
    REQUIRE(m3_match_eligible(cue,rows,3,.75,.125)==2);
    for(unsigned mask=0;mask<32;mask++){
        values[1]=(mask&1)?2:1;
        seen[0]=!!(mask&2);
        seen[1]=!!(mask&4);
        conf[0]=(mask&8)?.75:nextafter(.75,0.);
        conf[1]=(mask&16)?.75:nextafter(.75,0.);
        int expected=mask==31?2:(mask&1)?1:0;
        status=-1;
        int result=m3_match_checked(cue,rows,3,.75,.125,evidence,.75,&status);
        REQUIRE(status==expected && result==(expected==2?-4:2));
        results[status]++;
    }
    printf("{\"clear\":%u,\"uncertain\":%u,\"vetoed\":%u}\n",
           results[0],results[1],results[2]);
}

static void conflict_binding(int invalid) {
    const uint32_t ids[]={1,2,3,4}, values[]={5,6};
    const int seen[]={1,1};
    const double conf[]={.75,.75};
    M3FeatureSet cue={ids,4}, partial={ids,3};
    M3IdentityRow rows[]={{"a",cue,0},{"b",cue,1},{"c",partial,1},{"d",partial,1}};
    M3AttributeEvidence veto={values,seen,conf,2};
    M3ObjectEvidence records[]={{"b",{&veto,1}},{"c",{NULL,0}},{"d",{NULL,0}}};
    int status=-1;
    if(invalid){
        const char *bad[]={NULL,"","a","b","unknown"};
        for(unsigned i=0;i<5;i++){
            records[2].object_id=bad[i];
            REQUIRE(m3_match_by_id(cue,rows,4,.75,.125,records,3,.75,&status)==-3);
            REQUIRE(status==-1);
        }
        records[2].object_id="d";
        REQUIRE(m3_match_by_id(cue,rows,4,.75,.125,records,2,.75,&status)==-3);
        REQUIRE(status==-1);
        REQUIRE(m3_match_by_id(cue,rows,4,.75,.125,records,3,.75,&status)==-4 && status==2);
        puts("{\"invalid_bindings\":6,\"retry_veto\":1}");
        return;
    }
    const int order[][3]={{1,2,3},{1,3,2},{2,1,3},{2,3,1},{3,1,2},{3,2,1}};
    unsigned vetoes=0, clear=0;
    for(int winner=1;winner<=3;winner++){
        for(int i=1;i<=3;i++) rows[i].features=i==winner?cue:partial;
        for(int owner=1;owner<=3;owner++)for(int p=0;p<6;p++){
            for(int j=0;j<3;j++){
                int index=order[p][j];
                records[j].object_id=rows[index].object_id;
                records[j].evidence=(M3RowEvidence){index==owner?&veto:NULL,index==owner};
            }
            status=-1;
            int result=m3_match_by_id(cue,rows,4,.75,.125,records,3,.75,&status);
            if(owner==winner){
                REQUIRE(result==-4 && status==2);
                vetoes++;
            }else{
                REQUIRE(result==winner && status==0);
                clear++;
            }
        }
    }
    printf("{\"winner_vetoes\":%u,\"unrelated_conflicts_ignored\":%u}\n",vetoes,clear);
}

static void attribute_join(int retry) {
    const uint32_t ids[]={1,2,3,4};
    M3FeatureSet cue={ids,4};
    M3IdentityRow rows[]={{"a",{ids,3},1},{"b",cue,1}};
    M3ObjectEvidence records[]={{"b",{NULL,0}},{"a",{NULL,0}}};
    M3EvidenceBuffer buffer;
    M3Observation source[]={{9,1,1,.95},{3,2,1,.85},{9,1,1,.75},{3,2,1,.75}};
    if(retry){
        REQUIRE(!m3_group_observations("b",source,4,&buffer,records));
        source[0].value=5;
        source[3].confidence=NAN;
        REQUIRE(m3_group_observations("a",source,4,&buffer,records)==-3);
        int status=-1;
        REQUIRE(m3_match_by_id(cue,rows,2,.75,.125,records,2,.75,&status)==1 && status==0);
        source[3].confidence=.75;
        REQUIRE(!m3_group_observations("b",source,4,&buffer,records));
        REQUIRE(m3_match_by_id(cue,rows,2,.75,.125,records,2,.75,&status)==-4 && status==2);
        puts("{\"prior_preserved\":1,\"retry_veto\":1}");
        return;
    }
    unsigned results[3]={0};
    for(int mode=0;mode<3;mode++){
        source[2].value=mode?2:1;
        source[2].observed=mode!=1;
        for(int a=0;a<4;a++)for(int b=0;b<4;b++)for(int c=0;c<4;c++){
            if(a==b || b==c || a==c)continue;
            M3Observation items[]={source[a],source[b],source[c],source[6-a-b-c]};
            REQUIRE(!m3_group_observations("b",items,4,&buffer,records));
            REQUIRE(records[0].evidence.count==2 && buffer.groups[0].count==2 &&
                    buffer.groups[1].count==2);
            int status=-1;
            int winner=m3_match_by_id(cue,rows,2,.75,.125,records,2,.75,&status);
            REQUIRE(status==mode && winner==(mode==2?-4:1));
            results[mode]++;
        }
    }
    printf("{\"clear\":%u,\"uncertain\":%u,\"veto\":%u}\n",
           results[0],results[1],results[2]);
}

int main(int argc,char **argv) {
    if (argc != 2) return 2;
    if (!strcmp(argv[1],"identity")) identity();
    else if (!strcmp(argv[1],"conflict")) conflict();
    else if (!strcmp(argv[1],"rollback")) rollback();
    else if (!strcmp(argv[1],"runner_margin")) runner_margin();
    else if (!strcmp(argv[1],"habituation")) habituation();
    else if (!strcmp(argv[1],"feature_match")) feature_match();
    else if (!strcmp(argv[1],"feature_invalid")) feature_invalid();
    else if (!strcmp(argv[1],"eligible_match")) eligible_match();
    else if (!strcmp(argv[1],"identity_rows")) identity_rows();
    else if (!strcmp(argv[1],"identity_capacity")) identity_capacity();
    else if (!strcmp(argv[1],"identity_conflict")) checked_match(0);
    else if (!strcmp(argv[1],"conflict_atomic")) checked_match(1);
    else if (!strcmp(argv[1],"conflict_binding")) conflict_binding(0);
    else if (!strcmp(argv[1],"binding_invalid")) conflict_binding(1);
    else if (!strcmp(argv[1],"attribute_join")) attribute_join(0);
    else if (!strcmp(argv[1],"attribute_retry")) attribute_join(1);
    else return 2;
    return 0;
}

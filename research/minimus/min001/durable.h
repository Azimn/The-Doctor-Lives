/* MIN-001 B3: versioned legacy state envelope, POSIX single-writer publication.
 * Included after State, readn/writen, valid and IO_FIELDS definitions. */
#ifndef MINIMUS_DURABLE_H
#define MINIMUS_DURABLE_H
#define META_BYTES 1584u
static unsigned char metadata[META_BYTES];
static int durable;
static const unsigned char pmagic[8]={'M','I','N','P','0','0','0','1'};
static int meta_valid(void) {
    unsigned char seen[N]={0}; unsigned i,prev=0;
    if(memcmp(metadata,"a6c3125917062c07b923c17e27bc82cbaabbfaa5",40) ||
       !(metadata[120]&1) || metadata[136]>1 || metadata[137] || metadata[138] || metadata[139]) return 0;
    for(i=0;i<720;i++) {
        unsigned p=144+2*i, v=(unsigned)metadata[p]+256u*metadata[p+1];
        if(v>=N || seen[v] || (i%72 && v<=prev)) return 0;
        seen[v]=1;prev=v;
    }
    return 1;
}
static uint32_t raw_bytes(void) {
    return 24u+8u*(N+1)+12u*s.nw+8u*s.ni+13u*N+4u*A*N+4u*A;
}
static int crc_file(FILE *fp,uint32_t count,uint32_t *result) {
    unsigned char buf[8192];uint32_t table[256],crc=UINT32_MAX,i,j;
    for(i=0;i<256;i++) {
        uint32_t x=i;for(j=0;j<8;j++)x=(x>>1)^((0u-(x&1u))&UINT32_C(0xedb88320));
        table[i]=x;
    }
    if(fseek(fp,0,SEEK_SET)!=0)return 0;
    while(count) {
        size_t n=count>sizeof buf?sizeof buf:count;
        if(!readn(fp,buf,n))return 0;
        for(i=0;i<n;i++)crc=(crc>>8)^table[(crc^buf[i])&255u];
        count-=(uint32_t)n;
    }
    *result=~crc;return 1;
}
static int raw_read(FILE *fp) {
    unsigned char m[8];
    return readn(fp,m,8)&&!memcmp(m,magic,8)&&readn(fp,&s.nw,4)&&
       readn(fp,&s.ni,4)&&readn(fp,&s.tick,8)&&s.nw<=WMAX&&s.ni<=IMAX&&
       IO_FIELDS(readn)&&valid();
}
static int raw_write(FILE *fp) {
    return writen(fp,magic,8)&&writen(fp,&s.nw,4)&&writen(fp,&s.ni,4)&&
       writen(fp,&s.tick,8)&&IO_FIELDS(writen);
}
static int load(const char *path) {
    unsigned char m[8];FILE *fp=fopen(path,"rb");int ok=0;uint32_t ml,rl,actual,expected;
    if(!fp)return 0;
    if(!readn(fp,m,8))goto done;
    durable=!memcmp(m,pmagic,8);
    if(durable) {
        if(!readn(fp,&ml,4)||!readn(fp,&rl,4)||ml!=META_BYTES||rl>3000000u||
           !readn(fp,metadata,ml)||!meta_valid()||!raw_read(fp)||rl!=raw_bytes()||
           s.tick>INT64_MAX||!readn(fp,&expected,4)||fgetc(fp)!=EOF||ferror(fp)||
           !crc_file(fp,16u+ml+rl,&actual)||actual!=expected)goto done;
    } else if(fseek(fp,0,SEEK_SET)!=0||!raw_read(fp)||fgetc(fp)!=EOF||ferror(fp))goto done;
    ok=1;
done:
    if(fclose(fp)!=0)ok=0;
    return ok;
}
#ifndef _WIN32
static int parent(const char *path,struct stat *st,const char **leaf) {
    char *dir=malloc(strlen(path)+2),*slash;int ok;
    if(!dir)return 0;
    strcpy(dir,path);slash=strrchr(dir,'/');*leaf=strrchr(path,'/');*leaf=*leaf?*leaf+1:path;
    if(!slash)strcpy(dir,".");else if(slash==dir)slash[1]=0;else *slash=0;
    ok=stat(dir,st)==0;free(dir);return ok;
}
static int alias(const char *a,const char *b) {
    struct stat x,y;const char *la,*lb;
    if(!strcmp(a,b)||(stat(a,&x)==0&&stat(b,&y)==0&&x.st_dev==y.st_dev&&x.st_ino==y.st_ino))return 1;
    return parent(a,&x,&la)&&parent(b,&y,&lb)&&x.st_dev==y.st_dev&&x.st_ino==y.st_ino&&!strcmp(la,lb);
}
static int paths_safe(char **argv) {
    struct stat st;int trace=strcmp(argv[4],"none")!=0;
    if(alias(argv[1],argv[2])||alias(argv[2],argv[3])||
       (trace&&(alias(argv[4],argv[1])||alias(argv[4],argv[2])||alias(argv[4],argv[3]))))return 0;
    /* New destination or explicit same pathname. Never overwrite another checkpoint. */
    if(lstat(argv[3],&st)==0) {
        if(!S_ISREG(st.st_mode)||strcmp(argv[1],argv[3]))return 0;
    } else if(errno!=ENOENT)return 0;
    if(trace&&(lstat(argv[4],&st)==0||errno!=ENOENT))return 0;
    return 1;
}
static void fault(const char *stage) {
#ifdef MINIMUS_FAULT_TEST
    const char *selected=getenv("MINIMUS_FAULT");
    if(selected&&!strcmp(selected,stage))_exit(91);
#else
    (void)stage;
#endif
}
static int durable_save(const char *path) {
    char *tmp=NULL,*dir=NULL,*slash;size_t n=strlen(path);int fd=-1,dfd=-1,ok=0,renamed=0,created=0;
    FILE *fp=NULL;uint32_t ml=META_BYTES,rl=raw_bytes(),crc;
    if(n>SIZE_MAX-32)return 0;
    tmp=malloc(n+32);dir=malloc(n+2);if(!tmp||!dir)goto done;
    memcpy(dir,path,n+1);slash=strrchr(dir,'/');
    if(!slash)strcpy(dir,".");else if(slash==dir)slash[1]=0;else *slash=0;
    dfd=open(dir,O_RDONLY);if(dfd<0)goto done;
    snprintf(tmp,n+32,"%s.minimus.XXXXXX",path);fd=mkstemp(tmp);if(fd<0)goto done;created=1;
    fp=fdopen(fd,"w+b");if(!fp)goto done;fd=-1;
    if(durable) {
        if(!writen(fp,pmagic,8)||!writen(fp,&ml,4)||!writen(fp,&rl,4)||!writen(fp,metadata,ml)||fflush(fp)!=0)goto done;
        fault("partial");
    }
    if(!raw_write(fp)||fflush(fp)!=0)goto done;
    if(durable && (!crc_file(fp,16u+ml+rl,&crc)||
       fseek(fp,0,SEEK_END)!=0||!writen(fp,&crc,4)||fflush(fp)!=0))goto done;
    if(fsync(fileno(fp))!=0)goto done;
    fault("synced");
    if(fclose(fp)!=0){fp=NULL;goto done;}fp=NULL;
    if(rename(tmp,path)!=0)goto done;
    renamed=1;fault("renamed");
    if(fsync(dfd)!=0){fprintf(stderr,"checkpoint renamed; directory sync failed, commit durability uncertain\n");goto done;}
    ok=1;
done:
    if(fp)fclose(fp);
    if(fd>=0)close(fd);
    if(created&&!renamed)unlink(tmp);
    if(dfd>=0)close(dfd);
    free(tmp);free(dir);return ok;
}
#else
static int paths_safe(char **argv){(void)argv;return 0;}
static int durable_save(const char *path){(void)path;return 0;}
#endif
static int save(const char *path) {
#ifndef _WIN32
    /* Both formats publish atomically. Only MINP carries metadata and CRC. */
    return durable_save(path);
#else
    FILE *fp;int ok;
    if(durable)return durable_save(path);
    fp=fopen(path,"wb");if(!fp)return 0;
    ok=raw_write(fp);if(fclose(fp)!=0)ok=0;return ok;
#endif
}
#endif

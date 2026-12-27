/* Build this translation unit instead of separately linking speech_delivery.c
 * or speech_native.c; preserve the existing journal and source identity. */
#include "speech_self_hearing.h"
#include "speech_delivery.c"

int min_speech_self_hearing(const char *path, min_span source, min_span kind,
                           min_span text, int external, int64_t tick,
                           int64_t neural_tick){
    static const char prefix[]="local-emission:";
    static const char quote[]="I see my words appear in the conversation: \xe2\x80\x9c";
    static const char end[]="\xe2\x80\x9d";
    static const char fallback[]="I see that my reply has been written to the conversation.";
    min_span key; min_receipt receipt; int rc;
    const int pre=(int)sizeof(prefix)-1,q=(int)sizeof(quote)-1,e=(int)sizeof(end)-1;
    if(!path||!source.p||!kind.p||!text.p||source.n<=0||kind.n<=0||text.n<=0||
       tick<0||neural_tick<0||(external!=0&&external!=1))return INVALID;
    if(external||source.n<=pre||memcmp(source.p,prefix,(size_t)pre))return 0;
    if(!equal(span(kind),(bytes){"confirmed_written_utterance",27})&&
       !equal(span(kind),(bytes){"perceived_utterance",19}))return 0;
    key=(min_span){source.p+pre,source.n-pre};
    rc=min_speech_inspect(path,key,&receipt);
    if(rc==DBFAIL||rc==INVALID)return rc;
    if(rc!=3||receipt.tick!=tick||receipt.neural_tick!=neural_tick)return 0;
    if(equal(span(text),(bytes){fallback,(int)sizeof(fallback)-1}))return 1;
    if(text.n!=q+receipt.text_n+e)return 0;
    return !memcmp(text.p,quote,(size_t)q)&&
           !memcmp(text.p+q,receipt.text,(size_t)receipt.text_n)&&
           !memcmp(text.p+q+receipt.text_n,end,(size_t)e);
}

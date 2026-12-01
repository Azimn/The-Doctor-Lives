"""Native P4 computation, original protected model and candidate factory."""
import ctypes as C
from doctor_lives import recollection as rec
U=C.c_uint32; D=C.c_double; Z=C.c_size_t; I=C.c_int; S=C.c_char_p
class Input(C.Structure):
    _fields_=[('id',S),('trace',U),('common',U),('cues',U),('v',D*7)]
class Output(C.Structure):
    _fields_=[('score',D),('overlap',D),('rank',U),('cause',U),('temporal',U),('association',U)]

def bind(path):
    lib=C.CDLL(str(path));lib.mn_rank.argtypes=[C.POINTER(Input),U,C.POINTER(D),U,U,D,C.POINTER(Output),C.POINTER(U),C.POINTER(U),C.POINTER(D),C.POINTER(I),C.POINTER(I)]
    lib.mn_scene.argtypes=[C.POINTER(S),C.POINTER(Z),Z,I,C.c_void_p,Z,C.POINTER(Z)];return lib

def reconstruct_native(traces,episode,lib,config=None):
    config=config or rec.ReconstructionConfig();values=tuple(traces)
    if not values or any(not isinstance(t,rec.MemoryTrace) or t.subject_id!=episode.subject_id for t in values):return rec.reconstruct_recollection(values,episode,config=config)
    byid={t.trace_id:t for t in values}
    if len(byid)!=len(values) or set(byid)!=set(episode.candidate_trace_ids):return rec.reconstruct_recollection(values,episode,config=config)
    ordered=[byid[x] for x in episode.candidate_trace_ids];cue=rec._tokens(episode.cue_text);entries=[];rows=[];qualities=[]
    if len(ordered)>65536 or config.max_details>2**32-1 or len(cue)>2**32-1:return rec.reconstruct_recollection(values,episode,config=config)
    for ti,t in enumerate(ordered):
        qualities.extend([t.strength,t.accessibility,t.familiarity])
        for detail in t.details:
            ident=detail.detail_id.encode('utf-8');representation=t.subjective_representation(detail.detail_id);state=t.detail_state(detail.detail_id);text=rec._subjective_detail_text(t,detail)
            if b'\0' in ident:return rec.reconstruct_recollection(values,episode,config=config)
            terms={term.lower() for term in detail.cue_terms}
            if representation.temporal_form is rec.SubjectiveTemporalForm.GENERALIZED and detail.temporal_semantics is not None:terms-=detail.temporal_semantics.specificity_tokens
            common=len(cue & (rec._tokens(text)|terms));entries.append((t,detail,representation,text));rows.append(Input(ident,ti,common,len(cue),(D*7)(t.accessibility,state.accessibility,t.strength,state.retention,t.familiarity,state.association_strength,state.temporal_confidence)))
    n=len(rows)
    if n>65536:return rec.reconstruct_recollection(values,episode,config=config)
    inp=(Input*n)(*rows);out=(Output*n)();sel=(U*n)();count=U();confidence=D();vivid=I();flags=I()
    if lib.mn_rank(inp,n,(D*len(qualities))(*qualities),len(ordered),config.max_details,config.minimum_detail_score,out,sel,C.byref(count),C.byref(confidence),C.byref(vivid),C.byref(flags)):raise RuntimeError('native reconstruction rejected')
    def ref(i):return f'{entries[i][0].trace_id}:{entries[i][1].detail_id}'
    causes=[None,rec.OmissionCause.CAPACITY_LIMITED,rec.OmissionCause.CUE_MISMATCH,rec.OmissionCause.BELOW_RETRIEVAL_THRESHOLD]
    temporal=[rec.TemporalPrecision.UNCERTAIN,rec.TemporalPrecision.APPROXIMATE,rec.TemporalPrecision.PRECISE];association=[rec.ContextAssociation.WEAK,rec.ContextAssociation.MODERATE,rec.ContextAssociation.STRONG]
    included=list(sel[:count.value]);omissions=tuple(rec.DetailOmission(ref(i),causes[out[i].cause],out[i].score,out[i].overlap,out[i].rank,config.minimum_detail_score) for i in range(n) if out[i].cause)
    states=tuple(rec.RecalledDetailState(ref(i),temporal[out[i].temporal],association[out[i].association],entries[i][2].representation_fingerprint,entries[i][2].temporal_form) for i in included)
    parts=[x.strip().rstrip('.').encode('utf-8') for x in [t.gist for t in ordered]+[entries[i][3] for i in included]]
    pp=(S*len(parts))(*parts);lengths=(Z*len(parts))(*(len(p) for p in parts));needed=Z();assert lib.mn_scene(pp,lengths,len(parts),flags,None,0,C.byref(needed))==-2
    buf=C.create_string_buffer(needed.value)
    if lib.mn_scene(pp,lengths,len(parts),flags,buf,needed.value,C.byref(needed)):raise RuntimeError('native scene rejected')
    operations=['retrieve_gist']
    if included:operations.append('retrieve_details')
    if omissions:operations.append('omit_details')
    if len(ordered)>1:operations.append('blend_traces')
    return rec._make_recollection_candidate(subject_id=episode.subject_id,retrieval_episode_id=episode.episode_id,retrieval_episode_fingerprint=episode.occurrence_fingerprint,reconstruction_config_fingerprint=config.fingerprint,reconstruction_rule_version=episode.reconstruction_rule_version,trace_ids=tuple(t.trace_id for t in ordered),protected_evidence_refs=tuple(e.evidence_id for t in ordered for e in t.protected_evidence),reconstructed_scene=buf.raw.decode('utf-8'),included_detail_refs=tuple(ref(i) for i in included),omitted_detail_refs=tuple(x.detail_ref for x in omissions),detail_omissions=omissions,recalled_detail_states=states,vividness=[rec.VividnessBand.FAINT,rec.VividnessBand.WEAK,rec.VividnessBand.MODERATE,rec.VividnessBand.VIVID][vivid.value],content_confidence=confidence.value,fragmented=bool(omissions),blended=len(ordered)>1,reconstruction_operations=operations)

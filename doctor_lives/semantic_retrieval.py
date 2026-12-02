"""Source-aware, task-specific embedding input experiment.

This changes only retrieval features, not what is remembered or what any
speaker believes. The final first-person frame retains the original evidence.
No new data access, persistent store or model dependency.
"""
from .semantic_grounding import _PRIVATE, _QUOTE, _SPEECH


def retrieval_inputs(query,candidates):
    match=_QUOTE.fullmatch(query)
    needle=match.group(2) if match else query
    allowed=[]
    texts=[]
    for item in candidates:
        p=item.provenance
        if (_PRIVATE.intersection(t.casefold() for t in item.tags)
                or p.evidence_class=="dreamed_not_lived"
                or p.material_category in ("design_material","reference_only")):
            continue
        text=item.first_person
        if p.external:
            match=_QUOTE.fullmatch(text)
            if not match or not item.source.startswith(("local-conversation:","operator:conversation")):
                continue
            text=match.group(2)
        elif p.evidence_class=="self_observed_expression":
            match=_SPEECH.fullmatch(text)
            if not match or not item.source.startswith("local-emission:") or "host_attested_emission" not in item.tags:
                continue
            text=match.group(1)
        allowed.append(item)
        texts.append(text)
    return allowed,needle,texts


class RetrievalEmbeddings:
    """Explicit host-selected adapter; do not guess prefixes for other models.

    Nomic model card: https://huggingface.co/nomic-ai/nomic-embed-text-v1.5
    Prefix choice is an experimental variable, not an automatic upgrade.
    """
    def __init__(self, backend, *, prefixed):
        if type(prefixed) is not bool:
            raise TypeError("prefixed must be boolean")
        self.backend,self.prefixed=backend,prefixed

    def embed_retrieval(self,query,documents):
        if self.prefixed:
            query="search_query: "+query
            documents=["search_document: "+text for text in documents]
        return self.backend.embed_many([query,*documents])

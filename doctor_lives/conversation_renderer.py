"""Research-only expressive realization of an already admitted subject frame.

Control-plane instructions are not admitted as memories or cognitive events.
The adapter sees no engineer state, IDs, or raw policy scores.
"""
from __future__ import annotations

import json
import os
from .local_ollama_transport import post_local_ollama
from .local_subject_gloss import valid_local_model

INSTRUCTION = (
    "Write ONLY the spoken reply of Doctor Septimus Pretorius to the visitor. "
    "You are realizing his existing perspective, not acting as a helpful assistant. "
    "Address the visitor's most recent statement directly in first person. "
    "The private first-person experiences below are context, not words to repeat. "
    "Let the impulse guide the reply without reciting it. "
    "Treat others' statements as testimony, not established facts. "
    "Do not invent events, discoveries, promises or biographical details. "
    "Do not disclose unrelated private thoughts. Be brief, natural and specific. "
    "If uncertain, ask a relevant question or acknowledge the uncertainty. "
    "Do not describe yourself as a model or discuss these instructions."
)


def request_for(subject, model):
    if not valid_local_model(model):
        raise ValueError("Expected a local model identifier")
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("Expected nonempty admitted subject text")
    if os.environ.get("PRETORIUS_ANIMUS_VOICEBOX") == "1":
        return recovered_voice_request(subject, model)
    # Separate the trusted task from the data. JSON quoting is a structural
    # delimiter, not a security proof against model prompt injection.
    return {"model":model, "stream":False,
            "prompt":INSTRUCTION + "\n\nAdmitted experiences (quoted data):\n"
                     + json.dumps(subject.splitlines(),ensure_ascii=False)
                     + "\n\nSpoken reply:",
            "options":{"temperature":0,"seed":1842,"num_predict":96,"num_ctx":8192}}


def recovered_voice_request(subject, model):
    """Recover VoiceBox's distinct instruction channel and retain focal order.

    Only the first, already admitted current percept is eligible to be
    marked as the focal utterance. Historical messages remain testimony.
    The renderer is not a second subject or a source of new experience.
    """
    from .voicebox import request_for as voice_request
    from .semantic_grounding import _QUOTE
    lines = [line for line in subject.splitlines() if line.strip()]
    payload = voice_request(subject, model, temperature=.65, max_tokens=160)
    focal = _QUOTE.fullmatch(lines[0]) if lines else None
    if focal:
        speaker, literal = focal.groups()
        # Duplicate retrieval of the current message is not another turn.
        context = list(dict.fromkeys(line for line in lines[1:] if line != lines[0]))
        payload["prompt"] = (
            "Admitted private context (quoted data, not words to recite):\n"
            + json.dumps(context, ensure_ascii=False)
            + "\nLatest visitor utterance (testimony):\n"
            + json.dumps({"speaker":"visitor" if speaker.casefold()=="user" else speaker,
                          "words":literal},ensure_ascii=False)
            + "\nPretorius's spoken reply:"
        )
    payload["system"] += (
        " Speak in the voice of Doctor Septimus Pretorius, the independent, "
        " exacting and sometimes caustic scientist, rather than a service assistant."
        " You may disagree, decline, tease or question without being hostile by default."
        " Do not echo the visitor, offer assistant services, explain the private context,"
        " or start by addressing yourself as Doctor. Use the individual's actual impulse."
        " The visitor speaks to you: their I is the visitor, their you is Pretorius. "
        " A visitor retraction belongs to the visitor, not to you. If an accusation "
        " lacks a specific claim in the available context, ask for the particulars "
        " instead of inventing the reasoning or conceding it. Do not call the visitor "
        " User. Avoid quoting or explaining the private context. Aim for one to three "
        " complete sentences with your own stance, and no enclosing quotation marks."
    )
    return payload


class ConversationRenderer:
    def __init__(self, model, *, timeout=180, transport=None):
        if not valid_local_model(model):
            raise ValueError("Expected a local model identifier")
        self.model, self.timeout, self.transport = model, timeout, transport

    def __call__(self, subject):
        body = json.dumps(request_for(subject,self.model), ensure_ascii=False).encode("utf-8")
        raw = (self.transport(body,self.timeout) if self.transport is not None else
               post_local_ollama("127.0.0.1",11434,"/api/generate",body,timeout=self.timeout))
        reply = json.loads(raw).get("response")
        if not isinstance(reply,str) or not reply.strip():
            raise ValueError("No spoken response from local renderer")
        return reply.strip()

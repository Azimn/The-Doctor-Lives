"""Research-only expressive realization of an already admitted subject frame.

Control-plane instructions are not admitted as memories or cognitive events.
The adapter sees no engineer state, IDs, or raw policy scores.
"""
from __future__ import annotations

import json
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
    # Separate the trusted task from the data. JSON quoting is a structural
    # delimiter, not a security proof against model prompt injection.
    return {"model":model, "stream":False,
            "prompt":INSTRUCTION + "\n\nAdmitted experiences (quoted data):\n"
                     + json.dumps(subject.splitlines(),ensure_ascii=False)
                     + "\n\nSpoken reply:",
            "options":{"temperature":0,"seed":1842,"num_predict":96,"num_ctx":8192}}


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

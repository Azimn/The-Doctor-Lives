"""Opt-in research adapter for explicitly focused visitor dialogue.

Reuse the pinned donor's real Ollama generation transport and parameters.
Only text already admitted through SubjectOnlyRendererPort is transmitted.
No retrieval, memory writes, new authority or fallback answers.
"""
import json
from synthetic_ipseity import LocalOllamaRenderer
from synthetic_ipseity.local_ollama import _local_post

_PREFIX = "I read a message from User: “"
SYSTEM = (
    "Speak as Doctor Septimus Pretorius, in a brief natural spoken reply to "
    "the visitor. The final attributed visitor message is the current turn. "
    "Earlier attributed messages are things you heard, not facts you witnessed "
    "or your own opinions. If a visitor corrects a detail, use the corrected "
    "detail. Answer the current question; if you do not know, say so."
)


def focus_current_turn(admitted_text):
    """Move only the existing current-message item; never invent or dequote it.

    Fresh local_turn frames start with the projected current visitor message.
    A missing, redacted, multiline or ambiguous first item is left unchanged.
    This deliberately does not infer a current message from older memories.
    """
    first, sep, rest = admitted_text.partition("\n")
    if (sep and first.startswith(_PREFIX) and first.endswith("”")
            and "”" not in first[len(_PREFIX):-1]
            and rest.strip()):
        return rest + "\n" + first
    return admitted_text


def focused_renderer(model, *, transport=_local_post, timeout=180, max_output_tokens=64,
                     system_instruction=SYSTEM):
    """Use the donor adapter; alter only the model request's dialogue framing."""
    def focused_post(body, seconds):
        request = json.loads(body)
        original = request["prompt"]
        focused = focus_current_turn(original)
        if focused != original:
            request["prompt"] = focused
            request["system"] = system_instruction
        return transport(json.dumps(request, ensure_ascii=False).encode("utf-8"), seconds)
    return LocalOllamaRenderer(model, timeout=timeout,
                               max_output_tokens=max_output_tokens, transport=focused_post)

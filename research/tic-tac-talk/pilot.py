"""English microdomain. Session state is returned only after choosing a reply."""
import json
import re
import sys
from topic_reachability import TopicEntry, TopicState, select

RULES = (
    ("ack", "(?:by the way,? )?i (?:also )?(?:like|enjoy) ([a-z]+)(?: too)?"),
    ("ack", "([a-z]+) is something i (?:like|enjoy)"),
    ("fix", "actually,? i (?:like|enjoy) ([a-z]+)"),
    ("unknown", "(?:what do you (?:like|enjoy)|do you (?:like|enjoy) [a-z]+)"),
    ("idle", "/idle"),
    ("deny", "i (?:don't|do not) like ([a-z]+)"),
    ("fix", "actually i meant ([a-z]+)"),
    ("all", "what do i like"),
    ("check", "do i like ([a-z]+)"),
    ("seek", "where is my ([a-z]+)"),
    ("done", "i found my ([a-z]+)"),
    ("resume", "back to my question"),
    ("close", "goodbye"),
)


def parse(raw):
    text = " ".join(raw.lower().replace("’", "'").split()).rstrip("?.!")
    for act, pattern in RULES:
        match = re.fullmatch(pattern, text)
        if match:
            return act, match[1] if match.groups() else "-"
    return "repair", "-"


def fresh():
    return {"facts": {}, "pending": [], "focus": None, "closed": False, "asked": None}


def update(state, frame, arm):
    act, x = frame
    facts, pending, focus = state["facts"], state["pending"], state["focus"]
    if state["closed"]:
        return "stop", "-"
    if act == "idle":
        if pending or not facts.get(focus) or state["asked"] == focus:
            return "silent", "-"
        state["asked"] = focus
        return "ask", focus
    if act == "close":
        state["closed"] = True
    if x == "it":
        if not focus:
            return "repair", "-"
        x = focus
    if act == "fix":
        if focus not in facts:
            return "repair", "-"
        del facts[focus]
    if act in ("ack", "deny", "fix"):
        if arm == "one":
            facts.clear()
            pending.clear()
        if arm == "unsigned" and act == "deny":
            act = "ack"
        facts[x] = act != "deny"
        state["focus"] = x
    elif act == "all":
        likes = [k for k, v in facts.items() if v]
        return ("like", ",".join(likes)) if likes else ("unknown", "-")
    elif act == "check":
        if x not in facts:
            return "unknown", "-"
        return ("yes" if facts[x] else "no"), x
    elif act == "seek":
        if arm == "one":
            facts.clear()
            pending.clear()
        state["focus"] = x
        if x in pending:
            pending.remove(x)
        if arm != "no_pending":
            pending.append(x)
    elif act == "done":
        if x not in pending:
            return "repair", "-"
        pending.remove(x)
        state["focus"] = None
    elif act == "resume":
        entries = [TopicEntry(key, "search", key, priority=i)
                   for i, key in enumerate(pending)]
        winner = select(entries, TopicState("search"))
        return ("seek", winner.value) if winner else ("repair", "-")
    return act, x


def render(plan):
    act, x = plan
    if act in ("ack", "fix", "like", "yes", "no", "deny"):
        prefix = {"yes": "Yes, ", "no": "No, ", "fix": "Got it, "}.get(act, "")
        verb = "don't like" if act in ("deny", "no") else "like"
        subject = "you" if prefix else "You"
        return f"{prefix}{subject} {verb} {x.replace(',', ' and ')}."
    if act == "ask":
        return f"What do you like about {x}?"
    if act == "silent":
        return ""
    if act == "seek":
        return f"Where did you last see your {x}?"
    if act == "done":
        return f"Glad you found your {x}."
    return {"unknown": "I don't know.", "close": "Goodbye.", "stop": "",
            "repair": "Could you rephrase that?"}[act]


def turn(state, raw, arm="full"):
    stage = json.loads(json.dumps(state))
    plan = update(stage, parse(raw), arm)
    return stage, ":".join(plan), render(plan)


if __name__ == "__main__":
    session = fresh()
    for line in sys.stdin:
        session, _, answer = turn(session, line)
        print(answer, flush=True)
        if session["closed"]:
            break

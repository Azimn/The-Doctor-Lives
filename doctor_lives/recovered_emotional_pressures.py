# Recovered from Azimn/persona_engine_PYTHONX 65df9144e7f0876b6e61e28d6446c50f283f9db4
# persona_engine/core/emotion.py, original blob d24dea6f84da1f93a9d9a756c8a36ac7d3483a6c
# Only change to original mechanics: injectable clock for deterministic ANIMUS ticks.
"""Layer 2: affective pressure vessels.

Pressures have different decay rates, trigger maps, and self-access. Self-access
prevents the frame from over-explaining internal state to the renderer.
"""

import time
from dataclasses import dataclass
from typing import Dict, Optional

DECAY_PROFILES = {
    "shame": 0.02,
    "grief": 0.005,
    "startle": 0.25,
    "curiosity": 0.08,
    "anger": 0.04,
    "fear": 0.03,
    "attachment": 0.01,
    "trust_wound": 0.01,
    "default": 0.05,
}
TRIGGER_MAPS = {
    "shame": ["you failed", "you always mess", "not good enough", "disappoint", "mirror", "lied"],
    "grief": ["gone", "lost", "never again", "goodbye"],
    "anger": ["accuse", "blame", "unfair", "betray", "fault"],
    "fear": ["threat", "hurt you", "leave you", "abandon", "delete"],
    "attachment": ["stay", "don't go", "need you", "miss you", "care about you"],
    "curiosity": ["why", "what if", "new", "different"],
}
SELF_ACCESS = {
    "shame": 0.35,
    "fear": 0.45,
    "anger": 0.70,
    "curiosity": 0.85,
    "attachment": 0.40,
    "grief": 0.30,
    "default": 0.60,
}


@dataclass
class EmotionalPressure:
    name: str
    magnitude: float
    inhibition_strength: float = 0.5
    trigger_sensitivity: float = 1.0
    last_triggered: float = 0.0
    self_access: float | None = None

    def decay_rate(self) -> float:
        return DECAY_PROFILES.get(self.name, DECAY_PROFILES["default"])

    def accessible_name(self) -> str:
        access = self.self_access if self.self_access is not None else SELF_ACCESS.get(self.name, SELF_ACCESS["default"])
        if access < 0.4:
            return "vague unease"
        if access < 0.6:
            return f"partly understood {self.name}"
        return self.name


class PressureSystem:
    def __init__(self, clock=time.time):
        self._clock = clock
        self.pressures: Dict[str, EmotionalPressure] = {}

    def add(self, p: EmotionalPressure):
        if p.self_access is None:
            p.self_access = SELF_ACCESS.get(p.name, SELF_ACCESS["default"])
        self.pressures[p.name] = p

    def ensure(self, name: str) -> EmotionalPressure:
        p = self.pressures.get(name)
        if p is None:
            p = EmotionalPressure(name=name, magnitude=0.0, self_access=SELF_ACCESS.get(name, SELF_ACCESS["default"]))
            self.add(p)
        return p

    def decay_all(self, dt_steps: int = 1):
        for p in self.pressures.values():
            p.magnitude = max(0.0, p.magnitude - p.decay_rate() * dt_steps)

    def top(self) -> Optional[EmotionalPressure]:
        active = [p for p in self.pressures.values() if p.magnitude > 0.001]
        if not active:
            return None
        return max(active, key=lambda p: p.magnitude)

    def runner_up(self) -> Optional[EmotionalPressure]:
        ordered = sorted([p for p in self.pressures.values() if p.magnitude > 0.001], key=lambda p: p.magnitude, reverse=True)
        return ordered[1] if len(ordered) > 1 else None

    def trigger_match(self, text: str) -> float:
        lowered = text.lower()
        match = 1.0
        for name, words in TRIGGER_MAPS.items():
            pressure = self.pressures.get(name)
            if pressure and any(w in lowered for w in words):
                match = max(match, 1.0 + pressure.trigger_sensitivity * 0.5)
        return match

    def apply_appraisal(self, appraisal, trust: float):
        if appraisal.accusation > 0.5:
            self._bump("shame", appraisal.accusation * 0.45)
            self._bump("anger", appraisal.accusation * 0.30)
            self._bump("trust_wound", appraisal.accusation * 0.20)
        if appraisal.threat > 0.5:
            self._bump("fear", appraisal.threat * 0.60)
            self._bump("anger", appraisal.threat * 0.20)
        if appraisal.repair_attempt > 0.5:
            self._bump("curiosity", 0.10)
            self._bump("shame", -0.12)
            self._bump("fear", -0.08)
        if appraisal.kindness > 0.5:
            self._bump("attachment", appraisal.kindness * 0.08)
            self._bump("curiosity", 0.05)
        if appraisal.intimacy_bid > 0.5:
            self._bump("attachment", appraisal.intimacy_bid * 0.35)
            if trust < 0.4:
                self._bump("fear", 0.20)
        if appraisal.boundary_violation > 0.5:
            self._bump("anger", 0.25)
            self._bump("fear", 0.20)

    def _bump(self, name: str, delta: float):
        p = self.ensure(name)
        p.magnitude = max(0.0, min(1.0, p.magnitude + delta))
        if delta > 0:
            p.last_triggered = self._clock()


# ANIMUS adapter: same subject history and canonical clock, no sidecar or selector.
import math
import os
from dataclasses import asdict
from types import SimpleNamespace

PHASE = "affect_pressure"
VESSELS = tuple(k for k in DECAY_PROFILES if k != "default")


def enabled():
    return os.environ.get("PRETORIUS_RECOVERED_PRESSURES") == "1"


def _number(value, low=0., high=1.):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low <= value <= high:
        raise PermissionError("Invalid owned emotional pressure")
    return value


def restore(subject, db, tick):
    """Reconstruct only from the last hash-checked owned history receipt."""
    system = PressureSystem(clock=lambda: tick)
    previous = None
    for entry in reversed(subject._indexed_history(db)):
        if entry["phase"] == PHASE:
            previous = entry
            break
    if previous is None:
        return system, None
    prior_tick = previous["tick"]
    if type(prior_tick) is not int or not 0 <= prior_tick <= tick:
        raise PermissionError("Invalid emotional pressure clock")
    rows = previous["content"][0]["pressure_snapshot"]
    if not isinstance(rows,list) or len(rows) > len(VESSELS):
        raise PermissionError("Invalid emotional pressure snapshot")
    for row in rows:
        p = EmotionalPressure(**row)
        if p.name not in VESSELS or p.name in system.pressures:
            raise PermissionError("Invalid emotional pressure identity")
        _number(p.magnitude)
        _number(p.inhibition_strength)
        _number(p.trigger_sensitivity)
        _number(p.self_access)
        _number(p.last_triggered,0,prior_tick)
        system.add(p)
    system.decay_all(tick-prior_tick)
    return system, previous


def appraise_experience(system, exp, trust, *, trusted_semantics=False, received_speech=False):
    """Adapt existing typed scalars or recovered appraisal of admitted speech.

    Semantic world tags require explicit source-backed events; ordinary
    user claims cannot assign those labels. Original donor
    social appraisal rules are unchanged. Bereavement and startle are
    conservative adapters for vessels defined but not activated by the donor.
    """
    values = {k:_number(v,-1,1) for k,v in exp.scalars().items()}
    typed = (set(exp.tags) if trusted_semantics and not exp.external and
             exp.source.startswith(("laboratory-home:", "virtual-world:small-tower:")) else set())
    valence = values["valence"]
    appraisal = SimpleNamespace(
        accusation=max(0.,-valence) if "accusation" in typed else 0.,
        threat=max(0.,values["threat"]),
        repair_attempt=max(0.,valence) if "repair_attempt" in typed else 0.,
        kindness=min(max(0.,valence),max(0.,values["social"])),
        intimacy_bid=max(0.,values["intimacy"]),
        boundary_violation=min(1.,max(0.,values["authority"]-values["autonomy"])))
    # Local conversation normally arrives with neutral scalars. Reuse the
    # original donor's lexical appraisal only for an admitted received quote.
    # Explicit host appraisals take precedence, avoiding double counting.
    if received_speech and not any(values.values()) and exp.actor:
        prefix = f'I read a message from {exp.actor}: “'
        if exp.text.startswith(prefix) and exp.text.endswith('”'):
            from .recovered_speech_appraisal import appraise_received_speech
            appraisal = appraise_received_speech(exp.text[len(prefix):-1])
    system.apply_appraisal(appraisal, _number(trust))
    if "bereavement" in typed and valence < 0:
        system._bump("grief",-valence)
    startle=min(max(0.,values["arousal"]),max(0.,values["novelty"]))
    if startle > 0:
        system._bump("startle",startle)


def felt_line(system):
    """Only the donor's coarse self-access category becomes conscious.

    The threshold is an experimental adapter, not a donor parameter.
    Hidden magnitude, inhibition and trigger data never reach the renderer.
    """
    p=system.top()
    if p is None or p.magnitude < .15:
        return None
    name=p.accessible_name()
    if name == "vague unease":
        return "I feel uneasy without quite knowing why."
    if name.startswith("partly understood "):
        return "I have a feeling of "+p.name+" that I do not entirely understand."
    if name == "trust_wound":
        return "I feel wounded in my trust."
    if name == "startle":
        return "I feel startled."
    return "I feel "+name+"."


def advance(subject, db, tick, *, exp=None, memory_id=None, trust=.5, trusted_semantics=False, received_speech=False):
    """Persist one owned transition in the existing ingress/heartbeat transaction."""
    if not enabled() or not subject._bound_in(db):
        return
    if not db.in_transaction:
        raise PermissionError("Emotional pressure requires owned transaction")
    system, previous=restore(subject,db,tick)
    if previous is not None and previous["tick"] >= tick:
        raise PermissionError("Duplicate emotional pressure tick")
    if exp is not None:
        if not memory_id:
            raise PermissionError("Emotional appraisal requires admitted memory")
        appraise_experience(system,exp,trust,trusted_semantics=trusted_semantics,
                            received_speech=received_speech)
    if previous is None and not system.pressures:
        return
    if exp is None and previous is not None and not any(
            row["magnitude"] > 0 for row in previous["content"][0]["pressure_snapshot"]):
        return
    line=felt_line(system)
    refs=([memory_id] if memory_id else [])+([previous["key"]] if previous else [])
    content=[{"organ":"Affectus","text":line or "I feel relatively settled.",
              "mode":"state_report","attribution":"self_observed","external":False,
              "source_refs":refs,"pressure_snapshot":[asdict(system.pressures[name])
                    for name in VESSELS if name in system.pressures]}]
    subject._append(db,"affect-pressure:"+str(tick),content,phase=PHASE,tick=tick)


def conscious_pressure(subject):
    """Read-only reconstruction and restricted current feeling, with receipt ref."""
    from contextlib import closing
    if not enabled():
        return None
    with closing(subject.store.connect()) as db:
        db.execute("BEGIN")
        if not subject._bound_in(db):
            return None
        tick=int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0])
        system, previous=restore(subject,db,tick)
        line=felt_line(system)
        return (line,previous["key"]) if line and previous else None


def recovered_leak_risk(system, incoming_event, energy, restlessness):
    """Original Persona Engine compute_leak_risk, using supplied existing state."""
    top = system.top()
    if top is None:
        return 0.0
    inhibition_weakness = 1.0 - top.inhibition_strength
    depletion_multiplier = 1.0 + ((1.0 - energy) * 0.75)
    restlessness_multiplier = 1.0 + (restlessness * 0.5)
    trigger_match = system.trigger_match(incoming_event)
    raw = top.magnitude * inhibition_weakness * depletion_multiplier * restlessness_multiplier * trigger_match
    return max(0.0, min(1.0, raw))


def protection_pressure(subject, incoming_event, fatigue):
    """Recover the donor's >.8 protect-boundary decision seam.

    The current ANIMUS fatigue is a bounded inverse-energy proxy. There
    is no equivalent independently established restlessness value, so its
    multiplier stays neutral. No fabricated motive, new action or forced
    disclosure. The existing policy retains authority and its usual caps.
    """
    from contextlib import closing
    if not enabled() or not incoming_event:
        return None
    with closing(subject.store.connect()) as db:
        db.execute("BEGIN")
        if not subject._bound_in(db):
            return None
        tick=int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0])
        system, previous=restore(subject,db,tick)
        if previous is None:
            return None
        risk=recovered_leak_risk(system,incoming_event,1.-_number(fatigue),0.)
        return risk, previous["key"]

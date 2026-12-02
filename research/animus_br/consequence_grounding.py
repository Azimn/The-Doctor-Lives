"""BQ-03 consequence grounding over existing canonical virtual-world admissions.

Experimental read-only interpretation, never permission to act or close Telos.
The trusted provider owns effect links; chronological succession alone is not
causation. Caller passes the existing bound environment, not a model payload.
"""
from dataclasses import dataclass
from contextlib import closing

@dataclass(frozen=True)
class EffectLink:
    world: str
    epoch: str
    action_event: str
    outcome_event: str
    actor: str
    object_id: str
    operation: str
    before: str
    after: str
    sequence: int

@dataclass(frozen=True)
class GroundedConsequence:
    action_memory: str
    outcome_memory: str
    link: EffectLink
    first_person: str

def memory_for(brain, receipt, feedback):
    """Match the canonical active source row, not arbitrary similar prose."""
    if feedback.status not in ("admitted","already_admitted"):
        return None
    source="virtual-world:"+receipt.world_id+":"+receipt.world_epoch+":"+receipt.kind+":"+receipt.event_id
    row=brain.store.get_memory(feedback.memory_id)
    if (not row or not row["active"] or row["external"] or row["authored"]
            or row["source"]!=source or row["text"]!=receipt.first_person
            or feedback.first_person!=row["text"] or feedback.source_kind!=receipt.world_id
            or row["evidence_class"]!="lived_runtime_memory" or not row["source_event_id"]):
        return None
    with closing(brain.store.connect()) as db:
        matches=db.execute("SELECT id FROM memories WHERE source=?", (source,)).fetchall()
    if len(matches)!=1 or matches[0]["id"]!=row["id"]:
        return None
    from doctor_lives.tower_ipseity import ownership_required,TowerIpseity
    if ownership_required(brain) and row["id"] not in TowerIpseity(brain).owned_memory_ids():
        return None
    return row

def ground(environment, action, observation, action_feedback, outcome_feedback, link):
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort,VirtualWorldReceipt
    if (type(environment) is not VirtualWorldEnvironmentPort or type(link) is not EffectLink
            or type(action) is not VirtualWorldReceipt or type(observation) is not VirtualWorldReceipt):
        return None
    provider=environment._provider
    brain=environment._runtime._port.brain
    if (action.kind!="action" or observation.kind!="observation"
            or not action.successful or not observation.successful
            or (action.world_id,action.world_epoch)!=(environment._world_id,environment._epoch)
            or (observation.world_id,observation.world_epoch)!=(environment._world_id,environment._epoch)
            or (link.world,link.epoch)!=(environment._world_id,environment._epoch)
            or (link.action_event,link.outcome_event,link.operation)!=(action.event_id,observation.event_id,action.operation)
            or not all(isinstance(v,str) and v for v in (link.actor,link.object_id,link.before,link.after))
            or type(link.sequence) is not int or link.sequence<=0 or link.before==link.after):
        return None
    verifier=getattr(provider,"verify_effect_link",None)
    if not callable(verifier) or not (provider.verify_receipt(action) and provider.verify_receipt(observation) and verifier(link)):
        return None
    a=memory_for(brain,action,action_feedback)
    b=memory_for(brain,observation,outcome_feedback)
    if not a or not b or a["id"]==b["id"] or a["created_tick"]>=b["created_tick"]:
        return None
    # Natural-language candidate only, never admitted by this function.
    # Keep exact verified percepts rather than render opaque IDs as experience.
    return GroundedConsequence(a["id"],b["id"],link,
                               "I remember this action and its observed result. "+a["text"]+" "+b["text"])

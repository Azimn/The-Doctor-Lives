"""Experimental event-bound retrieval pressure. No new memories or beliefs."""
import os

CHARGE_SQL = """WITH appraised AS (
 SELECT m.id,m.created_tick,
       CASE WHEN json_type(e.payload_json,'$.scalars.valence') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.valence'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.valence')) ELSE 0.0 END AS valence,
       CASE WHEN json_type(e.payload_json,'$.scalars.arousal') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.arousal'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.arousal')) ELSE 0.0 END AS arousal,
       CASE WHEN json_type(e.payload_json,'$.scalars.achievement') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.achievement'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.achievement')) ELSE 0.0 END AS achievement,
       CASE WHEN json_type(e.payload_json,'$.scalars.threat') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.threat'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.threat')) ELSE 0.0 END AS threat,
       CASE WHEN json_type(e.payload_json,'$.scalars.intimacy') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.intimacy'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.intimacy')) ELSE 0.0 END AS intimacy,
       CASE WHEN json_type(e.payload_json,'$.scalars.autonomy') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.autonomy'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.autonomy')) ELSE 0.0 END AS autonomy,
       CASE WHEN json_type(e.payload_json,'$.scalars.control') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.control'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.control')) ELSE 0.0 END AS control
 FROM main.memories m JOIN main.events e ON e.id=m.source_event_id
 WHERE m.active=1 AND m.authored=0 AND m.created_tick<=?1
 AND m.evidence_class IN ('lived_runtime_memory','external_statement')
 AND e.evidence_class=m.evidence_class AND e.external=m.external
 AND e.source=m.source AND e.kind=m.kind AND e.tick=m.created_tick
 AND json_extract(e.payload_json,'$.text')=m.text
 AND NOT EXISTS (SELECT 1 FROM json_each(m.tags_json)
                 WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))
)
SELECT id,0.30*(0.50*valence+0.25*arousal+0.25*max(achievement,threat,intimacy,autonomy,control))
          /(1.0+max(0,?1-created_tick)/120.0) AS charge
FROM appraised"""


def enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_CHARGE") == "1"


def charge_by_memory(connection, tick):
    """Only callers applying the owning memory scope may use these scores."""
    return dict(connection.execute(CHARGE_SQL, (tick,)))


def significance_enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_SIGNIFICANCE") == "1"


def contextual_bonus(charge, *, query_present, related, concern_related=False):
    """An existing owned concern can amplify, but never create, charge.

    This is present concern resonance at retrieval, not historical appraisal.
    The caller must derive concern_related from verified owned open terms.
    """
    multiplier = 1.5 if concern_related else 1.0
    return min(0.45, charge * multiplier) * (float(related) if query_present else 0.4)

"""IC-011: generic ephemeral social projection, not a belief store or selector."""
from dataclasses import dataclass
from itertools import combinations, product


@dataclass(frozen=True)
class Claim:
    source: str
    sequence: int
    context: int
    subject: int
    predicate: int
    object: int
    speaker: int
    attitude_owner: int
    polarity: int
    modality: int
    tense: int
    act: int
    object_class: int
    resolved: int
    kind: str
    supersedes: tuple = ()

    @property
    def scope(self):
        return self.context, self.subject, self.predicate, self.tense


def project(self_id, peer_id, scope, claims, *, admitted, compare):
    """Caller authenticates actor IDs, source-bound semantics and admission.

    compare is the existing SR-N01 relation interface. No action is chosen.
    Only explicitly referenced, earlier, same-perspective claims may be revised.
    Missing revision targets fail closed; request relevant history before retry.
    """
    if self_id <= 0 or peer_id <= 0 or self_id == peer_id or len(scope) != 4:
        raise ValueError('invalid identity or scope')
    rows = {}
    for c in claims:
        if c.scope != scope or not c.resolved:
            continue
        own = c.kind == 'observation' and c.speaker == self_id and c.attitude_owner in (0, self_id) and c.act == 1
        peer = c.kind == 'self_report' and c.speaker == peer_id and c.attitude_owner == peer_id and c.act == 3
        if not (own or peer):
            continue
        if not c.source or c.sequence < 0 or not admitted(c) or compare(c, c) not in (3, 5):
            raise PermissionError('unverified source-bound claim')
        if c.source in rows and rows[c.source] != c:
            raise PermissionError('conflicting source identity')
        rows[c.source] = c
    active = {'own': {}, 'peer': {}}
    retired = {'own': [], 'peer': []}
    def side(c):
        return 'own' if c.kind == 'observation' else 'peer'
    for c in sorted(rows.values(), key=lambda x: (x.sequence, x.source)):
        k = side(c)
        for source in c.supersedes:
            old = active[k].get(source)
            if old is None or old.sequence >= c.sequence:
                raise PermissionError('unresolved or cross-perspective revision')
            retired[k].append(source)
            del active[k][source]
        active[k][c.source] = c
    def summarize(k):
        entries = list(active[k].values())
        relations = [compare(a, b) for a, b in combinations(entries, 2)]
        status = ('unknown' if not entries else 'contested' if any(r in (4, 7) for r in relations)
                  else 'uncertain' if any(c.modality != 1 for c in entries) or any(r not in (3, 6) for r in relations)
                  else 'observed' if k == 'own' else 'reported')
        return dict(status=status, sources=tuple(active[k]), superseded=tuple(retired[k]))
    own, peer = summarize('own'), summarize('peer')
    relations = tuple((a.source, b.source, compare(a, b)) for a, b in product(active['own'].values(), active['peer'].values()))
    relation = 'uncertain'
    if own['status'] == 'observed' and peer['status'] == 'reported' and relations:
        if all(r in (3, 6) for _, _, r in relations): relation = 'agreement'
        elif all(r in (4, 7) for _, _, r in relations): relation = 'disagreement'
    return dict(actor=peer_id, scope=scope, own=own, peer=peer, relation=relation,
                comparisons=relations, motor_authority=False)

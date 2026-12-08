"""Conservative reviewed read-path registry for Issue #133.

Each source span covers every direct and indirect call in the listed scoring
and retrieval boundary. Any change to a registered span (including introducing
a read through a helper or alias) requires an explicit classification review.
This is a regression guard, not a general Python information-flow proof.
The runtime adversarial tests independently exercise the actual boundary.
"""
import ast
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "doctor_lives"

# name, reviewed exact source digest, classification of the read paths.
REGISTRY = """
cognition._conscious_needs e9cdb3920609d505cb3d784ec0bc2e97ca585c7f9ca6ad629fd294c89bd703a8 owned state-line rows; SQL only unbound control
cognition._conscious_relationships dd8d003d340de1ee1c3733c80c9ac1a76420d251d9eb6d9ef910e5617e8e5668 owned state-line rows; SQL only unbound control
cognition._conscious_concerns 92af13bf2c04061a1f0777d0c3ee2af8023ed8cb0a64fc3796a965997e26d538 owned state-line rows; SQL only unbound control
cognition._owned_commitment_texts 7cd5e8365d56d7417a6c1421caea4e2470b5ea4320030b9359591690b4fc5efa owned verified commitment events and cache
cognition._open_terms a1c5b9cdf700c6acdd38dc86cfbba18dd58ef902784d78bc14968d3518b11c1e owned concern and commitment terms; evidence commitment membership
cognition._ranked_memory_sets 3a49c10bbbc189c358f44633102deb4906a9b80db58054bdbf602eb20ddd3a4e owned filtered candidates and activation; bounded latent rehearsal habituation, identity pin priority reduction and event appraisal on eligible candidates; owned open terms; experimental switches; evidence conflicts, clock, digests, excluded rows
cognition._bridge_history_candidates 24dafc1a12ebedab9f1d174b6c276b7e76a3b1eaf48ac5eb77674341bec353b3 owned direct candidates from policy caller
cognition._state_policy_scores b3e8e88f50d5a5412b9548db354c56f295bb290c9403b2e609d6318295ad3c27 owned state and history; owned pressure receipt; authenticated ingress actor matching; latent recurrent scores; evidence state version
recovered_emotional_pressures.protection_pressure 16482edddb12e261bec0a0a2b29d578562a1bec24d505442ec2b4a5f819ac694 owned verified pressure receipt and latent cue/fatigue calculation; clock and host flag
recovered_emotional_pressures.recovered_leak_risk 9168fbeb690e6ea14bea5a08ddf5936d1df6536d28fbd3482a526c77c8a6b534 latent pure donor computation on owned pressure and cue
recovered_emotional_pressures.restore 5e40e15f05e03f737688b9eba61f7fda1379e19736d8edd01119e96ec19342b4 owned checked history snapshot; deterministic decay; no extra authority
attention_habituation.identity_balance_enabled dff8bf982d9d8368cbc969cf539db217de071b621640e2c551e77d9432f6748c latent host experiment switch
attention_habituation.identity_attention_cost dafef61d13c5ed37c7075fffaa8ffa114b2a20351ff38d3779a321f6eabfad64 latent pure weighting of owned pin tags; explicit cues and concerns bypass
attention_habituation.enabled db69517f83d0afccc41ed754c40a36a956c9a85161b8a2ed96bbc38597f6ebe0 latent host experiment switch
attention_habituation.habituation_penalty 85ed9c031bd2248bbfb603fdc629b3c57a213574852115da9f25c99c9ebc6b5a latent pure recoverable weighting using existing rehearsal fields of owned candidates; explicit cues and concerns bypass
emotional_charge.enabled 88c5e8352890fd66871f77de85e70f88229bf665aa5f2f1d43b3a392892871de latent host experimental switch; not subject experience
emotional_charge.significance_enabled d5d464cf43369441e83cf7505305c453ad4a094a792b782be30117f1b28cd415 latent host experimental switch; not subject experience
emotional_charge.charge_by_memory 6f53c365e4d225a4c373bc3e4225143d94e3864d34de66eaf3f868e384b52514 evidence joined event and memory fields until caller ownership intersection; scalar payload is latent appraisal, not authenticated first-person fact
emotional_charge.contextual_bonus e89978dbc9571851bf4e875af55db2ded3b6d147c9c4028fb27a1ee5d502ae30 latent pure bounded weighting on supplied charge and verified open-term overlap
conversation_attention.terms b2d7389cb9ba1353792abc6b82b2caeea39b2599b2c9e07f341b177fc02b13c0 latent pure lexical computation on admitted text and owned candidate rows
conversation_attention.conversational_bonus a2d4232c96227190c237cc5e5458683482cbdf7a7faaae9d3926bdcae3157208 latent pure lexical computation on admitted text and owned candidate rows
episodic_pressure.words f7e52d4298a87ba8daf639a06d0b221447273a10ae6341cc9df03824ba2ac020 latent pure computation on ownership-filtered retrieved memory fields; no data access
episodic_pressure.semantic_overlap e93ee86b8741a9bc54e84d61a630448dd8d3e15aa5a5e8e8b368a0b533488473 latent pure computation on ownership-filtered retrieved memory fields; no data access
episodic_pressure.episode_eligible ea43343c5cb9ebebdcd0522e97a5bfac464d432f665aed801d1dbdeaa2d6e9b3 latent pure computation on ownership-filtered retrieved memory fields; no data access
episodic_pressure.episode_deltas 938b68f171a3f5bbd50eb4eb215fc64fd85242f2f8a3ea137f67b76dff16122d latent pure computation on ownership-filtered retrieved memory fields; no data access
cognition._salience c5dc4d2081aaa0d78f090e52b5905c72c0e08321de5f5be8f0c48aa2e879a105 owned candidate computation
cognition._ranked_memories a87708c1746f4c2e9af5c0a35bf410867c31ebcf407ab2ae30327221c43b2960 owned retrieval delegate
cognition._felt_state 90a448dcffc3af992a1f8238b9cd0d5e314179bf998ff72fb833ba736c307d58 owned felt state
cognition._neural_state_scalars 4e1af490b0ccea62ec38665028665dc9829faed24a57d14e4391bcc0623063f0 owned felt values projected into latent neural input
cognition._policy_rank dce6564c181027d2c270e636e8a52786b8d3d2d7bc62065aa00d98146c74e5a7 owned ranking computation
tower_ipseity._read 974391e2c5be9387baeb331508268397dd80e9a027438fccf262b33f6c64b4ba evidence raw metadata; verify before use
tower_ipseity.ownership_required 122fdd837157dbe0d396768812aeafac96a84d0386c1ef17e94bbe2f24d4e45d evidence ownership markers
tower_ipseity.verify_subject_history f65856de1db06b9eb67f763f8b0bb9b11e567bb5965ea5ce5c3e1b6e1202e205 evidence integrity check then owned verified entries
tower_ipseity._checked_entry 6ebd8c654c5370287e05e8c5f0779f9dbd027f36fab98e4f38e0cbb5c53ebb7c evidence hash and form verification
tower_ipseity._indexed_history 88c40bfc7c1fe22b5a88c2532e8c38b83daadc7dd2ce211b1c9b14403732e336 owned cached verified history; evidence head
tower_ipseity.owned_memory_ids 0d5df140e6fa7235c133aa9f6f882dc1e1caf86e6b884b2c417ee886758dc56f evidence raw row and provenance verification; owned admitted ids only
tower_ipseity.owned_state_rows 03e3c171b8d0a3df0624f58035cc9dc5faa2e127df9fe200852cadb499810c23 owned latest state lines; evidence init marker
tower_ipseity._eligible_memory_entry 5183ae1d2460247bd5fe78b98be140527623ca4c3961435a97772fe9f5b5faf6 evidence source event and typed binding validation
tower_ipseity._canonical_metadata_digest 494efec22653e738206adb8d24e0f91e78a1e2968956e95c8d1faa18ff995371 evidence classification and provenance fingerprint
tower_ipseity._memory_fingerprint 4f80cc6c8715fe3645841afc33bfe7580662de40f4c1acfdfeadc2f5332847cb evidence row fingerprint
tower_ipseity.owned_events dd5d2a7770ddc0000eec62c42525c7913925c324e07254809253f495888b9446 owned commitment events; evidence SQL membership and digest
tower_ipseity.commitment_event c3f95b2aedd6f6164819ccc2a16fda9ca141546aff7efd3eaeaedfb1a2e573b1 evidence commitment source verification; owned projection
tower_ipseity.verify_tail eb5537ab01246c080663a617f18fb3b6e8b6053703a520609dc7cc9db815c5a3 evidence chain verification
tower_ipseity._verification_identity b42d110594c78e50f0a8f4eba62d1285540b68e607f5cdf40d359760cae4a368 evidence store identity
history.spreading_activation b4bd416c73f9f1162cf706e806ae0084c379f5150be93d36a0fac93685e7d3ab latent graph; owned endpoints and seeds
history.record_retrieval_audit c11edad9e671bcb496536d979b0cb17cafc486f31a356d4c0cc6d5c4f92fb8aa evidence audit write
store.meta 09e2ee60bb9bbcfc5b1ee91bb082154cc0e6062ebd3de04e2de406d225ce2e14 evidence raw metadata
store.tick ad9852205a46e66e9ee6854bd788f0c113a93164c75824834b52a864080652f7 evidence clock
store.state_version e135986871537714ec7100a46cf5bbbebb066f4b40bdb3a5834a24457964924f evidence version
store.memories_with_classification 805e1e3867ac7900c5f1ec2e16c8f4bbade6dbe31a33214775545eb5cdd3c32c evidence rows until owned-set intersection
store.canon_conflict_suppressed_memory_ids e54bcbf4c20aeca6d1d5d2b754c3f2e4e12c1eb54e0fac62cf3003b81a887fa9 evidence canon conflict exclusions
store.open_concerns ee582a3341e387c6a68ed576d9e181a27fc634f0a060a7efe5886be5807e2c0a evidence raw state; legacy unbound control only
store.open_commitments 2aa0d286000d7a55caa443635874a95843e8323c15e7a234f9d23796592b93b3 evidence raw membership; requires owned commitment
store.relationships 78518b70f199c77ec9fc2fbab89172a4c1dc3e48659bb32190c135849732db91 evidence raw state; legacy unbound control only
store.digest 6213a730f66f5385ea74c54136d96d5144128c73c95e6775184684f33cf1d14a evidence canonical integrity digest
store.connect 71b47d5c7464d3c0a18890b9ef3b73b3fac903fc63a8315a3d22db8a65d1a4bf evidence SQL connection
dream_retention.dream_accessibility 4aa9fd6b870bfca37881cb935c68ef39c669b38ced83bba6e42f92e6771f302f latent accessibility of owned candidate
""".strip().splitlines()


def check_span(source, name, expected):
    matches = [n for n in ast.walk(ast.parse(source))
               if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(matches) != 1:
        raise AssertionError("Unclassified or missing read boundary: " + name)
    actual = hashlib.sha256(ast.get_source_segment(source, matches[0]).encode()).hexdigest()
    if actual != expected:
        raise AssertionError("Changed or unclassified read boundary: " + name)


class OwnedReadRegistry(unittest.TestCase):
    def test_reviewed_scoring_and_retrieval_paths(self):
        seen = set()
        for row in REGISTRY:
            qualified, digest, classification = row.split(" ", 2)
            self.assertNotIn(qualified, seen)
            seen.add(qualified)
            self.assertTrue(classification.startswith(("owned ", "evidence ", "latent ")))
            module, name = qualified.split(".")
            with self.subTest(path=qualified):
                check_span((ROOT / (module + ".py")).read_text(encoding="utf-8"), name, digest)

    def test_charge_query_requires_classification(self):
        from doctor_lives.emotional_charge import CHARGE_SQL
        self.assertEqual(hashlib.sha256(CHARGE_SQL.encode()).hexdigest(),
                         "1589ce5a0d998bed3d1e59bc7863d4e46ca16d5f0581e8e8b530f9a8c7356758")

    def test_new_store_read_requires_classification(self):
        source = (ROOT / "cognition.py").read_text(encoding="utf-8")
        row = next(r for r in REGISTRY if r.startswith("cognition._conscious_needs "))
        digest = row.split(" ")[1]
        injected = source.replace("    def _conscious_needs(self):\n",
                                  "    def _conscious_needs(self):\n        self.store.memories()\n")
        self.assertNotEqual(source, injected)
        with self.assertRaisesRegex(AssertionError, "unclassified read"):
            check_span(injected, "_conscious_needs", digest)

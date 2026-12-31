# TIC-TAC-TALK | Minimum viable natural conversation
Jeremiah Ratican, principal investigator · Experimental computational linguistics · 30 December 2026
## Current result | Pilot 03
Start with [the protocol](PROTOCOL.md). The research freeze is c77337f51d4b26fea3847f525f37ce34edeac69d. [Pilot 01](RESULTS.md) failed. [Pilot 02](REVISION.md) at a248a2905ce126c15f7f820813fd5a61702bfd25 fixed the initial examples but missed two additional dialogues. Read each historical result with the data at that commit.

This revision introduces a shared noun phrase pattern with ten optional modifiers and allows additive fragments after a positive preference. It passes all 35 original and 27 additional turn labels in 25 visible dialogues after targeted revisions. This is regression coverage. All examples have been seen. No claim of open dialogue or minimum size. Only the original 35 were subjected to the controlled comparisons and boundary restarts. Repeated runs matched the logs. The separate 114-history witness still holds.

From this directory on Python 3.12 run the following. Evaluation regenerates arm JSONL files. No network or third-party packages required.

```sh
sha256sum -c freeze.sha256
sha256sum -c extra.sha256
python evaluate.py
python probe.py
python witness.py
python measure.py
python pilot.py < transfer.in
python pilot.py
```

On the first 35 turns alone the warm median was 7.03 microseconds, 265 parser attempts, 94 bytes maximum compact JSON and 13 MiB whole measurement process peak RSS. See resources.txt and the caveats in RESULTS.md. The reference uses unbounded strings. It has no explicit persistent last-seen location or provider plugin. It can misread a hypothetical, a negated fragment or a change of mind. The additional words cost more matching work. The visible tests cannot justify a new general grammar.

**Stop condition.** Compare transfer.in with transfer.out. The system recovers a red umbrella after a detour into jazz but cannot use the offered location. It immediately repeats the same repair. This is a missing answer path for its own question. Freeze a new independent set of volunteered, uncertain, denied and revised answers before further optimization. Compare storing just a pending object with storing an expected relation and owner. Include a matched question where a location would be irrelevant. Score the next response after the answer, not just the return to the question. Do not continue adding lexical exceptions to improve the visible score. Human sessions, physical reduction, C99 deployment and independent validation remain open.


Independent study under research/tic-tac-talk in The-Doctor-Lives. No production imports or changes. Read [the dossier](DOSSIER.md), [design and preregistration](PROTOCOL.md) and the raw recovery files alongside this note. English text only. The question is how many distinctions about the past must survive to choose a good next move. Natural conversation remains unqualified.

## Recovery notebook
Azimn/pretorius-2015 main 853b84dee286e708c7080e04e2ff82b157ed8685 is the latest indexed commit found in this search. Use Python 3.12 from its root with (cat "$T/input"; echo /quit) | python chat.py --output fresh.jsonl where T is this directory's absolute path. File 2015 captures stdout, visit.jsonl includes routes. We fetched the entry point, required Python chain and data for this path, including the five reviewed hourly sets. This was a selective checkout. Optional glob paths outside that chain may be absent. Do not assume branch parity or full distribution equivalence. First recovery attempts failed on missing resources. Only the complete eight-turn run is scored.

Prior ZIPs (sha256 in archives.txt) are private dependencies for historical replay only. From extracted pretorius73 run (cat "$T/input"; echo :quit) | python pretorius73.py. From ConversationalCommons run (cat "$T/input"; echo /quit) | python chat.py. See 73 and commons. The latter archive is named 1.4 and has comparison_1_4.json but README still says 1.0. No seeds forced in either CLI. For eliza use nltk/nltk tag 3.9.1 files nltk/chat/{util,eliza}.py in an empty directory and run python -c 'import random,sys; random.seed(73); from nltk.chat.eliza import eliza_chatbot as e; print(*[e.respond(x.strip()) for x in sys.stdin],sep="\n")' < "$T/input". This is a modern imitation.

In the two recall positions none of these four produced the requested visitor preference. The first is unambiguous. The second could require both drinks since liking coffee does not logically retract tea. Treat it as an underspecified diagnostic. '73 offers gin. 2015 routes the opening to private_life, changes speaker and eventually acknowledges thread loss. Commons indexes 47,462 categories yet repeats its friends question. Only Commons explicitly restores the book thread among these four. ELIZA asks the visitor to supply the answer. Single runs, no inferential ranking. The uncontrolled greeting and different characters preclude a policy comparison.

## Transfer evidence
Azimn/Life-Simulation-Systems-Lab research/compact-inhabitant-m1 3c31d100a789028c52511028dc8e06be65954851, cd minimal/inhabitant && sh dual.sh. Local rerun matched both committed files byte for byte (dual.csv and probes.txt). The two comparison streams measure 39,874,704 and 44,915,103 bytes. Same-policy controls matter. Under SIMPLE, removing pending work took resumptions from 426 to zero and severe events from 3791 to 6462. Removing confidence instead improved that last count to 1195. Keep a competing simpler policy. Functional 8 and social 10 each compare to a different 12-byte control. Incoming history can be dropped because this ring policy never reads it. Positive contact 52 to 57 only in social, erased back to 52. At capacity 100 worlds occupy 924 and 1124 bytes. None of these are dialogue budgets.

The separate minimal-life-p3 3f17a574a88eea45d169d7761970ae7b201e3684 registers repayment minimization. Borrow its future-behavior equivalence test. Preliminary classes are not a verified result here. The-Doctor-Lives main 798e362cdc25c6a9f6d7a13188ea1aa5767d7b1d research/minimus/engineering/TEN-ORGANS.md distinguishes synthetic tagged retention from pending 32-epoch continuous replay. Borrow provenance and restart checks. Do not import dreams or mood into generic dialogue. No MINIMUS conversation replay claimed.

## Reuse boundaries
Direct dependency candidate is pretorius-2015/topic_reachability.py at the pin above. TopicState and TopicEntry already enforce keys, permissions, recent/once exclusions and unique priority. The caller still owes actual delivered receipts. pach_commons.surface normalizes punctuation, but punctuation loss needs a question cue captured first. Compare delivered_edges and pach_turn_followthrough as reference behavior. Keep pach_reviewed_packets as an exact-trigger control only. Commons flow.propose and the existing CLI /idle event make good initiative comparators. Its governor and AIML assets are coupled, and '73's peer store accumulates history. Neither qualifies as byte-sized context. Keep these as separate executables pending license review. No private banks redistributed.

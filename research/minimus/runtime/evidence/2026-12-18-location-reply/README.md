# Current-room answer inside authenticated reply custody

Base: `6cf3778903bcda29e2a05acb77a1675d27543a6e`.
Certified reference: `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.
Original Tower: `2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.

A direct location question now pairs with an owned current observation
whose first sentence names one of the five actual provider locations.
It does not infer from a visitor's quoted words, earlier room memory or
private context. A second first-person room claim in the same observation
suppresses the answer. The existing question span flags, eligibility,
contact choice, ACK and cold replay still govern delivery. There is no new
authority, conversational retrieval engine or model.

The fixed phrase table deliberately composes a new answer from a
provider-defined location, not a visitor's text. The lookup authoring
idea is contextual gating: [Wallace's ALICE examples](https://github.com/drwallace/aiml-en-us-foundation-alice/blob/06bf75be7749424de9a3239958cca8e3fe2340eb/that.aiml)
(GPL notice in that file) bind otherwise ambiguous text to the previous
turn, and [Wilcox's ChatScript manual](https://github.com/ChatScript/ChatScript/blob/master/WIKI/ChatScript-Basic-User-Manual.md)
describes keeping a rejoinder local to its preceding rule
([MIT license](https://github.com/ChatScript/ChatScript/blob/master/license.txt)).
Here the relevant context is instead the same actor's signed question
and the current verified world observation.
[Cerf's PARRY transcript](https://www.rfc-editor.org/rfc/rfc439.html)
and [CMU's archival listing](https://www.cs.cmu.edu/Groups/AI/areas/classics/parry/0.html)
were checked as historical context, not a basis for clinical acting or
a grant to reuse source. No donor text or code was copied.
No audiovisual film review or human voice qualification is claimed.

GCC 14.2, strict C99. Unit controls: baseline 75/80, candidate 80/80.
The baseline failed all five room answers; the candidate retained
unknown-place, conflicting-location, reported-speech, stale, unowned and
protected-context abstentions. The signed two-speaker fixture uses
controlled utterances and offers, but runs the actual native acquisition,
reservation, written emission, authenticated ACK and cold replay.
An initial ordering made Rosa's question legitimately deferred; the test
then put her question second and required eligibility on both arms without
bypassing the selector. With that order the baseline prepared uncertainty
and failed before delivery; the candidate wrote and acknowledged
“My laboratory.” to Rosa while Henry's unrelated question remained
unresolved. The existing full native acquisition suite exited 0.
This is not live open-ended dialogue or natural contact selection.

From the runtime directory in a standard build environment:

```sh
make all controls
python test_reply_custody.py certified_situated.h --helper certified_reply.h
python test_native_tower_acquisition.py --root "$CERTIFIED" --tower "$TOWER" \
  --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault \
  --out /tmp/location-acquisition
```

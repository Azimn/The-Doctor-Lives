# Grounded opening in the actual Tower

On the isolated candidate, Pretorius now writes “Rosa, what brings you to the tower today?” when opening a neutral conversation with a physically present Rosa Brandl. Baseline wrote “Good day. What brings you to the tower today?” at the same observed library encounter. Both independently executed sleep, move to library, read and converse using the actual pinned Tower. The observation source ID and SHA-256 of its full text matched across arms. Control stages a physical visit through the original world store without inserting events or selecting an action.

The name requires both the exact affirmative presence sentence from the owned current Tower observation and the selected signed converse offer naming Rosa. Previously accepted generic and addressed questions both count for repetition inhibition, but only after authenticated delivery and owned self-perception. Existing condition and experience-report lines are unchanged. This mapping is specific to the original Tower’s Rosa action, not arbitrary visitor identification or a new routing permission. The local written transcript is the real sink exercised here; this does not prove network delivery to a separate person or audible speech.

The later line from Rosa (“Coal by weight, Doctor. The old account needs no ceremony.”) came from the original Tower. It is the same in both runs, is not a reply authored in response to our new wording, and does not create an open direct-question record. Do not count the pair as adaptive conversation or Expression completion.

## Reproduce

Build strict C99 `minimus-lifecycle` on this branch and on parent `66b8459b67d66608abe967104da8c21bf8d58e07`. Use each checkout’s own Python test, the original Python host `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0` with original dependencies and Tower source `Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff`:

```sh
python test_expression_question_history.py
python test_autonomous_tower_life.py --expression-assembly --cycles 24 \
  --root /path/to/original-python-source --tower /path/to/tower-source \
  --exe build/minimus-lifecycle --out /path/to/new-output-folder
```

The existing question-history emulation passes its earlier intact/lesion/sham/restored tests and eight receipt controls, and now also verifies inhibition after the acknowledged named opener. Both executed assembly runs passed the existing ACK and cold replay checks; no models were invoked.

A separate 16-cycle native run (`--prospective-life --cycles 16`) checked repeat behavior against the actual written sink. Run `python evidence/2026-12-17-tower-named-contact/check_repeated_contact.py OUTPUT_FOLDER` after the host finishes. The named question was delivered once, with no fallback to repeating the generic version of the question. The later stock greeting still repeated, as shown in `repeated-contact.json`. That is a remaining conversational defect, not a passed conversation quality gate.

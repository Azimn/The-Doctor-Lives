# Stop a lab recall reply from adding “I said” on every turn

The preceding local test wrote “I said, I said, You asked, ‘Is the kettle
cold?’” after repeated recall. Now the first callback adds the contextual
lead-in, and subsequent callbacks preserve an already framed reply exactly.
No words are stripped from the source. Every turn still validates the
most recent actual written receipt, its digest and its recipient.

The certified waking suite alternates the two supported follow-up phrasings
across three newly started terminal processes. It explicitly approves each
new reply, checks actual file bytes, verifies source receipt advancement,
keeps the other speaker's question pending and checks that the original
files and all five receipt rows remain. Run the ordinary
`test_certified_waking.py` suite with the baseline Python package on
`PYTHONPATH`.

This correction improves a bounded lab path. It is not open-ended
conversational quality, Tower wiring or Expression completion.

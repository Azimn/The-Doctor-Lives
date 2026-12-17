# Local written delivery for certified MINIMUS lab replies

This extends the disposable lab console, not the live Tower. The native
binary first proposes the exact sourced recall reply and the console prints
its UTF-8 SHA-256. Nothing is sent on intake. A separate invocation with an
approved actor, event ID and digest rechecks the current native proposal and
writes its bytes to an exclusive local file sink. The established speech
journal then attests the write; native import and self-hearing close only
the matching actor's pending question.

From the runtime directory, with `doctor_lives` and its dependencies on
`PYTHONPATH`, use the proposal from `lab_visitor_turn.py`:

```sh
python lab_deliver_reply.py --exe build/minimus-lifecycle --db LAB.sqlite3 \
  --actor 'Henry Frankenstein' --event QUESTION_EVENT_ID --sha256 PROPOSAL_SHA256 \
  --output NEW_PRIVATE_DIRECTORY
```

Use one operator, one disposable certified lab cartridge and a private local
directory. Existing output directories are always refused. If the process
fails after creating the directory, inspect the file, journal and native
receipt before any attempted reconciliation. Do not attempt delivery into
another directory on an uncertain write. This is not a cross-process
transaction and does not certify human receipt, natural conversation,
Tower wiring, or any additional completed organ.

The certified waking suite drives the operator-facing entry point. It
checks wrong actor, stale event and wrong digest without mutation, verifies
the exact file contents and other actor's unchanged pending question, and
rejects cold reapproval both in place and in a new directory.

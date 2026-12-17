# Local terminal for the certified MINIMUS dialogue lab

`lab_visitor_turn.py` takes one typed UTF-8 line from stdin, puts it through an already enrolled local auditory source, and prints the native entry receipt and any read-only proposal for **that exact event**. The Python adapter does not generate dialogue, edit the SQLite store directly, grant authority to send a reply, or infer who is speaking. The trusted local test operator identifies the character playing the visitor. The input must be a single line.

The certified waking suite builds a disposable lab cartridge and exercises this public script across six separate processes with two returning visitors and one new visitor. It writes `expression-console.sqlite3` and the temporary fixture's `expression-console.key` in the test output directory. The latter is not a production credential. Example after the suite:

```sh
printf '%s\n' 'What did I ask you before?' |
  python lab_visitor_turn.py --exe build/minimus-lifecycle \
    --db /path/to/test-output/expression-console.sqlite3 \
    --source ear --keyfile /path/to/test-output/expression-console.key \
    --actor 'Henry Frankenstein'
```

Run only against a disposable certified laboratory cartridge with its enrolled source. Do not share its 32-byte binary key, network this operator interface, or run concurrent turns against the same copy. An accepted turn persists even when the current input produces no proposal. A later transport error is not a rollback guarantee. This adapter is not live Tower ingress or an unattended assistant.

See the [certified waking reproduction](../2026-12-17-native-visitor-question-resume/README.md).

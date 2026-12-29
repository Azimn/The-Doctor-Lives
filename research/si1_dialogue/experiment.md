# Does a larger renderer help Pretorius?

December 29, 2026. Research branch only. Run bash reproduce_hybrid.sh from a clean checkout of this directory with the Python dependencies installed. The scripts use the pinned archives in that file and the same MINIMUS native recall executable as the first pilot. The model is unmodified HuggingFaceTB/SmolLM2-135M-Instruct, 134,515,008 parameters. SHA-256 digests are in smol.sha256. No training or production state changes.

## Design

Each pair in probes.py begins with a question about a hidden fact, except the arithmetic pair. Five second questions supply a correction and one asks a related problem. Six cases and a single deterministic decode are insufficient to infer general performance. The same six facts were available to native ranking, which returned one report per scenario. The report was deliberately held stale for the second turn. Every language model arm retained its own preceding answer. Greedy generation was capped at 48 tokens.

The offline control runs the primary pretorius-2015 chat.py build in a separate visitor session per scenario. It receives the fact as an utterance, then both questions. It has no privileged access to the ranked report. The 2015 plus memory condition gives the renderer the selected report plus the actual offline draft. The offline engine hears its own prior answer, not the generated revision. That is a limitation of this replay.

The six-organ condition uses the canonical SixOrganRuntime preview from The Doctor Lives. Each fresh brain ingests all six reports as visitor input. It ingests each visitor question, runs cognition and exports its complete render_request. We append this JSON to the same one-report prompt as the memory-only arm. No private brain store is exported. This tests the extra prompt as a whole, including its length, identities, multiple reports and rules. It does not test every organ independently, feed the generated reply back into the brain, or combine all ten MINIMUS organs with the separate 2015 engine. The two branches are distinct comparisons. Runtime state can vary across reruns.

The separate everyday_results.json probe compares 12 next replies on four scripts with identical prior offline history, with or without the current draft. These are paired continuations, not free-running conversations. The cap is 36 tokens.

## Results

| Condition | Initial target present | Follow-up target present |
| --- | ---: | ---: |
| Offline 2015 | 0/6 | 0/6 |
| SmolLM2 alone | 0/6 | 3/6 |
| SmolLM2 with ranked report | 5/6 | 4/6 |
| SmolLM2 with report and 2015 draft | 6/6 | 3/6 |
| SmolLM2 with report and six-organ request | 6/6 | 1/6 |

Exact word or numeral presence is a coarse diagnostic. It misses singular rose for roses and accepts invented details alongside a correct weekday. Both 2015 and memory-only variants had nine hits overall. The longer prompt retained superseded details on the second turn. All three report variants reused 56 for seven times nine. The draft-conditioned envelope reply invented unseen contents, then denied knowing them. Keep this out of production. A useful next control would update the selected report before rendering and hold the renderer and question constant. The earlier SI1 run used a different system prompt and decoding format, so this is not a controlled model-size effect.

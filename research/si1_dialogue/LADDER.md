# Pretorius 2015 renderer comparison

The 360M checkpoint is the smallest candidate worth carrying to another trial on attributed recall. All six accepted changes use the same construction. An ordinary template can do this too. No general improvement over offline delivery is established.

## Reproduction

In a clean directory from this branch, install llama-cpp-python 0.3.38 with Python 3.12. Run bash ladder.sh, python review_ladder.py and python guarded.py 1.7B 360M 135M. The source archive, SmolLM2 Instruct revisions and GGUF Q4_K_M hashes are pinned. No fine-tuning. Four CPU threads for the main comparison, three for the later guarded test. The two prompt experiments overlapped in execution. Timings include contention. See decisions.json and the three evidence JSON files keyed by output filename.

The pinned offline Pretorius engine decides first. RecollectionVisit handles the first eight inputs, including two participants, a stranger and a theatre exchange. NoticeCorrectionVisit handles the final eight as a distinct specialist, not the default router. The models get either the visitor line and chosen response (render), or just the response and a changed editing instruction (solo). This comparison confounds instruction and available context. Each generation is independent. No model response is committed to memory. This tests rephrasing of already verbalized decisions, not generation from raw intentions or the full MINIMUS host.

## Findings

| Size | Visitor labels emitted with two-sided prompt | Exact copies solo | Solo recall proposals accepted on new items |
| --- | ---: | ---: | ---: |
| 1.7B | 14/16 | 4/16 | 6/6 |
| 360M | 2/16 | 6/16 | 6/6 |
| 135M | 3/16 | 6/16 | 0/6 |

The solo prompt removed all literal Visitor labels. This is a formatting check only. At index 7 the largest model turned a question about the visitor's theatre habits into a statement about itself. The middle model preserved that question, but answered the book question at index 1 from the wrong perspective. The smallest model changed the borrower at indices 3 and 4. Inspect the raw outputs for meaning and fluency. No blinded naturalness judgment was made.

## Narrow delivery experiment

After inspecting the main results, test six new noun phrases. Each participant first reports borrowing a pencil and then corrects it. Use a new visit with shared offline memory. Only a retrieved, attributed borrowing report can enter the paraphraser. Accept a full match of a small set of attributed forms with the exact item. Keep the source on wording mismatch. An unknown seventh participant bypasses generation. Four negative checks reject wrong actor, lost attribution, wrong object and additional content. Every model configuration therefore preserves all seven final decisions, including the offline fallback. The validator is specific to this report pattern. The candidate is a research replay without delivery receipts, timeout handling or live integration.

Next compare offline wording, deterministic variations and the 360M model on new multi-turn topics with blinded ratings for naturalness. Test whether the renderer adds value before expanding its role.

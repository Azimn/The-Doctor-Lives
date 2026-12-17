# Expression: keep an attributed wh-question separate from quoted testimony

Base `bb4b26478dffe2315700f91f9ec1762f3bfc06ce`. Before, the native lifecycle treated “The flask was sealed.” followed by “Where is Edith’s flask?” as a single mixed quote/question span. Expression uses the spans from authenticated audible ingress to bind a visitor's question, so quoted words then traveled with the question.

Expand the existing question-head grammar with common wh forms and explicit contractions. Keep the existing outer quote, whitespace, and unquoted question-mark requirements; do not add an inference or factual authority. The original bytes of the visitor's utterance remain the observed record.

- Compile unmodified and candidate native lifecycle executables with `make all controls`. Compare them through their public `dialogue-moves` command using `python evidence/2026-12-17-wh-question-attribution/compare_cli.py BASELINE_EXE CANDIDATE_EXE`. All 29 preceding structural fixtures remain unchanged. Eight newly exercised direct questions that glued to the quotation now separate; three negative controls remain unchanged. Candidate structural results were 40/40 and all nine parser refusals passed.
- The signed cartridge fixture attaches the new question to Rosa only, verifies exact bytes and same-actor supersession, checks Henry's intention wasn't touched, and rejects a signed packet replay. Run `test_certified_waking.py` against reference `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`. For this execution the unavailable GNU time wrapper was replaced in a scratch copy only; no assertions were changed. Local GCC C99 used vendored PCRE2 and system SQLite 3.46.1 with the available 3.50.4 headers. No Clang, timing or embedded-target claim.
- Lexical boundaries and intake only. No reply generated, no change in authority or real visitor behavior proved, no donor integration, and no release or merge.

Fresh signed cartridge result: baseline failed on the mixed span; candidate completed all 554 checks. See authenticated-result.json for exact readback.

# VoiceBox: shared linguistic adapter

This workbench is not a third cognitive architecture. Parent ANIMUS research commit:
9ff71ba93795548b3f429d62bda8dcf505e3e533. The existing brain, Synthetic Ipseity,
turn journal, speech journal, and canonical state remain authoritative.

## Try the Python adapter

Install the parent runtime and its pinned donor as usual, start local Ollama
and pull a capable model. Use a disposable research state:

    python -m doctor_lives.voicebox --state voicebox-state --model qwen3:8b --say "Perhaps nature has a monopoly on beginnings."
    python -m unittest discover -s tests -p test_voicebox.py -v

Model is explicitly selected; 768 output tokens are available by default,
with adjustable temperature, seed, context and output budget. On interrupted
delivery, resume with the same model and settings. The existing host journal
retains prepared speech and acknowledged emission, not a second memory store.
Do not point the experimental command at production state.

## Portable interface

Input: UTF-8 source-admitted first-person narrative, supplied by the owning
runtime. Output: UTF-8 proposed spoken words. Transport: bounded JSON over
loopback Ollama /api/generate. The model has no direct world, memory, motor,
identity, tool or state authority. The owning runtime retains output validation
and acknowledged self-expression. A C99 host can implement the same transport
or invoke a separate process; no Python object or database is part of the
adapter interface. A native port is not yet implemented.

## Evidence and limitations

This initial implementation enables a more capable model and greater expressive
freedom at the existing renderer seam; it does not demonstrate that upstream
cognition has improved. Existing first-person governor remains enabled and may
replace otherwise natural utterances with its fallback. No silent-turn support
or new cognitive reasoning loop is implemented. Quoted data and a system message
do not guarantee confidentiality, prompt-injection resistance or factual accuracy.
Live model comparisons and blinded human judgments remain required.

Compare identical admitted frames using the old renderer and VoiceBox on the
same model, then compare model capability independently. Record raw and delivered
responses separately, including fallback, novelty, relevance, character voice,
reasoning quality, attribution, privacy and latency. Add a strong character-only
baseline and holdout prompts. Do not equate eloquence with brain-owned thought.

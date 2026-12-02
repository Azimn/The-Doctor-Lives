"""Offline, bounded learning of individual linguistic habits.

Profiles encode style only, not knowledge, intentions or identity authority.
Use authorized, reviewed samples of the target speaker, not visitor text,
private memories, or unreviewed generated responses. No online self-training.
"""
from collections import Counter
import argparse
import json
import re
from pathlib import Path
import unicodedata

SCHEMA = "voicebox-style-v1"
MAX_SAMPLES = 4096
MAX_SAMPLE_BYTES = 8192
MAX_PROFILE_BYTES = 4096
_ID = re.compile(r"[A-Za-z0-9_.-]{1,64}\Z")
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)
_ORIGINS = {"authored_dialogue", "approved_speaker_sample", "reviewed_utterance"}


def _counts(samples, voice_id):
    words, pairs = Counter(), Counter()
    sentences = turns = contractions = questions = total = 0
    for sample in samples:
        turns += 1
        if turns > MAX_SAMPLES:
            raise ValueError("Sample limit exceeded")
        if (not isinstance(sample, dict) or sample.get("speaker_id") != voice_id
                or sample.get("origin") not in _ORIGINS
                or sample.get("approved_for_style") is not True):
            raise ValueError("Explicitly approved, speaker-bound sample required")
        text = sample.get("text")
        if not isinstance(text, str) or not text.strip() or len(text.encode("utf-8")) > MAX_SAMPLE_BYTES:
            raise ValueError("Invalid sample text")
        if any(unicodedata.category(c) == "Cc" and c not in "\n\t\r" for c in text):
            raise ValueError("Control characters in sample")
        tokens = [w.casefold().replace("’", "'") for w in _WORD.findall(text)]
        tokens = [w for w in tokens if len(w.encode("utf-8")) <= 40]
        words.update(tokens)
        for sentence in re.split(r"[.!?;\n]+", text):
            terms = [w.casefold().replace("’", "'") for w in _WORD.findall(sentence)]
            pairs.update(" ".join(pair) for pair in zip(terms, terms[1:])
                         if len(" ".join(pair).encode("utf-8")) <= 64)
            sentences += bool(terms)
        total += len(tokens)
        # Count common 's contractions, but not arbitrary noun possessives.
        contractions += sum(bool(re.search(r"(?:n't|'re|'ve|'ll|'d|'m)$|^(?:he|she|it|that|this|there|here|what|who|where|when|why|how|let)'s$", w)) for w in tokens)
        questions += text.count("?")
    if not turns or not total:
        raise ValueError("Nonempty approved corpus required")
    return words, pairs, (turns, total, sentences, contractions, questions)


def learn_profile(voice_id, samples, reference_id, reference):
    """Contrast approved speaker samples with a separate generic reference.

    Smoothed frequency ratios distinguish vernacular from common vocabulary.
    Returned cues remain candidate style data, never statements of fact.
    """
    if not isinstance(voice_id, str) or not _ID.fullmatch(voice_id):
        raise ValueError("Invalid voice identifier")
    if not isinstance(reference_id, str) or not _ID.fullmatch(reference_id) or reference_id == voice_id:
        raise ValueError("Distinct reference identifier required")
    w, p, stats = _counts(samples, voice_id)
    rw, rp, _ = _counts(reference, reference_id)
    turns, total, sentences, contractions, questions = stats
    def distinctive(target, background, limit):
        t, b = sum(target.values()), sum(background.values())
        def rank(k):
            return ((target[k]+1)*(b+len(target)+len(background)) /
                    ((background[k]+1)*(t+len(target)+len(background))))
        return sorted((k for k in target if target[k]>=2 and rank(k)>1.25),
                      key=lambda k: (-rank(k), -target[k], k))[:limit]
    return {"schema": SCHEMA, "voice_id": voice_id, "sample_count": turns,
            "word_count": total,
            "words_per_sentence_x100": 100*total//max(1,sentences),
            "contractions_per_1000_words": 1000*contractions//total,
            "questions_per_100_turns": 100*questions//turns,
            "vernacular": distinctive(w,rw,16), "phrasing": distinctive(p,rp,8)}


def encode_profile(profile, voice_id):
    """Validate and serialize a bounded portable profile; fail on wrong speaker."""
    fields = {"schema", "voice_id", "sample_count", "word_count",
              "words_per_sentence_x100", "contractions_per_1000_words",
              "questions_per_100_turns", "vernacular", "phrasing"}
    if (not isinstance(profile, dict) or set(profile) != fields
            or profile["schema"] != SCHEMA or profile["voice_id"] != voice_id
            or not isinstance(voice_id,str) or not _ID.fullmatch(voice_id)):
        raise ValueError("Invalid or mismatched style profile")
    for k in fields - {"schema","voice_id","vernacular","phrasing"}:
        if type(profile[k]) is not int or not 0 <= profile[k] <= 2**31-1:
            raise ValueError("Invalid style statistic")
    for k, limit, width, count in (("vernacular",16,40,1),("phrasing",8,64,2)):
        items = profile[k]
        if not isinstance(items,list) or len(items)>limit:
            raise ValueError("Style cue budget exceeded")
        for item in items:
            if (not isinstance(item,str) or len(item.encode("utf-8"))>width
                    or len(item.split(" "))!=count
                    or not all(_WORD.fullmatch(w) for w in item.split(" "))):
                raise ValueError("Invalid lexical cue")
    result = json.dumps(profile, ensure_ascii=False, sort_keys=True, separators=(",",":"))
    if len(result.encode("utf-8")) > MAX_PROFILE_BYTES:
        raise ValueError("Style profile exceeds native budget")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice-id", required=True)
    parser.add_argument("--samples",type=Path,required=True)
    parser.add_argument("--reference-id",required=True)
    parser.add_argument("--reference",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    def rows(path):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if len(line.encode("utf-8"))>32768:
                    raise ValueError("Corpus record exceeds budget")
                if line.strip():
                    yield json.loads(line)
    profile=learn_profile(args.voice_id,rows(args.samples),args.reference_id,rows(args.reference))
    args.out.write_text(encode_profile(profile,args.voice_id)+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()

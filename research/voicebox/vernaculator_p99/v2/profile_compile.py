"""Offline VNP2 projection of validated VoiceBox JSON and optional VNP1 bytes.

No training or runtime dependency is added to native Vernaculator. Run from
repository root so doctor_lives.voice_style is importable.
"""
import argparse
import json
from pathlib import Path
import struct

from doctor_lives.voice_style import encode_profile

STATS = ("sample_count", "word_count", "words_per_sentence_x100",
         "contractions_per_1000_words", "questions_per_100_turns")


def compile_profile(profile, voice_id, revision, legacy=None):
    encode_profile(profile, voice_id)
    if type(revision) is not int or not 0 < revision <= 0xffffffff:
        raise ValueError("Invalid profile revision")
    stats = tuple(profile[k] for k in STATS)
    if not (1 <= stats[0] <= 4096 and stats[1] and stats[2] and stats[3] <= 1000):
        raise ValueError("Invalid style statistics")
    legacy = b"VNP1" + bytes(48) if legacy is None else legacy
    if type(legacy) is not bytes or len(legacy) != 52 or legacy[:4] != b"VNP1":
        raise ValueError("Invalid VNP1 profile")

    def field(text, width):
        raw = text.encode("utf-8")
        if len(raw) >= width or b"\0" in raw or any(c < 32 or c == 127 for c in raw):
            raise ValueError("Invalid profile field")
        return raw.ljust(width, b"\0")

    out = b"VNP2" + struct.pack("<6I", revision, *stats) + field(voice_id, 65)
    for key, count, width in (("vernacular", 16, 41), ("phrasing", 8, 65)):
        values = profile[key]
        out += b"".join(field(v, width) for v in values)
        out += bytes((count - len(values)) * width)
    out += legacy
    assert len(out) == 1321
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", type=Path, required=True)
    p.add_argument("--voice-id", required=True)
    p.add_argument("--revision", type=int, required=True)
    p.add_argument("--legacy", type=Path, help="Approved VNP1 for the same speaker; host verifies attribution")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    profile = json.loads(a.profile.read_text(encoding="utf-8"))
    a.out.write_bytes(compile_profile(profile, a.voice_id, a.revision,
                                      a.legacy.read_bytes() if a.legacy else None))


if __name__ == "__main__":
    main()

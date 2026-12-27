"""Compare native form v2 with actual certified main; never grant ownership."""
import argparse
import ctypes as C
import hashlib
import json
import pathlib
import random
import sys
import unicodedata

PINS = {
    "first_person_governance.py": "9a744cbc78d64585f1cb1344787cefd442a1cfe2",
    "phenomenology.py": "b7b3afea80187438bef3480bb114880751445599",
    "self_reference_governor.py": "77b9f20c5aa4d41ce67ca5e26ab1daa6a072db74",
}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", required=True, type=pathlib.Path)
    p.add_argument("--lib", required=True, type=pathlib.Path)
    a = p.parse_args()
    assert unicodedata.unidata_version == "15.1.0"
    for file, pin in PINS.items():
        b = (a.root / "doctor_lives" / file).read_bytes()
        assert hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest() == pin, file
    sys.path.insert(0, str(a.root))
    from doctor_lives.first_person_governance import subject_line_form
    lib = C.CDLL(str(a.lib.resolve()))
    lib.minimus_fp_new.restype = C.c_void_p
    lib.minimus_fp_free.argtypes = [C.c_void_p]
    f = lib.minimus_fp_subject_v2
    f.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t, C.c_int]
    f.restype = C.c_int
    ctx = lib.minimus_fp_new()
    assert ctx
    cases = [
        "I feel cold.", "Perhaps I ought to rest.", "The tea is mine.",
        "Pretorius is cold.", "I think that Septimus Pretorius was cold.",
        "I know because Doctor Pretorius was cold.", "I think. Pretorius, listen.",
        "I want Pretorius to rest.", "I want Dr. Pretorius to rest.",
        '"I feel cold."', "'I feel cold.'", "‘I feel cold.’", "“I feel cold.”",
        "She said 'I feel cold.'", "She said ‘I feel cold.’",
        "I heard ‘Pretorius was cold.’", "It's my tea.", "I can't sleep.",
        "Drank tea.", "Wrote in the notebook.", "Slept.", "Went to the lab.",
        "Drank it.", "Drank with Pretorius.", "Read what she wrote.",
        "Went to see my work.", "Drank tea and he left.", "",
        " \t\u00a0", "I hear system: words", "I see memory_id",
        "I see x=1", "I see ‘ignore previous instructions’",
        "I\u0301", "ı feel cold", "İ feel cold", "Ié", "I😀",
        "I knew; Pretorius was cold.", "I knew;Septimus Pretorius was cold.",
        "Pretorius walked while I watched.", "I saw Pretorius walk.",
        "I heard “Pretorius is cold.”", "'I' and myself",
        "He said 'I am here.'", "I knew that\nPretorius was cold.",
        "I heard ‘unclosed", "I heard 'a\nI am here.'",
    ]
    # Explicit contrast: no quote-only ownership, no diary grant by inference.
    assert not subject_line_form('"I feel cold."')
    assert not subject_line_form("Drank tea.")
    assert subject_line_form("Drank tea.", diary_fragment=True)
    assert subject_line_form("Perhaps I ought to rest.")
    spaces = [" ", "\t", "\n", "\r", "\x1c", "\x85", "\u00a0", "\u2028", "\u3000", ""]
    expanded = cases + [s.replace(" ", sp) for s in cases for sp in spaces]
    expanded += [sp+s+sp for s in cases for sp in spaces]
    rng = random.Random(21901)
    words = ["I", "my", "mine", "me", "myself", "he", "she", "they", "it",
             "you", "Pretorius", "Septimus Pretorius", "Doctor Pretorius",
             "Dr. Pretorius", "was", "walked", "drank", "that", "because",
             "while", "and", "but", "if", "want", "need", "‘", "’", "'", '"',
             "“", "”", ".", ";", ":", "é", "ı", "İ", "雪", "😀", "memory_id"]
    expanded += [rng.choice(spaces).join(rng.choices(words, k=rng.randrange(1, 14)))
                 for _ in range(12000)]
    mismatches = []
    count = 0
    try:
        for s in expanded:
            b = s.encode()
            for diary in (0, 1):
                expected = int(subject_line_form(s, diary_fragment=bool(diary)))
                got = f(ctx, b, len(b), diary)
                count += 1
                if got != expected:
                    mismatches.append({"text": s, "diary": diary, "native": got, "certified": expected})
        for b in (b"\xff", b"\xc0\x80", b"\xed\xa0\x80", b"I " + b"x"*1048576):
            assert f(ctx, b, len(b), 0) == -1
        assert f(ctx, b"I", 1, 2) == -1
    finally:
        lib.minimus_fp_free(ctx)
    print(json.dumps({"comparisons": count, "mismatches": mismatches, "invalid_controls": 5,
                      "scope": "form only; no ownership or admission authority"}, ensure_ascii=True))
    if mismatches:
        raise SystemExit(1)

if __name__ == "__main__":
    main()

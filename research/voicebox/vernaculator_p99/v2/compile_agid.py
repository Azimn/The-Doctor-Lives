"""Offline AGID 2016.01.19 verb-table compiler; no runtime Python dependency."""
import argparse
import hashlib
import json
from pathlib import Path
import re

WORD = re.compile(r"[a-z]{1,40}\Z")
ENTRY = re.compile(r"([a-z]{1,40}) V: (.+)\Z")
MAX_ENTRIES = 8192
MAX_INPUT = 32 * 1024 * 1024


def compile_rows(text):
    """Accept only unambiguous, unmarked ordinary verb paradigms."""
    rows = {}
    conflicts = set()
    skipped = 0
    for line in text.splitlines():
        match = ENTRY.fullmatch(line)
        if not match:
            continue
        lemma, inflections = match.groups()
        forms = inflections.split(" | ")
        if (lemma in {"be", "wit"} or len(forms) not in (3, 4)
                or not all(WORD.fullmatch(form) for form in forms)):
            skipped += 1
            continue
        record = (lemma, forms[-1], forms[0])
        if lemma in rows and rows[lemma] != record:
            conflicts.add(lemma)
        rows[lemma] = record
    result = [rows[k] for k in sorted(rows) if k not in conflicts]
    if not result or len(result) > MAX_ENTRIES:
        raise ValueError("Empty or oversized verb table; curate the source first")
    return result, skipped + len(conflicts)


def emit(rows):
    return "".join('    {"%s","%s","%s"},\n' % row for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("header", type=Path)
    parser.add_argument("--sha256", required=True, help="Expected pinned source SHA256")
    args = parser.parse_args()
    with args.source.open("rb") as stream:
        data = stream.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT or hashlib.sha256(data).hexdigest() != args.sha256.lower():
        raise ValueError("Source size or digest mismatch")
    rows, skipped = compile_rows(data.decode("utf-8"))
    args.header.write_text(emit(rows), encoding="ascii")
    print(json.dumps({"entries": len(rows), "ambiguous_skipped": skipped,
                      "source_sha256": args.sha256.lower(),
                      "header_bytes": args.header.stat().st_size}, sort_keys=True))


if __name__ == "__main__":
    main()

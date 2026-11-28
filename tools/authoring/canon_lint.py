"""Authoring-only lint for the pinned Pretorius canon. Never loaded by runtime."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

VOCABULARY = Path(__file__).with_name('critic_vocabulary_v1.json')


def blob_sha(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def inspect_records(records, vocabulary):
    """Return all findings including exact approved exceptions, without editing."""
    terms = tuple(vocabulary['terms']) + tuple(vocabulary['review_terms'])
    pattern = re.compile(r'\b(?:' + '|'.join(re.escape(t) for t in sorted(terms, key=len, reverse=True)) + r')\b', re.I)
    def identity(item):
        return (item['event_id'], item['term'].casefold(), item['start'], item['end'], item['memory_text_sha256'])
    approved = {identity(item): item for item in vocabulary['approved_exceptions']}
    seen = set()
    findings = []
    for record in records:
        text = record['memory_text']
        digest = hashlib.sha256(text.encode()).hexdigest()
        for match in pattern.finditer(text):
            hit = {'event_id': record['event_id'], 'term': match.group().casefold(),
                   'start': match.start(), 'end': match.end(), 'memory_text_sha256': digest,
                   'context': text[max(0, match.start()-100):match.end()+100]}
            key = identity(hit)
            exception = approved.get(key)
            hit['approved'] = exception is not None
            if exception:
                hit['approval'] = exception['approval']
                seen.add(key)
            findings.append(hit)
    return {'events': len(records), 'findings': findings,
            'unapproved_hits': sum(not x['approved'] for x in findings),
            'missing_approved_exceptions': [approved[k] for k in sorted(set(approved)-seen)]}


def scan(path, vocabulary):
    raw = Path(path).read_bytes()
    expected = vocabulary['canon']
    if blob_sha(raw) != expected['git_blob_sha1']:
        raise PermissionError('Unverified canonical source blob')
    records = [json.loads(line) for line in raw.decode('utf-8').splitlines()]
    if len(records) != expected['expected_events'] or len({r['event_id'] for r in records}) != len(records):
        raise PermissionError('Canonical cardinality or identity mismatch')
    report = inspect_records(records, vocabulary)
    report['canon_blob'] = blob_sha(raw)
    if Path(path).read_bytes() != raw:
        raise PermissionError('Canonical source changed during lint')
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('canon', type=Path)
    ap.add_argument('--audit', type=Path)
    args = ap.parse_args()
    report = scan(args.canon, json.loads(VOCABULARY.read_text(encoding='utf-8')))
    encoded = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if args.audit:
        args.audit.write_text(encoded, encoding='utf-8')
    print(encoded, end='')
    return int(bool(report['unapproved_hits'] or report['missing_approved_exceptions']))


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env bash
set -euo pipefail
d="$1"; check="$2"; exe="$3"; out="$4"; epoch=minimus-autonomous-life
for i in $(seq 1 100); do [ -x "$exe" ] && [ -d "$d/off/same-input-topic/same-delivered-unfiltered" ] && break; sleep 2; done
mkdir "$out"
for mode in wrapper-off wrapper-on nested wrong-actor compound; do
 f="$out/$mode"; mkdir "$f"
 cp "$d/off/same-input-topic/native.sqlite3" "$f/native.sqlite3"
 q="Are you tired?"; [[ "$mode" == nested ]] && q="Rosa asked, ‘Are you tired?’"
 [[ "$mode" == compound ]] && q="Are you tired? Are you hungry?"
 python "$check" "$exe" "$f/native.sqlite3" "$epoch" "$d/source.key" "$q" "I am not tired." "Henry Frankenstein" "$mode" > "$f/result.json" 2> "$f/error" &
done
wait
for f in "$out"/*; do echo "$f"; cat "$f/result.json"; tail -8 "$f/error"; done

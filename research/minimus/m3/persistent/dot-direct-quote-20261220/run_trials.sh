#!/usr/bin/env bash
set -euo pipefail
d="$1"; check="$2"; exe="$3"; out="$4"; epoch=minimus-autonomous-life
for i in $(seq 1 100); do [ -d "$d/off/same-input-topic/same-delivered-unfiltered" ] && break; sleep 2; done
[ -d "$d/off/same-input-topic/same-delivered-unfiltered" ]
mkdir "$out"
for i in 1 2 3 4; do
 case "$i" in
 1) q="Is the flask sealed?"; b="I am not tired.";;
 2) q="Are you tired?"; b="I feel worn out.";;
 3) q="Are you tired?"; b="I am not tired.";;
 4) q="Are you tired?"; b="I am not tired.";;
 esac
 actor="Henry Frankenstein"; [[ "$i" == 4 ]] && actor="Rosa Brandl"
 f="$out/case-$i"; mkdir "$f"
 cp "$d/off/same-input-topic/native.sqlite3" "$f/native.sqlite3"
 python "$check" "$exe" "$f/native.sqlite3" "$epoch" "$d/source.key" "$q" "$b" "$actor" > "$f/result.json" 2> "$f/error" &
done
wait
for f in "$out"/case-*; do echo "$f"; cat "$f/result.json"; tail -8 "$f/error"; done

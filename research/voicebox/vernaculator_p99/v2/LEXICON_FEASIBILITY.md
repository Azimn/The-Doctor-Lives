# V2 increment 02: compiled lexical resources, first feasibility step

The prior V2 implementation (head c7fc114ac80f1a098a1406039a4e85ddbc33a05a)
already implements VNP2 and structured clause realization. Preserve that
work rather than building a parallel formatter. Extend the same shared
realizer with offline-compiled morphology resources. No additional model,
brain dependency, runtime parser, or online service.

## Source review and decision

Grammatical Framework remains a candidate for broader grammar coverage.
The GF runtime is dual LGPL/BSD according to its upstream LICENSE
(https://github.com/GrammaticalFramework/gf-core/blob/master/LICENSE).
The resource grammar has separate licensing and lexicon-specific notices
(https://github.com/GrammaticalFramework/gf-rgl/blob/master/LICENSE).
The compiler and RGL are separately distributed
(https://www.grammaticalframework.org/download/). Neither GF nor Python pgf
was installed in this test environment. A GF grammar build, dependency
inventory and binary/working-set comparison remain open; no GF adoption.

SimpleNLG is MPL 2.0 (https://github.com/simplenlg/simplenlg/blob/master/LICENSE.md)
and remains a useful offline oracle. UniMorph English is CC BY-SA 3.0
(https://github.com/unimorph/eng). AGID 2016.01.19 supplies explicit ordinary
verb paradigms and variants, with a permissive grant subject to copyright
and supporting-documentation notices, plus downstream source obligations.
Read its complete notice before redistributing any compiled data:
https://wordlist.aspell.net/agid-readme/.
The source format documents ordinary verbs' past, optional past participle,
progressive, and third-person singular forms. Some entries are uncertain or
sense-dependent. Do not accept an ambiguous variant as a universal form.
No third-party code or data was imported. The attempted direct download of
UniMorph was blocked by network/DNS restrictions; the actual AGID dataset
has not been obtained or benchmarked in this increment.

## Native resource extension

compile_agid.py consumes a local, hash-pinned AGID infl.txt file offline.
It accepts only lowercase ASCII ordinary verb entries with three or four
unmarked, single-form fields, rejects special be/wit paradigms, and excludes
conflicting accepted duplicates. It ignores nonmatching entries and skips
ambiguous records (not a semantic disambiguator). The source limit is 32 MiB
and the table limit 8192 entries; curate oversized inputs offline. The output
is sorted C initializer data with validated alphabetic tokens, not runtime
executable input. No data is bundled. Source hash and count are printed.
Do not treat a form attested by this resource as semantically interchangeable
with a different verb, or assume that the source's coverage is complete.

Build an optional native table by passing VN2_EXTRA_VERBS_HEADER at compile
time, with the generated header on the include path. Built-in verbs have
precedence; the optional sorted table uses binary search. The default build
retains the original 31 verbs and is unchanged when the flag is absent.
This is a temporary compile-time resource interface, not a finalized disk
lexicon or a claim that a grammar library has been adopted. Static string
and pointer costs must be measured against the provisional shared 2 MiB
allocation and MINIMUS combined runtime budget.

    python v2/compile_agid.py infl.txt generated.inc --sha256 EXPECTED_HASH
    make test-lexicon

The test target uses entirely synthetic records and prior VNP2 fixtures;
it does not obtain third-party data. Added cases exercise wrote, freezes,
past negative-question do-support for read, and abstention for ambiguous lie.
No modification to the MINIMUS or ANIMUS cognitive branches.

## Evidence

Local Python compiler tests: three unittest methods passed, covering
deterministic sorting, conflicting and ambiguous forms, empty data and hash
mismatch; four accepted entries in the synthetic fixture. Exact tested
repository blobs:
compile_agid.py 9a564f148f5eabbcfae7df4ca4586bd493fe3d38
test_compile_agid.py d5a0f4a19779dc4abd0cab82b4452531b2732e26

An isolated C99 harness used the same binary-search routine and generated
fixture table: six assertions passed under strict GCC and Clang each.
This was a component test, not a complete build of the updated realizer.
The newly committed make test-lexicon target has not been executed in the
repository layout here, and full brain CI is not verified. No claims about
real dataset coverage, footprint, expressive quality, semantic equivalence,
or integrated native platform qualification. Continue with full integration
tests, an actual licensed/pinned morphology resource, then compare GF
realization and extend individualized syntax/register and candidate ranking.

# Affectus geometry candidate AG-001

Status: native C99 component tested, not integrated or enabled in the canonical runtime. No formal milestone change. Original weather kernel, donor, production main and ANIMUS unchanged.

## Mechanism

Affectus retains the four original weather axes, driver dynamics, opponent processes, habituation, recovery, RNG and receipt semantics. The candidate projects these axes plus provisional agency, uncertainty and novelty appraisals into a seven-dimensional analysis space. It estimates signed expected outcome from past observed outcomes and cue-set overlap (squared Jaccard, minimum overlap .5), with evidence-mass confidence. The caller may use a bounded pressure gain up to .25, with zero as the disabled control. It is not a second action selector. Chronologically ordered radius clustering discovers unnamed regions of the supplied trajectories; cluster counts and boundaries depend on radius and ordering. The method is not the paper's learned 30-dimensional SPoSE representation. No emotion categories, linguistic labels or neural claims are supplied.

The module is stateless between calls. Mnemosyne and the authoritative host must supply previously authenticated, same-subject episodes, stable cue IDs, donor-order weather snapshots and actual appraisal scalars. The receipt field is an ordered ID, not cryptographic authentication. Structural validation rejects duplicate or future IDs/ticks, malformed cues and nonfinite values; it does not authenticate the source. Exclude imagined and unverified records from observed-outcome learning at the host boundary. No new database, clock, scheduler, memory authority, action executor, or subject. Persist only through the existing canonical state/archive. The 256 episode and 16 cue bounds are working-set constraints; no silent truncation. Define and qualify the host retrieval and archive policy before use.

## Executed evidence

Local Linux x86_64, GCC 14.2.0 and Clang 17.0.0:

    gcc -std=c99 -O2 -Wall -Wextra -Werror -pedantic -fno-fast-math affectus_geometry.c test_affectus_geometry.c -lm -o ag-test
    ./ag-test

Repeat with clang. Both produced:

    20 matched history/ablation/restoration/transfer controls; 2 unlabeled clusters; malformed, future, duplicate, capacity and unobserved controls passed
    episode=160 bytes, bounded caller history=40960 bytes, cluster=64 bytes

Executable sizes: GCC 20552 bytes, Clang 21256 bytes (standalone test executables, not deployment footprint). The 20 pairs vary synthetic outcome magnitude; they are not 20 independently sampled lives. Restoration is replay of an identical memory projection, not a cold database reopen. Clustering uses deliberately separated synthetic states; it does not establish emotional category emergence. Outcome reversal changes computed pressure, not an actual Noesis-selected action. A held-out overlapping cue transfers association; unrelated cues have zero support. Both compilers repeat the same cases, not 40 independent trials.

Locally tested Git blob IDs verified by readback:
- affectus_geometry.h c89a69f3a83cea6aa46de7bcde9aa57e655168c2
- affectus_geometry.c 76d8de4a53c1a424213c8404be8e0923d4fdaf80
- test_affectus_geometry.c f1ba2dbae4723d593e87fd47e104b2edffac5c1f

## Integration gate

First complete AS-004 verified receipt-driven original weather path; do not bypass or replace it. Project donor-order state and verified appraisals from canonical admitted experience into Mnemosyne's existing retrieval path. Use the same retrieved history in situated Noesis, log candidate pressure with original score components and require source custody. Gate the optional candidate at gain zero by default; disabled path must preserve original weather state, RNG, receipts, history, scores and selected actions. For enabled path, use matched ordinary Tower trajectories with authentic outcomes, lesion and restore history, control for cue overlap and original policy, test contradictory evidence and cold-process continuity. Compare a simple recency/outcome baseline and test transfer on held-out scenes; test clustering stability and prediction error separately. No prediction-error learning or SPoSE fitting has been implemented. Only adopt the component by default after comparative evidence review.

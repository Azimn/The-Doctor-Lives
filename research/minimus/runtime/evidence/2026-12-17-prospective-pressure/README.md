# Does an owned native goal change a real Tower action?

Pretorius 1.0's released reference test shows that taking a previously owned goal away from appraisal can change the actual action under calibrated competition. This MINIMUS probe asks a narrower question: what does the explicit prospective score and action link contribute, with ownership and the rest of the live runtime left intact?

## Matched native experiment

- MINIMUS: `bb4b26478dffe2315700f91f9ec1762f3bfc06ce`.
- Original founder implementation: `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`; Tower physics: `Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.
- Start with the existing native prospective-life low-energy fixture. Run eleven actual host cycles; acquire the next authenticated observation once, then fork the identical sealed cartridge and physical world, including sidecars. Do not inject a goal or action.
- Intact uses unchanged production C99 code. Sham uses the instrumented C99 binary with a nonexistent goal ID. Muted uses the same experimental binary but omits only the selected validated goal's explicit score and action link in `cp_assess`; it does not remove the protected first-person record, suppress any other memory, alter the Tower, or bypass validation. Restored uses the experimental binary with no goal muted, from another fresh fork of the seed. This is not a live toggle after the world has advanced.
- Record offer-by-offer scores and selected actions, assert exact sham and restored equivalence in numeric results, dispatch through the pinned real Tower, verify its outcome receipt, and inspect the original goal's persisted status.

## Reproduction

From `research/minimus/runtime`, build `make all` with the required native dependencies. In a separate scratch copy, apply `scratch-instrumentation.diff` and build again with `-DMINIMUS_PROSPECTIVE_PRESSURE_PROBE` appended to the existing C flags. Retain the two binaries separately. Put the versioned original Python dependencies (including `synthetic-ipseity 0.9.11`) on `PYTHONPATH`. Run:

```sh
python evidence/2026-12-17-prospective-pressure/pressure_probe.py \
  --root /path/to/pinned-original-python-source --tower /path/to/pinned-world \
  --exe /path/to/production-binary --probe /path/to/instrumented-binary \
  --out /path/to/new-output-folder > result.json
```

The diagnostic patch is only an experiment artifact. No change to the production runtime, release gates, or dialogue is proposed here.

## Results, GCC 14.2.0, real Tower, zero model calls

The natural replay used no score adjustment. Goal pressure contributed **0.0373745044** to sleep. Removing it reduced the sleep score from **0.102852107** to **0.065477602**, still above the next offer, rest (**0.050477602**). Every branch physically slept. Only the muted branch left the original intention open: it slept without using the explicit prospective link, which demonstrates why world completion and keeping a specific commitment are separate.

On the exact same pre-action seed, a separate disclosed calibration added **0.025** to the existing rest offer on *all four branches*. There were no new or changed signed offers; the real scorer still selected the winner. Rest scored **0.075477602**. Intact, sham, and restored slept and kept the original goal. Muted selected **rest**, the Tower verified its completion, and the earlier sleep goal stayed open. In both series the controls returned exactly matching audited score fields, goal links, and outcomes, excluding new event identities. Other score inputs matched across the muted comparison. No effect is claimed on naturally occurring winner frequency.

The second hook in the scratch patch implements the common rest calibration. Compile the same test binary with both hooks, then repeat the command with an unused output folder and `--seed-run /path/to/natural-output --natural-result /path/to/natural-result.json`. The runner requires the original natural cartridge/world fingerprints before it proceeds. The reported pre-action digest is `ca4a0e8efb9f8db58bc13f438b9f4b635a3342689681bc13d425f4ec1255a200`; the original world file SHA-256 is `0e5148f647facb944973e9abbe670f1e0121d16691672ed6f8111a8e02533862`. Replay-generated event IDs can differ.

This is a causal counterpart to 1.0, not exact ownership parity. 1.0 masks availability of an owned commitment at its boundary; this diagnostic preserves protected ownership and ablates the explicit prospective pressure/link. 1.0 retained **rest** over **move_library**; this native fixture retained **sleep** over **rest** in a calibrated competition. Neither the ten-organ release gate nor the habitual behavior or conversational quality gates are closed by this result.

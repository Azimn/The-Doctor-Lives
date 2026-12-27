"""MIN-001 stage A: pinned Python oracle, native encoded-vector replay."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import statistics
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np
import scipy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from doctor_lives.neural import ACTIONS, DEFAULT_CONFIG, PretoriusRecurrentSubstrate

HERE = Path(__file__).resolve().parent
N, D, A = 4096, 534, 10
SOURCE_BLOB = "a6c3125917062c07b923c17e27bc82cbaabbfaa5"
TEXT = ["I inspect the apparatus.", "The lamp is cold.",
        "I recall a former experiment.", "A visitor contradicts me.", "",
        "I return to the notebook."]
REWARD = [-1, 0, 1, .25]
ATOL, RTOL = 2e-6, 2e-5


def source_check():
    raw = (ROOT / "doctor_lives/neural.py").read_bytes()
    # Git checkouts can convert LF to CRLF on Windows.
    raw = raw.replace(b"\r\n", b"\n")
    actual = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if actual != SOURCE_BLOB:
        raise RuntimeError(f"uncertified neural oracle: {actual}")


def export(net, path):
    if net.cfg != DEFAULT_CONFIG or net.n != N or net.encoder.input_dim != D:
        raise ValueError("only the exact certified legacy configuration is supported")
    if (np.any(net.synaptic_tags) or np.any(net.noise_state) or net.state_gain != 1
            or net.homeostasis_events or net.last_recurrent_gain is not None):
        raise ValueError("unsupported latent state")
    with path.open("wb") as out:
        out.write(struct.pack("<8sIIQ", b"MINA0001", net.W.nnz, net.Win.nnz, net.tick))
        for arr, dtype in [
            (net.W.indptr, "<u4"), (net.W.indices, "<u4"),
            (net.Win.indptr, "<u4"), (net.Win.indices, "<u4"),
            (net.excitatory, "u1"), (net.W.data, "<f4"), (net.Win.data, "<f4"),
            (net.eligibility, "<f4"), (net.v, "<f4"), (net.rate, "<f4"),
            (net.bias, "<f4"), (net.motor_w, "<f4"), (net.motor_b, "<f4")]:
            out.write(np.asarray(arr, dtype=dtype).tobytes())
    path.with_suffix(".metadata.json").write_text(json.dumps({
        "config": net.cfg, "rng": net.rng.bit_generator.state,
        "action_populations": {k: v.tolist() for k, v in net.action_populations.items()},
        "source_blob": SOURCE_BLOB, "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def fixture(net, start, stop, path):
    with path.open("wb") as out:
        out.write(struct.pack("<I", stop-start))
        for i in range(start, stop):
            text, scalars, reward, learn, confidence, action = stimulus(i)
            out.write(net.encoder.encode(text, scalars).astype("<f4").tobytes())
            out.write(struct.pack("<fiif", reward, int(learn), action, reward))


def stimulus(i):
    return (TEXT[i%6], {"novelty": (i%5)/4, "valence": ((i%7)-3)/3,
                         "threat": (i%3)/2, "autonomy": .25},
            REWARD[i%4], i%5 != 0, (i%4)/3, i%10 if i%3 == 0 else -1)


def advance(net, i, compare=None):
    text, scalars, reward, learn, confidence, action = stimulus(i)
    net.step(text, scalars, reward=reward, learn=learn, confidence=confidence)
    if compare:
        compare(net, i, "step")
    if action >= 0:
        net.reinforce_action(ACTIONS[action], reward)
    if compare:
        compare(net, i, "reinforce")


def reader(fp, maxima):
    def compare(net, i, stage):
        def read(dtype, shape):
            n = int(np.prod(shape))
            item = np.dtype(dtype)
            raw = fp.read(n*item.itemsize)
            if len(raw) != n*item.itemsize:
                raise ValueError("truncated trace")
            return np.frombuffer(raw, dtype=item).reshape(shape)
        assert read("<u8", (1,))[0] == net.tick
        for name, expected, dtype in [
            ("v", net.v, "<f4"), ("rate", net.rate, "<f4"),
            ("bias", net.bias, "<f4"), ("w", net.W.data, "<f4"),
            ("eligibility", net.eligibility, "<f4"), ("motor_w", net.motor_w, "<f4"),
            ("motor_b", net.motor_b, "<f4"),
            ("probabilities", np.array(list(net.action_scores().values())), "<f8")]:
            observed = read(dtype, expected.shape)
            err = np.abs(observed.astype(np.float64)-expected)
            maxima[name] = max(maxima.get(name, 0), float(err.max()))
            if not np.all(np.isfinite(observed)) or not np.all(err <= ATOL + RTOL*np.abs(expected)):
                raise AssertionError(f"tick {i} {stage} {name}: max abs error {err.max()}")
            if name == "w":
                exc = net.excitatory[net.pre_idx]
                assert np.all(observed[exc]>=0) and np.all(observed[~exc]<=0)
            if name == "probabilities":
                assert np.argmax(observed) == np.argmax(expected), (i, stage, observed, expected)
    return compare


def native(exe, initial, ops, final, trace=None):
    t = time.perf_counter()
    result = subprocess.run([str(exe), str(initial), str(ops), str(final),
                             str(trace) if trace else "none"], capture_output=True, text=True, check=True)
    return {"wall_seconds": time.perf_counter()-t,
            "cpu_seconds": float(re.search(r"cpu_seconds=([0-9.]+)", result.stdout)[1]),
            "state_bytes": int(re.search(r"state_bytes=(\d+)", result.stdout)[1])}


def run(exe, work):
    source_check()
    net = PretoriusRecurrentSubstrate()
    initial, full, first, rest, final, split, end, trace = [
        work / x for x in ("initial.bin", "full.ops", "first.ops", "rest.ops",
                           "final.bin", "split.bin", "end.bin", "trace.bin")]
    export(net, initial)
    for a,b,p in [(0,64,full),(0,31,first),(31,64,rest)]:
        fixture(net,a,b,p)
    native(exe, initial, full, final, trace)
    maxima = {}
    with trace.open("rb") as fp:
        compare = reader(fp, maxima)
        for i in range(64):
            advance(net,i,compare)
        assert not fp.read(1)
    native(exe,initial,first,split)
    native(exe,split,rest,end)
    assert final.read_bytes()==end.read_bytes(), "native checkpoint continuation not exact"
    # Static topology and input matrices must remain byte-identical.
    n_w, n_i = net.W.nnz, net.Win.nnz
    static_end = 24 + 2*4*(N+1) + 4*(n_w+n_i) + N
    a,b = initial.read_bytes(),final.read_bytes()
    assert a[24:static_end]==b[24:static_end]
    offset = static_end+4*n_w
    assert a[offset:offset+4*n_i]==b[offset:offset+4*n_i]
    bad = work/"bad.bin"
    badops = work/"bad.ops"
    def reject(checkpoint, operations):
        invalid = work/"invalid-result.bin"
        invalid.unlink(missing_ok=True)
        result = subprocess.run([str(exe),str(checkpoint),str(operations),str(invalid),"none"],
                                capture_output=True)
        assert result.returncode != 0 and not invalid.exists()
    bad.write_bytes(a[:-1]); reject(bad,full)
    altered=bytearray(a); struct.pack_into("<I",altered,24+4*(N+1),N)
    bad.write_bytes(altered); reject(bad,full)
    altered=bytearray(a); struct.pack_into("<I",altered,8,2**32-1)
    bad.write_bytes(altered); reject(bad,full)
    altered=bytearray(full.read_bytes()); struct.pack_into("<f",altered,4,float("nan"))
    badops.write_bytes(altered); reject(initial,badops)
    unsupported=PretoriusRecurrentSubstrate({"seed": 1})
    try:
        export(unsupported,work/"unsupported.bin")
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported configuration accepted")
    # Benchmark only after parity passes. Python engine-only excludes initialization and checkpoint I/O.
    py_times=[]; c_times=[]; c_wall=[]; py_checkpoint=[]
    for _ in range(6):
        baseline=PretoriusRecurrentSubstrate()
        t=time.perf_counter()
        for i in range(64):
            advance(baseline,i)
        py_times.append(time.perf_counter()-t)
        t=time.perf_counter()
        baseline.save(work/"reference.npz")
        PretoriusRecurrentSubstrate.load(work/"reference.npz")
        py_checkpoint.append(time.perf_counter()-t)
        timing=native(exe,initial,full,final)
        c_times.append(timing["cpu_seconds"]); c_wall.append(timing["wall_seconds"])
    def stats(values):
        values=values[1:] # warmup
        return {"median_seconds":statistics.median(values),
                "p95_seconds":float(np.percentile(values,95)), "runs":values}
    return {"status":"stage_A_pass_only", "ticks":64,"trace_frames":128,
            "max_abs":maxima,"native_restart_exact":True,"negative_controls":5,
            "recurrent_edges":n_w,"input_edges":n_i,"neurons":N,
            "python_engine_wall":stats(py_times),"python_npz_save_load_wall":stats(py_checkpoint),
            "native_engine_cpu":stats(c_times),"native_end_to_end_wall":stats(c_wall),
            "native_checkpoint_bytes":initial.stat().st_size,
            "python_npz_bytes":(work/"reference.npz").stat().st_size,
            "executable_bytes":exe.stat().st_size,"native_state_bytes":timing["state_bytes"],
            "platform":platform.platform(),"machine":platform.machine(),
            "python":sys.version,"numpy":np.__version__,"scipy":scipy.__version__,
            "compiler":subprocess.check_output([os.environ.get("CC","cc"),"--version"],text=True).splitlines()[0],
            "compiler_flags":"-std=c99 -O2 -ffp-contract=off -fno-fast-math",
            "limitations":["Encoded vectors only; no native text encoder.",
                           "Native replay checkpoint is not a production checkpoint.",
                           "RNG and action-population metadata external; default consumes no RNG after construction.",
                           "Native clock measures CPU, Python clock measures wall; do not equate them.",
                           "Peak RSS, per-tick p95, legacy build, P99 baseline and Tower parity remain open."]}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="minimus-") as temp:
        work=Path(temp)
        exe=work/"minimus"
        subprocess.run([os.environ.get("CC","cc"),"-std=c99","-O2","-ffp-contract=off",
                        "-fno-fast-math","-Wall","-Wextra","-Werror",str(HERE/"minimus.c"),
                        str(HERE/"encoder.c"),"-lm","-o",str(exe)],check=True)
        report=run(exe,work)
        rendered=json.dumps(report,indent=2)+"\n"
        if args.output:
            args.output.write_text(rendered)
        print(rendered,end="")

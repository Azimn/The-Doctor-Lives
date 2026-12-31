"""Run one outstanding experiment from a sparse checkout. No network or database."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = ("engineering/probe.c", "runtime/mn_epistemic_policy.h",
         "m3/mn_reconsolidation.c", "runtime/mnemosyne_source.h")
PERCEPTION = ("identity", "conflict", "rollback", "runner_margin", "habituation", "feature_match", "feature_invalid", "eligible_match", "identity_rows", "identity_capacity", "identity_conflict", "conflict_atomic", "conflict_binding", "binding_invalid", "attribute_join", "attribute_retry")
STORE = ("sensus_store", "sensus_types", "sensus_partial", "sensus_limit", "sensus_schema", "sensus_interrupt", "sensus_batch", "sensus_snapshot_restart", "sensus_host_binding", "sensus_dirty_frame", "sensus_skipped_observation", "sensus_after_delete", "sensus_nested_recovery", "sensus_busy_release", "sensus_stale_writer", "sensus_wal_crash", "sensus_wal_tail", "sensus_bound_publish", "sensus_revocation_race", "sensus_source_drift", "sensus_receipt_projection", "sensus_feature_receipts", "sensus_object_receipts", "sensus_frame_receipts", "sensus_receipt_rebuild", "sensus_recovery_batch", "sensus_recovery_cursor", "sensus_recovery_identity", "sensus_recovery_content", "sensus_position_restart", "sensus_checkpoint_restart")
CASES = ("fancy_replay",) + PERCEPTION + STORE + ("policy_inputs", "trace_restart", "weather_restore", "weather_shape", "weather_window", "weather_tail", "weather_counters", "weather_atomic", "weather_write", "weather_domains", "weather_edges", "weather_decimal", "weather_subnormal", "weather_duplicate", "weather_order", "weather_gap", "weather_short", "weather_seam", "weather_audit", "weather_audit_disk", "weather_restart_snapshot", "weather_restart_dirty", "weather_restart_local", "weather_restart_temp", "weather_storage", "weather_meta_shape", "weather_meta_alias", "weather_orphan", "weather_orphan_view", "weather_receipt_view", "weather_meta_view", "weather_meta_generated", "weather_origin", "weather_receipt", "weather_shadow", "weather_disk", "weather_rollback", "detail_replay", "rank_order", "temporal", "causes", "pressure", "boundaries", "reasons", "malformed")

CASES = ("fancy_replay_night", "fancy_replay_waking", "ipseity_atomic") + CASES

def run(case):
    if case not in CASES:
        raise ValueError(case)
    files = FILES
    if case == "fancy_replay":
        return compile_case(case, ("engineering/fancy_replay.c", "phantasmagorium/ph_replay.h",
                                   "phantasmagorium/ph_fancy_native.c", "phantasmagorium/ph_rng.h"))
    if case == "fancy_replay_night":
        return compile_case(case, ("engineering/fancy_replay_night.c", "phantasmagorium/ph_replay.h", "phantasmagorium/ph_fancy_native.c", "phantasmagorium/ph_rng.h"))
    if case == "ipseity_atomic":
        return compile_case(case, ("engineering/ipseity_atomic.c", "engineering/ipseity_atomic.c"))
    if case == "fancy_replay_waking":
        return compile_case(case, ("engineering/fancy_replay_waking.c", "phantasmagorium/ph_replay.h",
                                   "phantasmagorium/ph_fancy_native.c", "phantasmagorium/ph_rng.h"))
    if case in STORE:
        files = ("engineering/sensus_restart.c" if case in ("sensus_snapshot_restart", "sensus_host_binding", "sensus_dirty_frame", "sensus_skipped_observation", "sensus_after_delete", "sensus_nested_recovery", "sensus_busy_release", "sensus_stale_writer", "sensus_wal_crash", "sensus_wal_tail", "sensus_bound_publish", "sensus_revocation_race", "sensus_source_drift", "sensus_receipt_projection", "sensus_feature_receipts", "sensus_object_receipts", "sensus_frame_receipts", "sensus_receipt_rebuild", "sensus_recovery_batch", "sensus_recovery_cursor", "sensus_recovery_identity", "sensus_recovery_content", "sensus_position_restart", "sensus_checkpoint_restart") else "engineering/sensus_store.c", "engineering/detail_replay.c",
                 "m3/weather_sensus.c", "m3/weather_sensus.h", "runtime/sensus_observations.h")
        if case in ("sensus_snapshot_restart", "sensus_host_binding", "sensus_dirty_frame", "sensus_skipped_observation", "sensus_after_delete", "sensus_nested_recovery", "sensus_busy_release", "sensus_stale_writer", "sensus_wal_crash", "sensus_wal_tail", "sensus_bound_publish", "sensus_revocation_race", "sensus_source_drift", "sensus_receipt_projection", "sensus_feature_receipts", "sensus_object_receipts", "sensus_frame_receipts", "sensus_receipt_rebuild", "sensus_recovery_batch", "sensus_recovery_cursor", "sensus_recovery_identity", "sensus_recovery_content", "sensus_position_restart", "sensus_checkpoint_restart"):
            files += ("runtime/sensus_persistent.h",)
    elif case == "policy_inputs":
        files = ("engineering/policy_inputs.c", "engineering/detail_replay.c",
                 "runtime/mn_epistemic_policy.h", "runtime/mn_epistemic_native.h")
    elif case == "trace_restart":
        files = ("engineering/trace_restart.c", "engineering/detail_replay.c",
                 "m3/mn_reconsolidation.c", "runtime/mnemosyne_source.h")
    elif case in ("weather_restore", "weather_shape", "weather_window", "weather_tail", "weather_counters", "weather_atomic", "weather_write", "weather_domains", "weather_edges", "weather_decimal", "weather_subnormal", "weather_duplicate", "weather_order", "weather_gap", "weather_short", "weather_seam", "weather_audit", "weather_audit_disk", "weather_restart_snapshot", "weather_restart_dirty", "weather_restart_local", "weather_restart_temp", "weather_storage", "weather_meta_shape", "weather_meta_alias", "weather_orphan", "weather_orphan_view", "weather_receipt_view", "weather_meta_view", "weather_meta_generated", "weather_origin", "weather_receipt", "weather_shadow", "weather_disk", "weather_rollback"):
        files = ("engineering/weather_restore.c", "m3/weather_sensus.c",
                 "phantasmagorium/ph_fancy_native.c", "runtime/certified_weather.h",
                 "m3/weather_sensus.h", "phantasmagorium/ph_rng.h", "engineering/detail_replay.c")
    elif case == "detail_replay":
        files = ("engineering/detail_replay.c", "m3/mn_reconstruct.c",
                 "m3/mn_reconsolidation.c", "runtime/mnemosyne_source.h")
    elif case == "rank_order":
        files = ("engineering/rank_order.c", "m3/mn_reconstruct.c", "m3/mn_reconsolidation.c")
    elif case in PERCEPTION:
        files = ("engineering/perception.c", "m3/weather_sensus.c", "m3/weather_sensus.h")
    else:
        check_host()
    return compile_case(case, files)


def check_host():
    host = (ROOT / FILES[-1]).read_text()
    for marker in ("floors[]={.05,.20,.20},caps[]={.12,.10,.10}",
                   "old->detail[k][1]<=.35", "t->detail[k][i]=1.",
                   "context[axis],.35,1,1,cause,axis"):
        if marker not in host:
            raise RuntimeError("Revalidate the probe against changed host code: " + marker)


def compile_case(case, files):
    extra = [str(ROOT / files[2])] if case in ("rank_order", "fancy_replay", "fancy_replay_night", "fancy_replay_waking") else []
    cc = os.environ.get("CC", "cc")
    with tempfile.TemporaryDirectory() as tmp:
        exe = str(Path(tmp) / "probe")
        libs = []
        if case == "detail_replay":
            # Compile the actual host transition, without the rest of the Tower.
            host = (ROOT / files[3]).read_text()
            start = host.index("#define MN_DETAIL_MAX")
            end = host.index("/* Neutral defaults", start)
            (Path(tmp) / "detail_step.inc").write_text(host[start:end])
            extra = ["-I", tmp, str(ROOT / files[2])]
        if case in ("weather_restore", "weather_shape", "weather_window", "weather_tail", "weather_counters", "weather_atomic", "weather_write", "weather_domains", "weather_edges", "weather_decimal", "weather_subnormal", "weather_duplicate", "weather_order", "weather_gap", "weather_short", "weather_seam", "weather_audit", "weather_audit_disk", "weather_restart_snapshot", "weather_restart_dirty", "weather_restart_local", "weather_restart_temp", "weather_storage", "weather_meta_shape", "weather_meta_alias", "weather_orphan", "weather_orphan_view", "weather_receipt_view", "weather_meta_view", "weather_meta_generated", "weather_origin", "weather_receipt", "weather_shadow", "weather_disk", "weather_rollback"):
            host = (ROOT / files[3]).read_text()
            def section(start, end):
                pos = host.index(start)
                return host[pos:host.index(end, pos)]
            code = (section("#define CO_WEATHER_META", "static const char *co_weather_dims")
                    + section("static int co_weather_seed", "static char *co_weather_format")
                    + section("static char *co_weather_format", "static int co_weather_clock"))
            ddl = section("CREATE TABLE minimus_affectus_events", '")')
            code += '\n#define EVENT_DDL "' + ddl + '"\n'
            (Path(tmp) / "weather_host.inc").write_text(code)
            abi = (ROOT / files[6]).read_text()
            abi = abi[abi.index("#ifdef PROBE_SQLITE_ABI"):abi.index("int mn_p6_detail(")]
            abi += "#ifdef PROBE_SQLITE_ABI\nint sqlite3_str_errcode(sqlite3_str*);\n#endif\n"
            (Path(tmp) / "sqlite_probe.inc").write_text(abi)
            extra = ["-I", tmp, str(ROOT / files[1]), str(ROOT / files[2])]
        if case == "trace_restart":
            host = (ROOT / files[3]).read_text()
            code = (host[host.index("#define MN_DETAIL_MAX"):host.index("/* Neutral defaults")]
                    + host[host.index("static int mn_detail_seal"):host.index("\n#endif", host.index("static int mn_trace_load"))])
            (Path(tmp) / "trace.inc").write_text(code)
            abi = (ROOT / files[1]).read_text()
            abi = abi[abi.index("#ifdef PROBE_SQLITE_ABI"):abi.index("int mn_p6_detail(")]
            (Path(tmp) / "sqlite_probe.inc").write_text(abi)
            extra = ["-I", tmp]
        if case == "policy_inputs":
            host = (ROOT / files[3]).read_text()
            start = host.index("static int mn_ep_prepare")
            actions = host[host.index("static const char *const mn_ep_actions"):].splitlines()[0]
            (Path(tmp) / "policy_host.inc").write_text(
                actions + "\n" + host[start:host.index("\n#endif", start)])
            abi = (ROOT / files[1]).read_text()
            (Path(tmp) / "sqlite_probe.inc").write_text(
                abi[abi.index("#ifdef PROBE_SQLITE_ABI"):abi.index("int mn_p6_detail(")])
            extra = ["-I", tmp]
        if case in STORE:
            abi = (ROOT / files[1]).read_text()
            (Path(tmp) / "sqlite_probe.inc").write_text(
                abi[abi.index("#ifdef PROBE_SQLITE_ABI"):abi.index("int mn_p6_detail(")])
            extra = ["-I", tmp, str(ROOT / files[2])]
        if case in STORE or case in ("detail_replay", "weather_restore", "weather_shape", "weather_window", "weather_tail", "weather_counters", "weather_atomic", "weather_write", "weather_domains", "weather_edges", "weather_decimal", "weather_subnormal", "weather_duplicate", "weather_order", "weather_gap", "weather_short", "weather_seam", "weather_audit", "weather_audit_disk", "weather_restart_snapshot", "weather_restart_dirty", "weather_restart_local", "weather_restart_temp", "weather_storage", "weather_meta_shape", "weather_meta_alias", "weather_orphan", "weather_orphan_view", "weather_receipt_view", "weather_meta_view", "weather_meta_generated", "weather_origin", "weather_receipt", "weather_shadow", "weather_disk", "weather_rollback", "trace_restart", "policy_inputs"):
            if subprocess.run([cc, "-E", "-x", "c", "-"], input=b"#include <sqlite3.h>\n",
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
                extra.append("-DPROBE_SQLITE_ABI")
                libs = ["-l:libsqlite3.so.0"]
            else:
                libs = ["-lsqlite3"]
        if case == "trace_restart":
            libs.append("-lcrypto")
        subprocess.run([cc, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-pedantic", "-ffp-contract=off", "-fno-fast-math",
                        str(ROOT / files[0]), *extra, *libs, "-lm", "-o", exe], check=True)
        if case in STORE:
            db = str(Path(tmp) / "observations.db")
            if case == "sensus_checkpoint_restart":
                subprocess.run([exe, "cp_seed", db], check=True)
                result = {}
                for phase in ("cp_controls", "cp_restore", "cp_verify"):
                    result.update(json.loads(subprocess.check_output([exe, phase, db])))
            elif case == "sensus_wal_tail":
                if subprocess.run([exe, case, db]).returncode != 49:
                    raise RuntimeError("writer failed before second commit")
                wal = Path(db + "-wal").read_bytes()
                page = int.from_bytes(wal[8:12], "big")
                stride = page + 24
                commits = [i for i in range(32, len(wal), stride)
                           if int.from_bytes(wal[i+4:i+8], "big")]
                if page < 512 or len(commits) != 2 or commits[-1]+stride != len(wal):
                    raise RuntimeError("expected two complete WAL transactions")
                result = {"commit_markers": len(commits), "cuts": {}}
                for cut in (0, 1, page//2, page+20):
                    copy = Path(tmp) / f"cut-{cut}.db"
                    copy.write_bytes(Path(db).read_bytes())
                    Path(str(copy)+"-wal").write_bytes(wal[:len(wal)-cut])
                    if cut:
                        data = subprocess.check_output([exe, "wal_resume", copy])
                        result["cuts"][str(cut)] = json.loads(data)
                    else:
                        subprocess.run([exe, "wal_intact", copy], check=True)
                        result.update(intact_frames=2, overwrite_rejected=True)
            elif case == "sensus_wal_crash":
                if subprocess.run([exe, case, db]).returncode != 48:
                    raise RuntimeError("WAL writer did not reach abrupt exit")
                wal = Path(db + "-wal").read_bytes()
                page = int.from_bytes(wal[8:12], "big")
                stride = page + 24
                marks = [int.from_bytes(wal[i+4:i+8], "big")
                         for i in range(32, len(wal), stride)]
                if not any(marks) or marks[-1] or (len(wal)-32) % stride:
                    raise RuntimeError("expected committed pages followed by pending pages")
                base = Path(tmp) / "base.db"
                base.write_bytes(Path(db).read_bytes())
                subprocess.run([exe, "wal_base", str(base)], check=True)
                result = json.loads(subprocess.check_output([exe, "wal_resume", db]))
                result.update(main_only_frames=0, wal_pages=len(marks),
                              commit_markers=sum(bool(m) for m in marks))
            else:
                result = json.loads(subprocess.check_output([exe, case, db]))
            if case == "sensus_snapshot_restart":
                if subprocess.run([exe, "crash", db]).returncode != 47:
                    raise RuntimeError("unfinished writer did not reach the exit point")
                result.update(json.loads(subprocess.check_output([exe, "resume", db])))
                result["unfinished_write_absent"] = True
        elif case in ("weather_restart_snapshot", "weather_restart_dirty", "weather_restart_local", "weather_restart_temp", "weather_storage", "weather_meta_shape", "weather_meta_alias", "weather_orphan", "weather_orphan_view", "weather_receipt_view", "weather_meta_view", "weather_meta_generated"):
            path = str(Path(tmp) / "snapshot.db")
            subprocess.run([exe, "seed", path], check=True)
            result = json.loads(subprocess.check_output([exe, case, path]))
        elif case == "weather_audit_disk":
            path = str(Path(tmp) / "history.db")
            for phase in ("seed", "rollback", "commit", "reverse"):
                subprocess.run([exe, phase, path], check=True)
            result = json.loads(subprocess.check_output([exe, "check_history", path]))
        elif case in ("weather_disk", "weather_rollback"):
            path = str(Path(tmp) / "weather.db")
            subprocess.run([exe, "save", path], check=True)
            if case == "weather_rollback":
                subprocess.run([exe, "interrupt", path], check=True)
            result = json.loads(subprocess.check_output([exe, "reopen", path]))
            result["uncommitted_update"] = case == "weather_rollback"
        elif case == "trace_restart":
            full = subprocess.check_output([exe, "full", str(Path(tmp) / "full.db")])
            split = str(Path(tmp) / "split.db")
            subprocess.run([exe, "pause", split], check=True)
            resumed = subprocess.check_output([exe, "resume", split])
            if full != resumed:
                raise ValueError("Reopened trace diverged from continuous replay")
            result = dict(json.loads(full), matched_disk_restart=True)
        elif case == "detail_replay":
            full = subprocess.check_output([exe, "full"])
            checkpoint = subprocess.check_output([exe, "pause"])
            resumed = subprocess.check_output([exe, "resume"], input=checkpoint)
            if full != resumed:
                raise ValueError("split and continuous replay diverged")
            result = dict(json.loads(full), matched_process_restart=True)
        else:
            result = json.loads(subprocess.check_output([exe, case], text=True))
    return dict(case=case, result=result,
                compiler=subprocess.check_output([cc, "--version"], text=True).splitlines()[0],
                sources={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in files},
                scope="isolated native controls only")


def integrity_suite(verify):
    """Rebuild each fixture independently and report all failures together."""
    cases = STORE + ("weather_seam", "weather_audit", "weather_gap",
                     "weather_short", "weather_origin", "weather_receipt",
                     "weather_shadow", "weather_disk", "weather_rollback")
    fresh = {"weather_seam", "weather_audit", "sensus_batch", "sensus_interrupt"}
    results, failures = {}, {}
    for name in cases:
        try:
            measured = run(name)
            results[name] = measured["result"]
            if verify and name in fresh:
                saved = json.loads((HERE / "results" / (name + ".json")).read_text())
                for key in ("case", "sources", "result", "scope"):
                    if saved[key] != measured[key]:
                        raise ValueError("evidence mismatch in " + key)
        except (OSError, subprocess.SubprocessError, ValueError, KeyError) as error:
            failures[name] = str(error)
    print(json.dumps(dict(results=results, failures=failures), sort_keys=True, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    if sys.argv[1:] in (["integrity"], ["verify-integrity"]):
        raise SystemExit(integrity_suite(sys.argv[1] == "verify-integrity"))
    if len(sys.argv) > 2:
        raise SystemExit("usage: python3 run.py [case]")
    case = sys.argv[1] if len(sys.argv) == 2 else next(
        (c for c in CASES if not (HERE / "results" / (c + ".json")).exists()), None)
    if not case:
        raise SystemExit("Coverage complete. Implement a new control or advance another organ.")
    print(json.dumps(run(case), sort_keys=True, indent=2))


import re, json, platform, resource, statistics, sys, time, tracemalloc
from pathlib import Path
import pilot
rows = [line.split("\t")[2].split("|") for line in Path("cases.tsv").read_text().splitlines()]
def run():
    peak = 0
    for prompts in rows:
        state = pilot.fresh()
        for raw in prompts:
            state, _, _ = pilot.turn(state, raw)
            peak = max(peak, len(json.dumps(state, separators=(",", ":")).encode()))
    return peak
print(platform.platform(), sys.version, platform.processor())
for path in (sys.executable, "pilot.py", "topic_reachability.py", "cases.tsv"):
    print(Path(path).name, Path(path).stat().st_size, "bytes")
print("max compact JSON bytes", run())
latencies = []
for _ in range(300):
    for prompts in rows:
        state = pilot.fresh()
        for raw in prompts:
            start = time.perf_counter_ns()
            state, _, _ = pilot.turn(state, raw)
            latencies.append(time.perf_counter_ns() - start)
q = statistics.quantiles(latencies, n=100)
print("warm ns p50 p95 p99", q[49], q[94], q[98])
tracemalloc.start()
run()
print("traced batch current and peak bytes after warmup", tracemalloc.get_traced_memory())
print("whole process maxrss KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print("mapped file sizes once each, including interpreter and libraries",
      sum(Path(p).stat().st_size for p in {line.split()[-1] for line in
          Path("/proc/self/maps").read_text().splitlines() if "/" in line}
          if Path(p).is_file()))
print("parser regex attempts per frozen pass", sum(
    next((i for i, (a, _) in enumerate(pilot.RULES, 1) if re.fullmatch(_, " ".join(x.lower().replace("’", "'").split()).rstrip("?.!"))),
         len(pilot.RULES)) for prompts in rows for x in prompts))

"""Compare the two Lumenquill builds on identical searches and clock scenarios."""

import argparse
import json
from pathlib import Path
from queue import Queue
import re
from statistics import median
import subprocess
from threading import Thread
from time import perf_counter

FORCED_POSITION = "position fen 8/8/8/8/8/8/r1k5/K7 w - - 0 1"


def bench(path, depth):
    result = subprocess.run(
        [str(path), f"bench 64 1 {depth}"], capture_output=True, text=True, check=True, timeout=120
    )
    match = re.search(r"^Bench: (\d+) nodes (\d+) nps$", result.stdout, re.MULTILINE)
    if match is None:
        raise ValueError(f"missing search benchmark result: {result.stdout}")
    return {"nodes": int(match[1]), "nodes_per_second": int(match[2])}


def clock_samples(path, count):
    with subprocess.Popen(
        [str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"
    ) as engine:
        messages = Queue()

        def read_output():
            for line in engine.stdout:
                messages.put(line.strip())
            messages.put(None)

        Thread(target=read_output, daemon=True).start()

        def send(command):
            engine.stdin.write(command + "\n")
            engine.stdin.flush()

        def wait_for(prefix):
            deadline = perf_counter() + 10
            while perf_counter() < deadline:
                line = messages.get(timeout=max(0, deadline - perf_counter()))
                if line is None:
                    raise RuntimeError(f"{path.name} exited before returning {prefix}")
                if line.startswith(prefix):
                    return line
            raise TimeoutError(f"{path.name} did not return {prefix}")

        try:
            send("uci")
            wait_for("uciok")
            send("isready")
            wait_for("readyok")
            samples = {}
            for name, position, go in (
                ("forced_move", FORCED_POSITION, "go wtime 5000 btime 5000"),
                ("expired_clock", "position startpos", "go wtime 0 btime 0"),
            ):
                send(position)
                times = []
                for _ in range(count + 1):
                    start = perf_counter()
                    send(go)
                    best = wait_for("bestmove ")
                    times.append(1000 * (perf_counter() - start))
                    if name == "forced_move" and best != "bestmove a1a2":
                        raise ValueError(f"{path.name} returned {best}; expected bestmove a1a2")
                samples[name] = {"median_ms": median(times[1:]), "samples_ms": times[1:]}
            send("quit")
            if engine.wait(timeout=5):
                raise RuntimeError(f"{path.name} did not exit normally")
            return samples
        finally:
            if engine.poll() is None:
                engine.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--clock-trials", type=int, default=20)
    parser.add_argument("--depth", type=int, default=13)
    args = parser.parse_args()
    if min(args.trials, args.clock_trials, args.depth) < 1:
        parser.error("trial counts and depth must be positive")

    engines = [("baseline", args.baseline.resolve()), ("candidate", args.candidate.resolve())]
    results = {name: {"throughput_samples": []} for name, _ in engines}
    for name, path in engines:
        bench(path, min(args.depth, 10))
        results[name]["latency"] = clock_samples(path, args.clock_trials)
    for trial in range(args.trials):
        order = engines if trial % 2 == 0 else reversed(engines)
        for name, path in order:
            results[name]["throughput_samples"].append(bench(path, args.depth))

    signatures = {run["nodes"] for row in results.values() for run in row["throughput_samples"]}
    if len(signatures) != 1:
        raise SystemExit(f"fixed-depth node counts differ: {sorted(signatures)}")
    for row in results.values():
        row["median_nodes_per_second"] = median(run["nodes_per_second"] for run in row["throughput_samples"])
    print(json.dumps({"depth": args.depth, "results": results}, indent=2))


if __name__ == "__main__":
    main()

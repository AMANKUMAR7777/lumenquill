"""Compare leaf counts and command latency for the same positions across UCI engines."""

import argparse
import json
from pathlib import Path
from queue import Queue
import re
import subprocess
from statistics import median
from threading import Thread
from time import perf_counter

POSITIONS = [
    ("start", "position startpos", 6, False, 119_060_324),
    ("kiwipete", "position fen r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 4, False, 4_085_603),
    ("chess960", "position fen rbbnkqrn/pppppppp/8/8/8/8/PPPPPPPP/RBBNKQRN w AGag - 0 1", 5, True, None),
]


def measure(path, stockfish):
    rows = []
    with subprocess.Popen(
        [str(path.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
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

        def receive(pattern):
            deadline = perf_counter() + 30
            while perf_counter() < deadline:
                line = messages.get(timeout=max(0, deadline - perf_counter()))
                if line is None:
                    raise RuntimeError(f"{path.name} exited while waiting for {pattern}")
                if match := re.match(pattern, line):
                    return match
            raise TimeoutError(f"{path.name} did not answer {pattern}")

        try:
            send("uci")
            receive(r"^uciok$")
            pattern = r"^Nodes searched:\s+(\d+)" if stockfish else r"^Total\s+(\d+)"

            for name, position, depth, chess960, expected in POSITIONS:
                send(f"setoption name UCI_Chess960 value {str(chess960).lower()}")
                send(position)
                send("isready")
                receive(r"^readyok$")
                start = perf_counter()
                send(f"go perft {depth}" if stockfish else f"perft {depth}")
                nodes = int(receive(pattern)[1])
                elapsed = perf_counter() - start
                if expected is not None and nodes != expected:
                    raise ValueError(f"{path.name} counted {nodes} leaves for {name}, expected {expected}")
                rows.append({"position": name, "depth": depth, "nodes": nodes, "seconds": elapsed})

            send("quit")
            if engine.wait(timeout=5):
                raise RuntimeError(f"{path.name} did not exit normally")
        finally:
            if engine.poll() is None:
                engine.kill()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--stockfish", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=1)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("trials must be positive")

    engines = [
        ("Lumenquill candidate", args.engine, False),
        ("Lumenquill baseline", args.baseline, False),
        ("Stockfish", args.stockfish, True),
    ]
    samples = {name: [] for name, _, _ in engines}
    for trial in range(args.trials):
        order = engines if trial % 2 == 0 else reversed(engines)
        for name, path, stockfish in order:
            samples[name].append(measure(path, stockfish))

    results = {}
    for name, trials in samples.items():
        results[name] = []
        for rows in zip(*trials):
            if len({row["nodes"] for row in rows}) != 1:
                raise SystemExit(f"leaf counts varied between trials: {rows}")
            times = [row["seconds"] for row in rows]
            results[name].append({**rows[0], "seconds": median(times), "samples_seconds": times})

    for rows in zip(*results.values()):
        if len({row["nodes"] for row in rows}) != 1:
            raise SystemExit(f"leaf counts disagree: {rows}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

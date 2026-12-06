"""Run a reproducible, color-swapped Fastchess match."""

import argparse
import re
import subprocess
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fastchess", type=Path, required=True)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--opponent", type=Path, required=True)
    parser.add_argument("--opponent-name", required=True)
    parser.add_argument("--opponent-overhead-option", help="Apply the same reserve under this opponent UCI option")
    parser.add_argument("--openings", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pairs", type=int, default=100)
    parser.add_argument("--tc", default="10+0.1")
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--hash", type=int, default=64, help="MiB per engine")
    parser.add_argument("--overhead", type=int, default=75, help="UCI Move Overhead in milliseconds")
    parser.add_argument("--seed", type=int, default=20261206)
    args = parser.parse_args()

    if min(args.pairs, args.concurrency, args.threads, args.hash) < 1 or args.overhead < 0:
        parser.error("pairs, concurrency, threads and hash must be positive, and overhead must be nonnegative")

    files = (args.fastchess, args.engine, args.opponent, args.openings)
    for filename in files:
        if not filename.is_file():
            parser.error(f"missing file: {filename}")

    book_format = args.openings.suffix.lower().lstrip(".")
    if book_format not in {"pgn", "epd"}:
        parser.error("the opening book must be a .pgn or .epd file")

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    command = [
        str(args.fastchess.resolve()),
        "-engine", f"cmd={args.engine.resolve()}", "name=Lumenquill", f"option.MoveOverhead={args.overhead}",
        "-engine", f"cmd={args.opponent.resolve()}", f"name={args.opponent_name}",
    ]
    if args.opponent_overhead_option:
        command.append(f"option.{args.opponent_overhead_option}={args.overhead}")
    command += [
        "-each", f"tc={args.tc}", f"option.Threads={args.threads}", f"option.Hash={args.hash}",
        "-openings", f"file={args.openings.resolve()}", f"format={book_format}", "order=random",
        "-srand", str(args.seed),
        "-rounds", str(args.pairs), "-repeat", "-concurrency", str(args.concurrency),
        "-pgnout", "file=games.pgn", "append=false", "nodes=true", "timeleft=true",
        "-log", "file=warnings.log", "level=warn", "append=false",
        "-autosaveinterval", "0", "-strict",
    ]
    with (output / "match.log").open("w", encoding="utf-8", buffering=1) as log:
        log.write(f"{command!r}\n")
        log.flush()
        with subprocess.Popen(
            command, cwd=output, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
        ) as match:
            for line in match.stdout:
                print(line, end="", flush=True)
                log.write(line)
            if match.wait():
                raise SystemExit(f"Fastchess exited with code {match.returncode}; see {output / 'match.log'}")

    pgn = (output / "games.pgn").read_text(encoding="utf-8")
    results = re.findall(r'^\[Result "(1-0|0-1|1/2-1/2)"\]$', pgn, re.MULTILINE)
    if len(results) != args.pairs * 2:
        raise SystemExit(f"Expected {args.pairs * 2} completed games, found {len(results)}")


if __name__ == "__main__":
    main()

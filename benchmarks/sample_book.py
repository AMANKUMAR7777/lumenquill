"""Select a reproducible bounded sample from a line-based EPD opening book."""

import argparse
from pathlib import Path
from random import Random


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=8192)
    parser.add_argument("--seed", type=int, default=20261206)
    args = parser.parse_args()

    with args.source.open("rb") as source:
        count = sum(1 for line in source if line.strip())
        if not 0 < args.count <= count:
            parser.error(f"sample must contain 1 to {count} positions")
        indexes = set(Random(args.seed).sample(range(count), args.count))
        source.seek(0)
        with args.output.open("xb") as output:
            for index, line in enumerate(line for line in source if line.strip()):
                if index in indexes:
                    output.write(line.strip() + b"\n")


if __name__ == "__main__":
    main()

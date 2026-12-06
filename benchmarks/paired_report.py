"""Audit paired Fastchess PGNs and test one-sided playing-strength superiority."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re


def binomial_row(n):
    coefficient = 1
    for k in range(n + 1):
        yield coefficient
        coefficient = coefficient * (n - k) // (k + 1)


def paired_p_value(pair_deltas):
    """Under equal strength, each nonzero pair delta has an equiprobable sign."""
    one = sum(abs(delta) == 1 for delta in pair_deltas)
    two = sum(abs(delta) == 2 for delta in pair_deltas)
    target = sum(pair_deltas)

    # A pair contributes either 1 or 2 half-points from an even score.
    # Sum over combinations of positive signs among the two kinds of pairs.
    suffix = [0] * (one + 2)
    for k, ways in enumerate(binomial_row(one)):
        suffix[k] = ways
    for k in range(one, -1, -1):
        suffix[k] += suffix[k + 1]

    favourable = 0
    for k, ways in enumerate(binomial_row(two)):
        needed = (target + one + 2 * two - 4 * k + 1) // 2
        index = min(max(needed, 0), one + 1)
        favourable += ways * suffix[index]
    return favourable / (1 << (one + two))


def audit(path, candidate, opponent, expected_pairs):
    games = re.split(r"(?m)(?=^\[Event )", path.read_text(encoding="utf-8"))
    pairs = defaultdict(list)
    results = Counter()
    for game in filter(str.strip, games):
        tags = dict(re.findall(r'^\[(\w+) "([^"]*)"\]$', game, re.MULTILINE))
        white = tags.get("White")
        if {white, tags.get("Black")} != {candidate, opponent}:
            raise ValueError("unexpected engine names in PGN")
        if tags.get("Termination") != "normal":
            raise ValueError("a game ended abnormally")
        result = tags.get("Result")
        if result not in {"1-0", "0-1", "1/2-1/2"}:
            raise ValueError("unfinished or invalid game result")

        opening = tags.get("FEN") or tuple(re.findall(r"(\S+) \{book\}", game))
        if not opening:
            raise ValueError("a game has no recorded FEN or opening moves")
        candidate_white = white == candidate
        points = 1 if result == "1/2-1/2" else 2 * (candidate_white == (result == "1-0"))
        results[points] += 1
        pairs[tags["Round"]].append((candidate_white, opening, points))

    if len(pairs) != expected_pairs:
        raise ValueError(f"expected {expected_pairs} pairs, found {len(pairs)}")
    openings = set()
    pair_deltas = []
    for round_id, pair in pairs.items():
        if len(pair) != 2 or pair[0][0] == pair[1][0] or pair[0][1] != pair[1][1]:
            raise ValueError(f"round {round_id} does not repeat an opening with swapped colors")
        if pair[0][1] in openings:
            raise ValueError(f"duplicate opening at round {round_id}")
        openings.add(pair[0][1])
        pair_deltas.append(pair[0][2] + pair[1][2] - 2)

    score = (results[2] + 0.5 * results[1]) / (2 * expected_pairs)
    return {
        "candidate": candidate,
        "opponent": opponent,
        "pairs": expected_pairs,
        "wins": results[2],
        "draws": results[1],
        "losses": results[0],
        "score": score,
        "relative_elo": 400 * math.log10(score / (1 - score)) if 0 < score < 1 else None,
        "one_sided_p_value": paired_p_value(pair_deltas),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pgn", type=Path)
    parser.add_argument("--candidate", default="Lumenquill")
    parser.add_argument("--opponent", required=True)
    parser.add_argument("--pairs", required=True, type=int)
    args = parser.parse_args()
    if args.pairs < 1 or args.candidate == args.opponent:
        parser.error("use a positive number of pairs and distinct engine names")
    try:
        result = audit(args.pgn, args.candidate, args.opponent, args.pairs)
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

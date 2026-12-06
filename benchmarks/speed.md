# Lumenquill search efficiency experiment

The tested candidate is Lumenquill 0.2.0-dev.1 at commit `3f3d14a`. It keeps the v60 neural network and search heuristics from the baseline Lumenquill 0.2-dev build at `8e054bbd`. It reduces coordination and memory allocation during a search.

- Workers count nodes locally. Shared counts are exact at search completion. A node-limited multithreaded search still publishes each worker's count per node.
- Single-threaded searches run without sending work through a worker channel. Root move variations allocate storage as they are found.
- On a game clock, the engine returns a forced move without searching. When the clock is already exhausted, it can return an eligible cached move before preparing the neural evaluation. Fixed-depth analysis still searches forced moves.

The Windows native release build used Rust 1.100.1 with AVX2 on an Intel Core i5-4570. All 31 Rust tests passed, including forced-move handling and repeated multithreaded node-limited searches.

## Search throughput and clock latency

`benchmarks/speed_compare.py` alternates the binaries over five depth-13 runs of the same built-in suite with one thread and 64 MiB of hash. It checks that both builds search the same number of nodes. It also measures 20 warm UCI responses for each of two cases, a forced move on a game clock and a position with an expired clock.

Compare the binaries with `python benchmarks/speed_compare.py --baseline ./lumenquill-0.2-dev --candidate ./lumenquill`. On Windows, use the corresponding `.exe` paths.

| Metric | Lumenquill 0.2-dev | Candidate |
| --- | ---: | ---: |
| Search nodes at depth 13 | 4,176,802 | 4,176,802 |
| Median search nodes per second | 542,349 | 564,149 |
| Median forced-move response | 3.042 ms | 0.150 ms |
| Median expired-clock response | 0.079 ms | 0.077 ms |

The candidate processed the same node count 4.0% faster by the medians and finished ahead in four of five paired runs. The forced-move improvement applies to the tested position. [Raw measurements](results/speed/depth-and-latency.json)

## Timed games

Fastchess v1.8.3-alpha ran games at 5 seconds per side plus 0.05 seconds per move. Each engine had one thread and 64 MiB of hash. The runner used three concurrent games and the same 75 ms external clock tolerance for both sides. The two Lumenquill builds used 75 ms of UCI move overhead. Stockfish used its shipped default. The opening sample and the pairing audit are described in the [0.2 development report](next.md).

An immediate forced move has no search score. Fastchess can log a missing-score warning for these moves. The PGN audit checks the completed games independently.

The opening seed was `20261216`. For reproduction, use `--tc 5+0.05 --concurrency 3 --time-margin 75 --seed 20261216 --allow-pv-warnings` with [the match runner](match.py). The Stockfish 19 run used 24 pairs. The run against Lumenquill 0.2-dev used 40 pairs and `--opponent-overhead-option MoveOverhead`.

| Opponent | Games | Wins–draws–losses | Candidate score | Fastchess Elo difference | One-sided p |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lumenquill 0.2-dev | [80](results/speed/lumenquill-0.2-dev.pgn) | 24–39–17 | 54.4% | +30.48 ± 34.18 | [0.072](results/speed/lumenquill-0.2-dev.json) |
| Lumenquill 0.2-dev (fresh openings) | [64](results/speed/fresh-openings.pgn) | 15–33–16 | 49.2% | −5.43 ± 44.08 | [0.685](results/speed/fresh-openings.json) |
| Stockfish 19 | [48](results/speed/stockfish-19.pgn) | 9–20–19 | 39.6% | −73.46 ± 63.41 | [0.993](results/speed/stockfish-19.json) |

The candidate led in the first self-match. The fresh-opening match did not reproduce that lead. Stockfish scored higher in the direct match. All 192 games finished under normal chess rules. To reproduce its opening book, remove any line from the 8,192-opening sample whose first four FEN fields match a `[FEN]` tag in the initial self-match PGN, keeping the remaining lines in their original order. Use 32 pairs and seed `20261217` at the same clock. The filtered opening book SHA-256 is `402219daef7ceb176552476fe87560e95ea96e59862b9edf97fabe5a04e20c33`.

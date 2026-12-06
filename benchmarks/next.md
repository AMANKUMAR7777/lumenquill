# Lumenquill 0.2 development benchmarks

## Engine changes

The tested Lumenquill development build is `8e054bbd`. It uses Reckless commit `8d7d1dd88eef69182b16fc10cfda0fc1daabac75`. It brings in the v60 NNUE evaluation, newer move generation, revised reductions and move ordering, and transposition table changes. These updates are from upstream Reckless. Its progress tests use color-swapped games over many thousands of trials. [Reckless source](https://github.com/codedeliveryservice/Reckless/tree/8d7d1dd88eef69182b16fc10cfda0fc1daabac75) Ã‚Â· [Reckless progress tracking](https://github.com/codedeliveryservice/Reckless/wiki/Progress-Tracking)

Lumenquill keeps first-iteration deadline checks and returns `bestmove 0000` on terminal positions. If a deadline arrives before it scores a move, it can reuse a cached move that is still legal and eligible for the search. Argument-driven searches also run to their requested limits when standard input is closed. The local Rust suite passed 29 tests, including the expired-clock fallback and `searchmoves` restrictions. The Fastchess compliance checker reached its short-clock test and flagged the missing scored info line after `go wtime 100`. The move was legal. At the default 100 ms move overhead the search has zero usable clock, so returning a fallback yields no evaluated line. [Checker transcript](results/next/uci-compliance.txt) · [Fastchess discussion](https://github.com/Disservin/fastchess/issues/925)

Stockfish 19 introduced a new evaluation architecture and quantization-aware training on hundreds of billions of positions. This experiment evaluates the existing v60 network and the code changes on one four-core PC. [Stockfish 19 release notes](https://stockfishchess.org/blog/2026/stockfish-19/)

## Match design

- Host running Windows 10 with an Intel Core i5-4570. Lumenquill uses Rust 1.100.1 and native AVX2 in a release build.
- Fastchess v1.8.3-alpha, standard chess, and the official UHO Lichess opening book. Each sampled position is played twice with the engines swapping colors. Games finish under normal chess rules. [Fastchess release](https://github.com/Disservin/fastchess/releases/tag/v1.8.3-alpha) Ã‚Â· [Opening book](https://github.com/official-stockfish/books/blob/master/UHO_Lichess_4852_v1.epd.zip)
- Stockfish used its default move overhead. Lumenquill used 75 ms of move overhead. Both Lumenquill builds used that same setting when playing each other.
- The clock-based pilots stopped on time forfeits. Both Lumenquill versions and the Stockfish development build forfeited at least once. Lumenquill 0.2 also forfeited in its retry against Stockfish 19 with two concurrent games and equal 65 ms external clock tolerance. Those matches stopped early and are recorded as reliability observations. [Fastchess command reference](https://github.com/Disservin/fastchess/blob/d7b47e8/man.md)

Use `benchmarks/paired_report.py` to verify each pair from its saved PGN and calculate head-to-head Elo and a one-sided p-value. This is an exact sign-exchange test over pair scores, conditional on the observed absolute margins. A claim of superiority in a tested configuration requires a positive score margin and a small p-value. Broader strength comparisons require evidence across hardware, time controls, and opponents. Distributed tests provide that scale. [Fishtest](https://github.com/official-stockfish/fishtest)

## Fixed-node matches

After the timed pilots, each engine received a UCI limit of 12,000 search nodes per move and a 45+0.3 safety clock. A node is counted by each engine according to its own implementation. This measures play at the requested search budget. Wall-clock playing strength and long-time-control performance still need completed tests.

Python 3.12 sampled 8,192 positions from the official UHO book using seed `20261206`. The sampled EPD SHA-256 is `4e0d60cd8e7e94a45992e46d03b8730bba63f4a1d73138f080d0c66191b62565`. Fastchess drew matched openings from that file using seed `20261212`.

```sh
python benchmarks/sample_book.py UHO_Lichess_4852_v1.epd uho-8192.epd
python benchmarks/match.py --fastchess ./fastchess --engine ./target/release/lumenquill --opponent ./stockfish --opponent-name Stockfish-19 --openings ./uho-8192.epd --output benchmarks/local/next-stockfish-19 --nodes 12000 --tc 45+0.3 --pairs 60 --seed 20261212 --concurrency 3
python benchmarks/paired_report.py benchmarks/local/next-stockfish-19/games.pgn --opponent Stockfish-19 --pairs 60
```

For the self-match, use `--opponent-name Lumenquill-0.1.1 --opponent-overhead-option MoveOverhead --pairs 80` and the 0.1.1 executable. The Stockfish development run uses the [November 30 build](https://github.com/official-stockfish/Stockfish/releases/tag/stockfish-dev-20261130-96b1f64e) and `--opponent-name Stockfish-dev-96b1f64e --pairs 16 --threads 4 --hash 128 --concurrency 1`.

| Opponent | Threads per engine | Games | Wins–draws–losses | Score | Fastchess Elo difference | One-sided p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Lumenquill 0.1.1 | 1 | [160](results/next/lumenquill-0.1.1.pgn) | 46–59–55 | 47.19% | −19.56 ± 36.86 | [0.8754](results/next/lumenquill-0.1.1.json) |
| Stockfish 19 | 1 | [120](results/next/stockfish-19.pgn) | 24–48–48 | 40.00% | −70.44 ± 41.34 | [0.9997](results/next/stockfish-19.json) |
| Stockfish dev 96b1f64e | 4 | [32](results/next/stockfish-dev.pgn) | 10–9–13 | 45.31% | −32.67 ± 99.78 | [0.8042](results/next/stockfish-dev.json) |

All 312 games finished under normal chess rules. Lumenquill scored lower against both Stockfish builds. The 160-game self-match gave no evidence of a rating gain over 0.1.1.

Fastchess paused the self-match when 0.1.1 printed a principal variation that continued past a threefold draw. The match resumed from its saved state. During the resumed run, Fastchess also flagged one case where Lumenquill 0.2 chose a legal move different from the start of its last printed variation. The PGN audit verified all 80 opening pairs and normal results. Add `--allow-pv-warnings` to the self-match command to retain games despite those two analysis-output diagnostics.


## Move generation

All three engines agreed on the number of legal leaf positions in standard chess and Chess960. These are median wall-clock times over three runs per case, including UCI command and response latency. The candidate improved on 0.1.1 in all three cases. Stockfish was faster on the starting position and Chess960. [Measurements](results/next/perft.json)

| Position | Depth | Leaf positions | Lumenquill 0.2 dev | Lumenquill 0.1.1 | Stockfish 19 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Starting position | 6 | 119,060,324 | 1.238 s | 1.666 s | 1.084 s |
| Kiwipete | 4 | 4,085,603 | 0.030 s | 0.047 s | 0.033 s |
| Chess960 | 5 | 4,032,491 | 0.043 s | 0.055 s | 0.038 s |

Reproduce the count and time comparison with `python benchmarks/perft_compare.py --engine ./lumenquill --baseline ./lumenquill-0.1.1 --stockfish ./stockfish --trials 3`. On Windows, use the corresponding `.exe` paths.

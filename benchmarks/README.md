# Benchmarks

## Test setup

Matches ran on December 6, 2026, on a four-core Intel Core i5-4570 running Windows 10. The Rust builds used rustc 1.100.1, the `x86_64-pc-windows-gnu` target, and `target-cpu=native`. The official Stockfish Windows binary selected its AVX2/BMI2 build.

Elo is relative to the named opponent under the given match settings. Initial clock calibration runs are excluded. They exposed time forfeits with a 20 ms reserve and showed that using 75 ms for Stockfish at the shortest time control materially restricted its search time.

## Lumenquill 0.1.1

| Opponent | Time control | Games | Wins–draws–losses | Score | Fastchess Elo difference |
| --- | --- | ---: | ---: | ---: | ---: |
| Stockfish 19 | 8+0.08 | [32](results/stockfish-8s.pgn) | 2–22–8 | 40.62% | −65.92 ± 69.90 |
| Stockfish 19 | 1+0.01 | [120](results/stockfish-1s.pgn) | 18–60–42 | 40.00% | −70.44 ± 43.03 |
| Reckless 0.9.0 | 1+0.01 | [80](results/reckless-1s.pgn) | 15–48–17 | 48.75% | −8.69 ± 45.24 |

Stockfish scored higher at both time controls. The revised clock policy raised Lumenquill's observed score against Reckless from 39.38% to 48.75% on the same 40 opening pairs.

## Search throughput and verification

The built-in `bench 64 1 14` and `bench 64 4 14` commands searched the inherited position suite at depth 14 with 64 MiB of hash. One-thread runs visited exactly 7,855,288 nodes on all three builds. Multithreaded node totals vary with worker scheduling.

| Build | Threads | Runs | Median nodes/second |
| --- | ---: | ---: | ---: |
| Reckless 0.9.0 | 1 | 5 | 515,041 |
| Lumenquill 0.1.0 | 1 | 5 | 497,735 |
| Lumenquill 0.1.0 | 4 | 3 | 1,558,187 |
| Lumenquill 0.1.1 | 1 | 3 | 480,868 |
| Lumenquill 0.1.1 | 4 | 1 | 1,211,743 |

The standard native release binaries used AVX2. The Windows GNU Rust toolchain lacked the runtime for profile-guided optimization. [Initial speed samples](results/clock-experiment-throughput.tsv) · [Release speed samples](results/throughput.tsv)

The release passed all 11 Rust tests. Starting-position `perft 6` counted 119,060,324 leaf positions. All 480 reported games completed under normal chess rules, and the saved PGNs contain 240 verified color-swapped opening pairs.

## Earlier clock experiment

The [0.1.0 build](https://github.com/AMANKUMAR7777/lumenquill/tree/f9de10d) allowed longer search iterations before attempting to save time for later moves. The 80-game Reckless match found a regression at 1+0.01. Version 0.1.1 restored Reckless's iteration budget and kept the first-iteration deadline checks and root move storage changes.

| Opponent | Time control | Games | Wins–draws–losses | Score | Fastchess Elo difference |
| --- | --- | ---: | ---: | ---: | ---: |
| Stockfish 19 | 8+0.08 | [48](results/clock-experiment-stockfish-8s.pgn) | 1–40–7 | 43.75% | −43.66 ± 36.89 |
| Stockfish 19 | 1+0.01 | [120](results/clock-experiment-stockfish-1s.pgn) | 17–55–48 | 37.08% | −91.83 ± 47.04 |
| Reckless 0.9.0 | 1+0.01 | [80](results/clock-experiment-reckless-1s.pgn) | 14–35–31 | 39.38% | −74.97 ± 62.37 |

## Reproduce the matches

Build Lumenquill and [Reckless 0.9.0](https://github.com/codedeliveryservice/Reckless/tree/v0.9.0) with the same Rust toolchain and `cargo build --release --locked --no-default-features`. Download the official [Stockfish 19 release](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19), [Fastchess v1.8.3-alpha](https://github.com/Disservin/fastchess/releases/tag/v1.8.3-alpha), and the [8moves_v3 opening book](https://github.com/official-stockfish/books/blob/master/8moves_v3.pgn.zip). Unzip the opening book before running the match.

```sh
python benchmarks/match.py --fastchess ./fastchess --engine ./target/release/lumenquill --opponent ./stockfish --opponent-name Stockfish-19 --openings ./8moves_v3.pgn --output benchmarks/local/stockfish-8s --tc 8+0.08 --pairs 16 --seed 20261207 --concurrency 3
```

Use `--tc 1+0.01 --pairs 60 --seed 20261206` for the shorter Stockfish match. For the Reckless match use `--opponent ./reckless --opponent-name Reckless-0.9.0 --opponent-overhead-option MoveOverhead --tc 1+0.01 --pairs 40 --seed 20261208`. To reproduce the earlier clock experiment at 8+0.08, build commit `f9de10d` and use `--pairs 24`. Use a separate `--output` directory for each match. On Windows, use the executable paths ending in `.exe`.

Each opening is played twice with colors reversed. Both sides use one search thread and 64 MiB of hash. The two Rust engines use 75 ms of UCI move overhead. Stockfish uses its shipped default of 10 ms. Its clock manager deducts overhead across the number of moves it expects to play, so giving it 75 ms can leave it searching for only a few milliseconds per move at ultrashort controls. [Stockfish time manager](https://github.com/official-stockfish/Stockfish/blob/sf_19/src/timeman.cpp)

Fastchess saves PGNs with clock and node data and stops on an engine warning. Games use standard chess termination rules. Times are seconds per side plus seconds per move.

The openings PGN had SHA-256 `5835239f88cc2c7511b177c32392a69f3ede21819cf0616f80a7f907cd21d17e`. The NNUE file used by both Rust builds was `v54-5478683c.nnue` with SHA-256 `5478683cb1bababde29ae8f29468a99846726548fc6a0ed54cac40ab6d38efbf`.

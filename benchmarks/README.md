# Benchmarks

## Reproduce the matches

Build Lumenquill and [Reckless 0.9.0](https://github.com/codedeliveryservice/Reckless/tree/v0.9.0) with the same Rust toolchain and `cargo build --release --locked --no-default-features`. Download the official [Stockfish 19 release](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19), [Fastchess v1.8.3-alpha](https://github.com/Disservin/fastchess/releases/tag/v1.8.3-alpha), and the [8moves_v3 opening book](https://github.com/official-stockfish/books/blob/master/8moves_v3.pgn.zip). Unzip the opening book before running the match.

```sh
python benchmarks/match.py --fastchess ./fastchess --engine ./target/release/lumenquill \
  --opponent ./stockfish --opponent-name Stockfish-19 --openings ./8moves_v3.pgn \
  --output benchmarks/local/stockfish-8s --tc 8+0.08 --pairs 24 --seed 20261207 --concurrency 3
```

Use `--tc 1+0.01 --pairs 60 --seed 20261206` for the shorter Stockfish match. For the Reckless match use `--opponent ./reckless --opponent-name Reckless-0.9.0 --opponent-overhead-option MoveOverhead --tc 1+0.01 --pairs 40 --seed 20261208`. Use a separate `--output` directory for each match. On Windows, use the executable paths ending in `.exe`.

Each opening is played twice with colors reversed. Both sides use one search thread and 64 MiB of hash. The two Rust engines use 75 ms of UCI move overhead. Stockfish uses its shipped default of 10 ms. Its clock manager deducts overhead across the number of moves it expects to play, so giving it 75 ms can leave it searching for only a few milliseconds per move at ultrashort controls. [Stockfish time manager](https://github.com/official-stockfish/Stockfish/blob/sf_19/src/timeman.cpp)

Fastchess saves PGNs with clock and node data and stops on an engine warning. Games use standard chess termination rules. Times are seconds per side plus seconds per move.

The openings PGN had SHA-256 `5835239f88cc2c7511b177c32392a69f3ede21819cf0616f80a7f907cd21d17e`. The NNUE file used by both Rust builds was `v54-5478683c.nnue` with SHA-256 `5478683cb1bababde29ae8f29468a99846726548fc6a0ed54cac40ab6d38efbf`.

# Lumenquill

Lumenquill is a Rust chess engine for UCI-compatible GUIs. It builds on [Reckless 0.9.0](https://github.com/codedeliveryservice/Reckless/tree/v0.9.0), with changes to search memory and time management.

- Each root move stores a compact principal variation. Each search worker reuses one scratch table across candidate moves.
- The time manager preserves the soft search budget at short clocks and checks deadlines more frequently when time is tight.
- UCI searches on checkmate or stalemate return `bestmove 0000`.

The [benchmark report](benchmarks/README.md) describes the matches against Stockfish 19 and Reckless 0.9.0. It includes the settings and game records.

## Build and run

Install a recent stable Rust toolchain, Git, and `curl`. The first build downloads the pinned NNUE evaluation network from [Reckless Networks](https://github.com/codedeliveryservice/RecklessNetworks/releases/tag/networks).

```sh
git clone https://github.com/AMANKUMAR7777/lumenquill.git
cd lumenquill
cargo build --release --locked --no-default-features
```

Add `target/release/lumenquill` (or `target\release\lumenquill.exe` on Windows) as a UCI engine in a chess GUI. The release build uses instructions supported by the build machine's CPU on the targets listed in [.cargo/config.toml](.cargo/config.toml).

For Syzygy endgame tablebase support, install Clang and libclang and build with `--features syzygy`. Set the `SyzygyPath` UCI option to your tablebase directory.

### Command-line checks

```sh
cargo test --locked --no-default-features
cargo run --release --locked --no-default-features -- "perft 6"
cargo run --release --locked --no-default-features -- "bench 64 1 14"
```

The three `bench` arguments are hash size in MiB, thread count, and search depth. The engine also supports standard UCI position and search commands, including Chess960 and MultiPV.

## Attribution and license

The [Reckless source](https://github.com/codedeliveryservice/Reckless/tree/0e92358f5acd66e5ac77b1bf558202e47c515435) and its Git history are the foundation of Lumenquill. Credit for the original engine and its evaluation goes to Arseniy Surkov, Shahin M. Shahin, Styx, and the [Reckless contributors](https://github.com/codedeliveryservice/Reckless/graphs/contributors). The vendored [Fathom tablebase probe](deps/Fathom) includes its own license. Lumenquill source is available under the [GNU AGPL version 3](LICENSE).

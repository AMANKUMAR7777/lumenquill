# Lumenquill

Lumenquill is a Rust chess engine for UCI-compatible GUIs. The 0.2 development build uses [Reckless development commit 8d7d1dd](https://github.com/codedeliveryservice/Reckless/tree/8d7d1dd88eef69182b16fc10cfda0fc1daabac75) and its v60 NNUE network. Lumenquill 0.1.1 was based on Reckless 0.9.0.

- Each root move stores a compact principal variation. Each search worker reuses one scratch table across candidate moves.
- The time manager enforces deadlines from the first search iteration and checks them more frequently when time is tight.
- UCI searches on checkmate or stalemate return `bestmove 0000`. If time expires before the first depth finishes, the search can reuse a cached move that remains legal and eligible.

The [search efficiency experiment](benchmarks/speed.md) measures the newer candidate. The [0.2 development benchmarks](benchmarks/next.md) cover the new build. The [0.1.1 benchmark report](benchmarks/README.md) contains the previous release’s match settings and game records.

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

The [Reckless source](https://github.com/codedeliveryservice/Reckless/tree/8d7d1dd88eef69182b16fc10cfda0fc1daabac75) and its Git history are the foundation of Lumenquill. Credit for the original engine and its evaluation goes to Arseniy Surkov, Shahin M. Shahin, Styx, and the [Reckless contributors](https://github.com/codedeliveryservice/Reckless/graphs/contributors). The vendored [Fathom tablebase probe](deps/Fathom) includes its own license. Lumenquill source is available under the [GNU AGPL version 3](LICENSE).

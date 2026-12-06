use std::process::Command;

fn run(commands: &[&str]) -> String {
    let output = Command::new(env!("CARGO_BIN_EXE_lumenquill")).args(commands).output().unwrap();
    assert!(output.status.success(), "{}", String::from_utf8_lossy(&output.stderr));
    String::from_utf8(output.stdout).unwrap()
}

#[test]
fn terminal_positions_return_null_move() {
    let mate = "position fen 7k/6Q1/6K1/8/8/8/8/8 b - - 0 1";
    let stalemate = "position fen 7k/5Q2/6K1/8/8/8/8/8 b - - 0 1";

    for position in [mate, stalemate] {
        assert_eq!(run(&[position, "go depth 2"]).lines().last(), Some("bestmove 0000"));
    }
}

#[test]
fn an_expired_clock_still_returns_a_legal_move() {
    let output = run(&["position startpos", "go wtime 0 btime 0"]);
    let best_move = output.trim().strip_prefix("bestmove ").unwrap();
    assert!(
        [
            "a2a3", "b2b3", "c2c3", "d2d3", "e2e3", "f2f3", "g2g3", "h2h3", "a2a4", "b2b4", "c2c4", "d2d4", "e2e4",
            "f2f4", "g2g4", "h2h4", "b1a3", "b1c3", "g1f3", "g1h3",
        ]
        .contains(&best_move)
    );
}

#[test]
fn each_root_candidate_reports_its_own_variation() {
    let output = run(&["setoption name MultiPV value 3", "position startpos", "go depth 3"]);
    let lines = output
        .lines()
        .filter(|line| line.starts_with("info depth 3 "))
        .filter_map(|line| line.split_once(" pv ").map(|(_, pv)| pv))
        .collect::<Vec<_>>();

    assert_eq!(lines.len(), 3, "{output}");
    let first_moves =
        lines.iter().map(|line| line.split_whitespace().next().unwrap()).collect::<std::collections::HashSet<_>>();
    assert_eq!(first_moves.len(), 3, "{output}");
    assert!(output.contains(&format!("bestmove {}", lines[0].split_whitespace().next().unwrap())));
}

#[test]
fn an_expired_clock_reuses_a_cached_move_when_eligible() {
    let output = run(&["position startpos", "go depth 6", "go wtime 0 btime 0", "go wtime 0 btime 0 searchmoves a2a3"]);
    let moves = output.lines().filter_map(|line| line.strip_prefix("bestmove ")).collect::<Vec<_>>();
    assert_eq!(moves.len(), 3, "{output}");
    assert_ne!(moves[0], "a2a3", "{output}");
    assert_eq!(moves[1], moves[0], "{output}");
    assert_eq!(moves[2], "a2a3", "{output}");
}

#[test]
fn game_clock_returns_the_forced_move_and_fixed_depth_still_searches() {
    let position = "position fen 8/8/8/8/8/8/r1k5/K7 w - - 0 1";
    let timed = run(&[position, "go wtime 2000 btime 2000"]);
    assert!(timed.contains("info string only one eligible move"), "{timed}");
    assert_eq!(timed.lines().last(), Some("bestmove a1a2"));

    let analysis = run(&[position, "go depth 2"]);
    assert!(analysis.contains("info depth 2"), "{analysis}");
    assert_eq!(analysis.lines().last(), Some("bestmove a1a2"));
}

#[test]
fn node_limited_workers_reset_their_counts_between_searches() {
    let output = run(&["setoption name Threads value 2", "position startpos", "go nodes 4096", "go nodes 4096"]);
    assert_eq!(output.matches("bestmove ").count(), 2, "{output}");

    for search in output.split("bestmove ").take(2) {
        let reports: Vec<u64> = search
            .lines()
            .filter(|line| line.starts_with("info depth "))
            .filter_map(|line| line.split_once(" nodes ")?.1.split_whitespace().next()?.parse().ok())
            .collect();
        assert!(reports.first().is_some_and(|&nodes| nodes < 4096), "{output}");
        assert!(reports.last().is_some_and(|&nodes| nodes >= 4096), "{output}");
    }
}

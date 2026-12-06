use std::time::Duration;
#[cfg(not(target_arch = "wasm32"))]
use std::time::Instant;
#[cfg(target_arch = "wasm32")]
use web_time::Instant;

use crate::thread::ThreadData;

#[derive(Clone, Debug)]
pub enum Limits {
    Infinite,
    Depth(i32),
    Time(u64),
    Nodes(u64),
    Mate(u64),
    Fischer(u64, u64),
    Cyclic(u64, u64, u64),
}

const TIME_OVERHEAD_MS: u64 = 15;

#[derive(Clone)]
pub struct TimeManager {
    limits: Limits,
    start_time: Instant,
    soft_bound: Duration,
    hard_bound: Duration,
    clock_check_mask: u64,
}

impl TimeManager {
    pub fn new(limits: Limits, fullmove_number: usize, move_overhead: u64) -> Self {
        let (soft, hard) = match limits {
            Limits::Time(ms) => (ms, ms),
            Limits::Fischer(main, inc) => {
                let soft_scale = 0.0594 - 0.0492 * (-0.0386 * fullmove_number as f64).exp();
                let hard_scale = 0.7281;

                let soft_bound = (soft_scale * main.saturating_sub(move_overhead) as f64 + 0.75 * inc as f64) as u64;
                let hard_bound = (hard_scale * main.saturating_sub(move_overhead) as f64 + 0.75 * inc as f64) as u64;

                (soft_bound.min(main.saturating_sub(move_overhead)), hard_bound.min(main.saturating_sub(move_overhead)))
            }
            Limits::Cyclic(main, inc, moves) => {
                let main = main.saturating_sub(move_overhead);
                let base = (main as f64 / moves.max(1) as f64) + 0.75 * inc as f64;

                ((base as u64).min(main), ((5.0 * base) as u64).min(main))
            }
            _ => (u64::MAX, u64::MAX),
        };

        Self {
            limits,
            start_time: Instant::now(),
            soft_bound: Duration::from_millis(soft.saturating_sub(TIME_OVERHEAD_MS)),
            hard_bound: Duration::from_millis(hard - (hard / 8).min(TIME_OVERHEAD_MS)),
            clock_check_mask: match hard {
                0..=32 => 63,
                33..=249 => 255,
                _ => 2047,
            },
        }
    }

    pub fn elapsed(&self) -> Duration {
        self.start_time.elapsed()
    }

    pub fn soft_limit(&self, td: &ThreadData, multiplier: impl Fn() -> f32) -> bool {
        match self.limits {
            Limits::Infinite | Limits::Depth(_) | Limits::Mate(_) => false,
            Limits::Nodes(maximum) => td.total_nodes() >= maximum,
            Limits::Time(_) => self.elapsed() >= self.hard_bound,
            _ => {
                let soft = Duration::from_secs_f32(self.soft_bound.as_secs_f32() * multiplier());
                self.elapsed() >= soft.min(self.hard_bound)
            }
        }
    }

    pub fn check_time(&self, td: &ThreadData) -> bool {
        match self.limits {
            Limits::Infinite | Limits::Depth(_) | Limits::Mate(_) => false,
            Limits::Nodes(maximum) => td.completed_depth > 0 && td.total_nodes() > maximum,
            _ => td.nodes() & self.clock_check_mask == 0 && self.elapsed() >= self.hard_bound,
        }
    }

    pub fn limits(&self) -> Limits {
        self.limits.clone()
    }

    pub fn clock_expired(&self) -> bool {
        self.use_time_management() && self.elapsed() >= self.hard_bound
    }

    pub fn uses_game_clock(&self) -> bool {
        matches!(self.limits, Limits::Fischer(..) | Limits::Cyclic(..))
    }

    pub fn use_time_management(&self) -> bool {
        matches!(self.limits, Limits::Fischer(..) | Limits::Cyclic(..) | Limits::Time(_))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cyclic_clock_caps_the_budget_before_the_increment_is_awarded() {
        let clock = TimeManager::new(Limits::Cyclic(110, 1000, 1), 1, 20);
        assert_eq!(clock.soft_bound, Duration::from_millis(75));
        assert!(clock.hard_bound < Duration::from_millis(90));
        assert_eq!(clock.clock_check_mask, 255);
    }
}

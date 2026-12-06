use std::time::{Duration, Instant};

use crate::thread::{Status, ThreadData};

#[derive(Clone, Debug)]
pub enum Limits {
    Infinite,
    Depth(i32),
    Time(u64),
    Nodes(u64),
    Fischer(u64, u64),
    Cyclic(u64, u64, u64),
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use super::{Limits, TimeManager};

    #[test]
    fn short_clocks_reserve_time_and_poll_more_often() {
        let clock = TimeManager::new(Limits::Fischer(200, 30), 1, 20);

        assert_eq!(clock.soft_bound, Duration::from_millis(12));
        assert_eq!(clock.clock_check_mask, 255);
        assert!(clock.hard_bound < Duration::from_millis(180));
    }

    #[test]
    fn cyclic_clock_spends_only_time_already_available() {
        let clock = TimeManager::new(Limits::Cyclic(110, 1000, 1), 1, 20);

        assert_eq!(clock.soft_bound, Duration::from_millis(75));
        assert!(clock.hard_bound <= Duration::from_millis(90));
    }
}

const MAX_SEARCH_RESERVE_MS: u64 = 15;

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
                let main = main.saturating_sub(move_overhead);
                let soft_scale = 0.024 + 0.042 * (1.0 - (-0.045 * fullmove_number as f64).exp());
                let hard_scale = 0.742;

                let soft = (soft_scale * main as f64 + 0.75 * inc as f64) as u64;
                let hard = (hard_scale * main as f64 + 0.75 * inc as f64) as u64;
                (soft.min(main), hard.min(main))
            }
            Limits::Cyclic(main, inc, moves) => {
                let main = main.saturating_sub(move_overhead);
                let base = main as f64 / moves.max(1) as f64 + 0.75 * inc as f64;
                ((base as u64).min(main), ((5.0 * base) as u64).min(main))
            }
            _ => (u64::MAX, u64::MAX),
        };

        // Leave enough time for subsequent moves at the soft target. At the
        // hard deadline, scale the reserve down when little time remains.
        let reserve = (hard / 8).min(MAX_SEARCH_RESERVE_MS);

        Self {
            limits,
            start_time: Instant::now(),
            soft_bound: Duration::from_millis(soft.saturating_sub(MAX_SEARCH_RESERVE_MS)),
            hard_bound: Duration::from_millis(hard - reserve),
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
            Limits::Infinite => false,
            Limits::Depth(maximum) => td.completed_depth >= maximum,
            Limits::Nodes(maximum) => td.shared.nodes.aggregate() >= maximum,
            Limits::Time(_) => self.elapsed() >= self.hard_bound,
            _ => {
                let soft = Duration::from_secs_f32(self.soft_bound.as_secs_f32() * multiplier());
                self.elapsed() >= soft.min(self.hard_bound)
            }
        }
    }

    pub fn check_time(&self, td: &ThreadData) -> bool {
        let nodes = td.nodes();
        if td.completed_depth > 0 && nodes & 2047 == 2047 && td.shared.status.get() == Status::STOPPED {
            return true;
        }

        match self.limits {
            Limits::Infinite | Limits::Depth(_) => false,
            Limits::Nodes(maximum) => td.completed_depth > 0 && td.shared.nodes.aggregate() > maximum,
            _ => td.id == 0 && nodes & self.clock_check_mask == 0 && self.elapsed() >= self.hard_bound,
        }
    }

    pub fn limits(&self) -> Limits {
        self.limits.clone()
    }
}

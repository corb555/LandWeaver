from collections import deque
import time
from typing import Optional


class JobEta:
    """Estimate remaining time from  progress samples."""

    MAX_SAMPLES = 12
    MIN_TIME_DELTA_S = 1e-6
    MIN_PROGRESS_DELTA = 1e-6
    ETA_SMOOTHING_ALPHA = 0.25

    def __init__(self) -> None:
        """Initialize estimator state."""
        self._prev_time: Optional[float] = None
        self._prev_perc: float = 0.0
        self._intervals: deque[tuple[float, float]] = deque(maxlen=self.MAX_SAMPLES)
        self._smoothed_eta_s: Optional[float] = None

    def reset(self) -> None:
        """Reset estimator state for a new job."""
        self._prev_time = None
        self._prev_perc = 0.0
        self._intervals.clear()
        self._smoothed_eta_s = None

    def update(self, progress_pct: float) -> Optional[float]:
        """Update estimator and return remaining seconds.

        Args:
            progress_pct: Progress percentage in the range 0..100.

        Returns:
            Estimated remaining seconds, or None if not enough information.
        """
        now = time.perf_counter()
        pct = max(0.0, min(100.0, float(progress_pct)))

        if pct >= 100.0:
            self._prev_time = now
            self._prev_perc = pct
            self._intervals.clear()
            self._smoothed_eta_s = 0.0
            return 0.0

        if self._prev_time is not None:
            dt = now - self._prev_time
            dp = pct - self._prev_perc

            if (
                    self._prev_perc > 0.0 and dp > self.MIN_PROGRESS_DELTA and dt >
                    self.MIN_TIME_DELTA_S):
                self._intervals.append((dp, dt))

        self._prev_time = now
        self._prev_perc = pct

        if not self._intervals:
            return None

        total_dp = sum(dp for dp, _ in self._intervals)
        total_dt = sum(dt for _, dt in self._intervals)

        if total_dp <= 0.0 or total_dt <= 0.0:
            return None

        avg_rate_pct_per_s = total_dp / total_dt
        remaining_work = 100.0 - pct
        raw_eta_s = max(remaining_work / avg_rate_pct_per_s, 0.0)

        if self._smoothed_eta_s is None:
            self._smoothed_eta_s = raw_eta_s
        else:
            alpha = self.ETA_SMOOTHING_ALPHA
            self._smoothed_eta_s = (
                alpha * raw_eta_s
                + (1.0 - alpha) * self._smoothed_eta_s
            )

        return self._smoothed_eta_s

    @staticmethod
    def format_eta(seconds: Optional[float]) -> str:
        """Format ETA as HH:MM:SS or MM:SS."""
        if seconds is None:
            return ""
        if seconds <= 0:
            return "00:00"

        total = int(round(seconds))
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}s"
        return f"{minutes:02d}:{secs:02d}s"

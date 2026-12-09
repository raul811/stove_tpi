"""Rolling water-temperature trend (°C/h) computed from the sensor's own history."""
from __future__ import annotations

from collections import deque

from homeassistant.util import dt as dt_util


class TrendCalculator:
    def __init__(self, window_min: float) -> None:
        self.window = max(60.0, float(window_min) * 60)
        self._s: deque[tuple[float, float]] = deque()

    def add(self, value) -> None:
        if value is None:
            return
        t = dt_util.utcnow().timestamp()
        self._s.append((t, float(value)))
        cutoff = t - self.window
        while self._s and self._s[0][0] < cutoff:
            self._s.popleft()

    @property
    def per_hour(self):
        """Least-squares slope in °C per hour, or None until enough data exists."""
        if len(self._s) < 3:
            return None
        now = dt_util.utcnow().timestamp()
        if now - self._s[-1][0] > self.window:
            return None   # sensor stopped reporting
        t0 = self._s[0][0]
        if self._s[-1][0] - t0 < self.window * 0.5:
            return None   # not enough history yet
        xs = [t - t0 for t, _ in self._s]
        ys = [v for _, v in self._s]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        den = sum((x - mx) ** 2 for x in xs)
        if den == 0:
            return None
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
        return round(slope * 3600, 2)

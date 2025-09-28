# network_monitor/outages.py
from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass
import time

# Compute logs dir relative to the package (same as logsetup.py)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTAGES_LOG_PATH: Path = PROJECT_ROOT / "logs" / "outages.log"


@dataclass
class OpenOutage:
    host: str
    t0_epoch: float  # when outage started (epoch seconds)


class OutageTracker:
    """
    Tracks outages by target and persists START/END records to outages.log.
    Format:
      YYYY-MM-DD HH:MM:SS | START | target=<name> | host=<host> | t0=<epoch>
      YYYY-MM-DD HH:MM:SS | END   | target=<name> | host=<host> | t0=<epoch> | t1=<epoch> | duration_s=<seconds>
    """

    def __init__(self, path: Path | None = None):
        self.path: Path = path or OUTAGES_LOG_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.active: dict[str, OpenOutage] = self._load_open_outages()

    @staticmethod
    def _now_local_str() -> str:
        # local wall-clock time, no tz info (matches your logging style)
        from datetime import datetime

        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _append_line(self, line: str) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line.rstrip() + "\n")

    def _load_open_outages(self) -> dict[str, OpenOutage]:
        """
        Reconstruct any outages that were STARTed but not ENDed (process may have stopped).
        Last unmatched START per target wins.
        """
        active: dict[str, OpenOutage] = {}
        if not self.path.exists():
            return active

        try:
            with self.path.open("r", encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    # very lightweight parse based on markers
                    if " | START | " in line:
                        # extract target, host, t0 epoch
                        tgt = _kv(line, "target")
                        host = _kv(line, "host")
                        t0s = _kv(line, "t0")
                        if tgt and host and t0s:
                            try:
                                active[tgt] = OpenOutage(host=host, t0_epoch=float(t0s))
                            except ValueError:
                                pass
                    elif " | END   | " in line:
                        tgt = _kv(line, "target")
                        if tgt and tgt in active:
                            # outage ended; clear it
                            active.pop(tgt, None)
        except Exception:
            # If the file is partially corrupted, fail open (no active outages)
            return {}

        return active

    def start_outage(
        self, *, target: str, host: str, now_epoch: float | None = None
    ) -> None:
        """Record outage start for `target` if not already active."""
        if target in self.active:
            return  # already tracking this outage
        t0 = time.time() if now_epoch is None else now_epoch
        self.active[target] = OpenOutage(host=host, t0_epoch=t0)
        ts = self._now_local_str()
        self._append_line(f"{ts} | START | target={target} | host={host} | t0={t0:.3f}")

    def end_outage(self, *, target: str, now_epoch: float | None = None) -> None:
        """Record outage end for `target` if it was active."""
        oo = self.active.get(target)
        if not oo:
            return
        t1 = time.time() if now_epoch is None else now_epoch
        duration = max(0.0, t1 - oo.t0_epoch)
        ts = self._now_local_str()
        self._append_line(
            f"{ts} | END   | target={target} | host={oo.host} | t0={oo.t0_epoch:.3f} | t1={t1:.3f} | duration_s={duration:.3f}"
        )
        self.active.pop(target, None)


def _kv(line: str, key: str) -> str | None:
    """Extract value for 'key=' from a pipe-delimited log line."""
    key_eq = key + "="
    for part in line.split("|"):
        part = part.strip()
        if part.startswith(key_eq):
            return part[len(key_eq) :]
    return None

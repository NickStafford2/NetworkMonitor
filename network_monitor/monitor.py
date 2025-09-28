#!/usr/bin/env python3

from dataclasses import dataclass
import time
import logging

from .config import INTERVAL_SECONDS, TARGETS
from .logsetup import setup_logging
from .timeutil import now
from .net import ping, traceroute
from .outages import OutageTracker


@dataclass
class TargetStatus:
    host: str
    ok: bool
    latency: float | None
    raw: str


StatusMap = dict[str, TargetStatus]


@dataclass
class WatchState:
    last_all_ok: bool | None = None  # None at start, then True/False
    prev_ok_by_target: dict[str, bool] | None = None


def check_targets(targets: dict[str, str]) -> tuple[StatusMap, bool]:
    """
    Ping all targets once.

    Returns:
        (statuses, any_fail)
    """
    statuses: StatusMap = {}
    any_fail = False
    for name, host in targets.items():
        ok, latency, raw = ping(host)
        statuses[name] = TargetStatus(host=host, ok=ok, latency=latency, raw=raw)
        if not ok:
            any_fail = True
    return statuses, any_fail


def log_success_cycle(statuses: StatusMap, state: WatchState) -> None:
    """Log a single concise success line and 'RESTORED' transition if applicable."""
    ts = now()
    lat_str = ", ".join(
        f"{name}={st.latency}ms" if st.latency is not None else f"{name}=ok"
        for name, st in statuses.items()
    )
    logging.info(f"{ts} | OK | all targets reachable | {lat_str}")

    if state.last_all_ok is False:
        logging.info(f"{ts} | RESTORED | connectivity restored to all targets")

    state.last_all_ok = True


def handle_failures(statuses: StatusMap, state: WatchState) -> None:
    """
    For each failed target:
      - Log initial failure
      - Retry ping once
      - If still failing, run traceroute and log output
    """
    ts = now()
    logging.info(f"{ts} | ISSUE | one or more targets unreachable")

    for name, st in statuses.items():
        if st.ok:
            continue

        logging.info(f"{ts} | FAIL  | {name} ({st.host}) | initial ping failed")

        ok2, latency2, _ = ping(st.host)
        if ok2:
            latency_str = f"{latency2}ms" if latency2 is not None else "n/a"
            logging.info(
                f"{ts} | RETRY | {name} ({st.host}) reachable on retry | latency={latency_str}"
            )
            # Mark as success for subsequent state if all others are OK next loop
        else:
            logging.info(
                f"{ts} | RETRY | {name} ({st.host}) still failing; running traceroute..."
            )
            trc_code, trc_out, trc_err = traceroute(st.host)
            if trc_code == 0 and trc_out:
                for line in trc_out.splitlines():
                    logging.info(f"{ts} | TRACE | {name} | {line}")
            else:
                logging.info(
                    f"{ts} | TRACE | {name} | traceroute error: {trc_err or 'non-zero exit'}"
                )

    state.last_all_ok = False


def _update_outage_transitions(
    tracker: OutageTracker, state: WatchState, statuses: StatusMap
) -> None:
    """
    Compare current OK/FAIL to previous values and emit outage START/END records.
    """
    if state.prev_ok_by_target is None:
        state.prev_ok_by_target = {}
        # Initialize from any open outages found on disk:
        for name, st in statuses.items():
            # If tracker already has an active outage for this target, set previous ok=False
            prev_ok = name not in tracker.active
            state.prev_ok_by_target[name] = prev_ok

    # Process transitions
    for name, st in statuses.items():
        prev_ok = state.prev_ok_by_target.get(name, True)
        now_ok = st.ok
        if prev_ok and not now_ok:
            # OK -> FAIL
            tracker.start_outage(target=name, host=st.host)
        elif (not prev_ok) and now_ok:
            # FAIL -> OK
            tracker.end_outage(target=name)
        state.prev_ok_by_target[name] = now_ok


def sleep_to_cadence(start_ts: float, interval_s: float) -> None:
    elapsed = time.monotonic() - start_ts
    time.sleep(max(0.0, interval_s - elapsed))


def main() -> None:
    setup_logging()
    state = WatchState()
    tracker = OutageTracker()

    try:
        while True:
            cycle_start = time.monotonic()

            statuses, any_fail = check_targets(TARGETS)
            _update_outage_transitions(tracker, state, statuses)

            if not any_fail:
                log_success_cycle(statuses, state)
            else:
                handle_failures(statuses, state)

            sleep_to_cadence(cycle_start, INTERVAL_SECONDS)

    except KeyboardInterrupt:
        logging.info(f"{now()} | watcher stopped by user")


if __name__ == "__main__":
    main()

from __future__ import annotations
import subprocess
from typing import Sequence, Tuple

# Ping settings: 1 echo, wait up to 1s for reply
PING_CMD = ["ping", "-c", "1", "-W", "1"]

# Traceroute settings: numeric, 1 probe per hop, 2s wait, 20 max hops
TRACEROUTE_BASE = ["traceroute", "-n", "-q", "1", "-w", "2", "-m", "20"]
# ----------------------------


def run(cmd: Sequence[str]) -> tuple[int, str, str]:
    """
    Run a shell command.

    Args:
        cmd: The command to run, e.g. ["ping", "-c", "1", "google.com"]

    Returns:
        A tuple of:
        - return code (0 = success)
        - stdout (stripped)
        - stderr (stripped, or message if error)
    """
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, check=False)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except FileNotFoundError as e:
        # 127 is the conventional "command not found" exit code
        return 127, "", str(e)


def ping(host: str) -> Tuple[bool, float | None, str]:
    """
    Ping a host once.

    Args:
        host: hostname or IP address to ping.

    Returns:
        A tuple of:
        - ok: whether the ping succeeded
        - latency_ms: round-trip time in milliseconds (None if not available)
        - output: stdout or error message from ping
    """
    code, out, err = run(PING_CMD + [host])
    if code != 0:
        return False, None, out or err

    latency = _parse_latency(out)
    return True, latency, out


def _parse_latency(ping_output: str) -> float | None:
    """
    Extract the latency (in ms) from ping command output.

    Args:
        ping_output: full stdout from the ping command.

    Returns:
        The latency in ms as a float, or None if parsing failed.
    """
    for line in ping_output.splitlines():
        if "time=" in line:
            try:
                return float(line.split("time=")[1].split()[0])
            except ValueError:
                return None
    return None


def traceroute(host: str) -> Tuple[int, str, str]:
    """
    Run traceroute on the given host.

    Args:
        host: hostname or IP address to trace.

    Returns:
        A tuple of:
        - returncode: exit code from traceroute (0 = success)
        - stdout: traceroute output text
        - stderr: error message if any
    """
    return run(TRACEROUTE_BASE + [host])

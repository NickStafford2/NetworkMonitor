import logging

from pathlib import Path

from .timeutil import now

# Logging directory (relative to project root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"


# Generate a timestamped log file name
def make_log_path(prefix: str = "network_monitor") -> Path:
    timestamp = now()
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return LOGS_DIR / f"{prefix}_{timestamp}.log"


def setup_logging() -> None:
    """
    Configure logging to write both to a timestamped file and console.
    """
    log_path = make_log_path()

    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logging.info(f"{now()} | watcher started | log: {log_path}")

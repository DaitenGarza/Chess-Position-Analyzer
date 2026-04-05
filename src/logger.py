"""Simple timestamped console logger."""

import time


def log(msg: str) -> None:
    """Print a timestamped log message to the console."""
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {msg}", flush=True)

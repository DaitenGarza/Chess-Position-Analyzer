#!/usr/bin/env python3
"""
Chess Position Analyzer — Entry Point

A real-time chess position analysis tool that reads live games
from Chess.com and provides Stockfish-powered evaluation.

Usage:
    python run.py
    python run.py --stockfish "C:\\path\\to\\stockfish.exe"
    python run.py --time 10 --threads 4 --hash 1024

For all options:
    python run.py --help
"""

import os
import sys
import json
import argparse

from src.logger import log
from src.main import ChessAnalyzer

# ── Default configuration ────────────────────────────────────────────────────

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "config.json")


def load_config() -> dict:
    """Load settings from config.json, falling back to defaults."""
    defaults = {
        "stockfish": {
            "path": "",
            "threads": 0,
            "hash_mb": 2048,
            "move_time": 15.0,
        },
        "chrome": {
            "port": 9222,
        },
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                user_config = json.load(f)
            # Merge user config over defaults
            for section in defaults:
                if section in user_config:
                    defaults[section].update(user_config[section])
        except (json.JSONDecodeError, IOError) as exc:
            log(f"[warn] Could not read config.json: {exc}")
    return defaults


def parse_args(config: dict) -> argparse.Namespace:
    """Parse command-line arguments with config.json values as defaults."""
    sf = config["stockfish"]
    chrome = config["chrome"]
    threads_default = sf["threads"] if sf["threads"] > 0 else (os.cpu_count() or 4)

    parser = argparse.ArgumentParser(
        description="Chess Position Analyzer — Real-time Stockfish evaluation for Chess.com"
    )
    parser.add_argument(
        "--stockfish",
        default=sf["path"],
        metavar="PATH",
        help=f"Path to Stockfish executable (default: config.json)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=chrome["port"],
        help=f"Chrome remote debugging port (default: {chrome['port']})",
    )
    parser.add_argument(
        "--time",
        type=float,
        default=sf["move_time"],
        metavar="SECONDS",
        help=f"Analysis time per move in seconds (default: {sf['move_time']})",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=threads_default,
        help=f"CPU threads for Stockfish (default: {threads_default})",
    )
    parser.add_argument(
        "--hash",
        type=int,
        default=sf["hash_mb"],
        dest="hash_mb",
        help=f"Hash table size in MB (default: {sf['hash_mb']})",
    )
    return parser.parse_args()


def banner() -> None:
    print("""
  ┌──────────────────────────────────────────────────────┐
  │       Chess Position Analyzer                        │
  │       Stockfish-powered real-time evaluation         │
  └──────────────────────────────────────────────────────┘
""")


if __name__ == "__main__":
    banner()

    config = load_config()
    args = parse_args(config)

    if not args.stockfish:
        print("  Error: No Stockfish path configured.")
        print("  Set it in config/config.json or pass --stockfish PATH")
        sys.exit(1)

    log(f"Config  |  time={args.time}s  threads={args.threads}  hash={args.hash_mb}MB")
    log(f"Engine  |  {args.stockfish}")
    log(f"Chrome  |  port {args.port}")
    print()

    analyzer = ChessAnalyzer(
        stockfish_path=args.stockfish,
        port=args.port,
        threads=args.threads,
        hash_mb=args.hash_mb,
    )
    analyzer.run()

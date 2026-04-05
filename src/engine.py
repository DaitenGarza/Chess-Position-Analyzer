"""
Stockfish engine wrapper.

Provides a clean interface for position evaluation and best-move calculation
using the python-chess UCI engine protocol.
"""

import os
import random

import chess
import chess.engine

from src.logger import log


class Engine:
    """Manages a Stockfish UCI engine instance."""

    def __init__(self, path: str, threads: int = 0, hash_mb: int = 2048):
        """
        Initialize and start the Stockfish engine.

        Args:
            path:    Path to the Stockfish executable.
            threads: Number of CPU threads (0 = auto-detect all cores).
            hash_mb: Transposition table size in megabytes.
        """
        self.path = path
        self.threads = threads if threads > 0 else (os.cpu_count() or 4)
        self.hash_mb = hash_mb
        self._engine = None
        self._start()

    def _start(self) -> None:
        """Launch the engine subprocess and apply configuration."""
        self._engine = chess.engine.SimpleEngine.popen_uci(self.path)
        self._engine.configure({
            "Threads": self.threads,
            "Hash": self.hash_mb,
        })
        log(
            f"Stockfish ready  |  Threads={self.threads}  |  "
            f"Hash={self.hash_mb} MB  |  {os.path.basename(self.path)}"
        )

    def best_move(self, board: chess.Board, move_time: float = None) -> str:
        """
        Analyze the position and return the best move in UCI notation.

        Args:
            board:     Current board position.
            move_time: Seconds to spend analyzing (None = random 3-16s).

        Returns:
            UCI move string (e.g., "e2e4", "e7e8q").
        """
        think_time = move_time if move_time is not None else random.uniform(3.0, 16.0)
        limit = chess.engine.Limit(time=think_time)
        result = self._engine.play(board, limit, info=chess.engine.INFO_ALL)

        # Format evaluation info
        info = result.info
        depth_str = str(info.get("depth", "?"))

        score = info.get("score")
        if score:
            white_score = score.white()
            if white_score.is_mate():
                eval_str = f"Mate in {white_score.mate()}"
            else:
                pawns = white_score.score() / 100
                sign = "+" if pawns >= 0 else ""
                eval_str = f"{sign}{pawns:.2f}"
        else:
            eval_str = "?"

        nodes = info.get("nodes", 0)
        nps = info.get("nps", 0)
        move = result.move

        log(
            f"  -> {board.san(move):<8}  "
            f"eval={eval_str:<8}  depth={depth_str:<4}  "
            f"nodes={nodes:,}  nps={nps:,}"
        )
        return move.uci()

    def quit(self) -> None:
        """Shut down the engine process."""
        try:
            if self._engine:
                self._engine.quit()
        except Exception:
            pass

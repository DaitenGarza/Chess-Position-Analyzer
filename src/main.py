"""
Chess Position Analyzer — Main application entry point.

Connects to a live Chess.com game via Chrome remote debugging,
reads board state from the DOM, evaluates positions with Stockfish,
and optionally executes the suggested moves on the board.
"""

import time
import chess

from src.logger import log
from src.board_reader import BoardReader
from src.move_executor import MoveExecutor
from src.engine import Engine
from src.browser import connect_chrome


class ChessAnalyzer:
    """
    Core application class.

    Manages the analysis loop: reading board state, computing
    the best move with Stockfish, and executing it on the board.
    """

    def __init__(self, stockfish_path: str, port: int, threads: int, hash_mb: int):
        self.driver = connect_chrome(port)
        self.reader = BoardReader(self.driver)
        self.executor = MoveExecutor(self.driver)
        self.engine = Engine(stockfish_path, threads=threads, hash_mb=hash_mb)
        self.poll_interval = 0.05

    def _wait_for_board(self):
        """Block until a chess board element is found in the DOM."""
        log("Waiting for chess board...")
        while True:
            board = self.reader.find_board()
            if board is not None:
                return board
            time.sleep(0.5)

    def _wait_for_moves(self) -> list[str]:
        """Block until the move list is readable."""
        while True:
            moves = self.reader.get_moves()
            if moves is not None:
                return moves
            time.sleep(0.2)

    def analyze_game(self) -> None:
        """
        Run the analysis loop for a single game.

        Reads existing moves, synchronizes the internal board,
        then continuously monitors for new moves and responds
        with Stockfish's best line.
        """
        board_elem = self._wait_for_board()
        log("Board found.")

        self.reader.reset()

        # Prompt for player color
        while True:
            answer = input("\n  Are you playing as White or Black? (W/B): ").strip().upper()
            if answer in ("W", "B"):
                break
            print("  Please enter W or B.")

        is_white = answer == "W"
        log(f"Analyzing as {'White' if is_white else 'Black'}")

        # Load any existing moves (supports joining mid-game)
        move_list = self._wait_for_moves()
        board = chess.Board()
        loaded = 0
        for san in move_list:
            try:
                board.push_san(san)
                loaded += 1
            except Exception as exc:
                log(f"[warn] Skipping invalid move '{san}': {exc}")

        if loaded > 0:
            log(f"Loaded {loaded} existing moves — joining at move {board.fullmove_number}")
        else:
            log("Starting from move 1")
        log("-" * 60)

        known_count = loaded

        while True:
            board_elem = self.reader.find_board()
            if board_elem is None:
                log("Board element lost — ending analysis.")
                return

            if self.reader.is_game_over():
                log("Game over detected.")
                return

            # Sync with the live move list
            current_moves = self.reader.get_moves()
            if current_moves is None:
                time.sleep(self.poll_interval)
                continue

            # Process new opponent moves
            while len(current_moves) > known_count:
                new_san = current_moves[known_count]
                if known_count < len(list(board.move_stack)):
                    known_count += 1
                    continue
                try:
                    board.push_san(new_san)
                    log(f"Opponent: {new_san}")
                except Exception as exc:
                    log(f"[warn] Cannot parse move '{new_san}': {exc}")
                known_count += 1

            # Check if it's our turn
            our_turn = (
                (is_white and board.turn == chess.WHITE)
                or (not is_white and board.turn == chess.BLACK)
            )

            if not our_turn:
                time.sleep(self.poll_interval)
                continue

            if board.is_game_over():
                log(f"Game over: {board.result()}")
                return

            move_label = f"{board.fullmove_number}{'.' if board.turn == chess.WHITE else '...'}"
            log(f"Our turn ({move_label})")

            # Get best move from Stockfish
            uci = self.engine.best_move(board)
            move = chess.Move.from_uci(uci)

            # Execute the move on the board
            board_elem = self.reader.find_board()
            if board_elem is None:
                log("Board lost before move could be executed.")
                return

            self.executor.play(uci, is_white, board_elem)
            board.push(move)
            known_count += 1
            time.sleep(0.1)

    def run(self) -> None:
        """Main loop — continuously analyzes games until interrupted."""
        log("Ready. Waiting for a game on Chess.com...")
        log("Press Ctrl+C during a game to end it early.")
        log("Press Ctrl+C while waiting to exit.")
        log("=" * 60)

        try:
            while True:
                try:
                    self.analyze_game()
                    log("=" * 60)
                    log("Game finished. Waiting for next board...")
                except KeyboardInterrupt:
                    print()
                    log("Game ended by user.")
                    log("=" * 60)
                    log("Waiting for next board...")
                self.reader.reset()
                time.sleep(1)
        except KeyboardInterrupt:
            print()
            log("Shutting down...")
        finally:
            self.engine.quit()
            log("Engine stopped. Goodbye.")

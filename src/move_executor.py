"""
Move executor for browser-based chess boards.

Translates UCI move notation into mouse actions performed
via Selenium ActionChains on the Chess.com board element.
"""

import random

from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains

import time

COLS = "abcdefgh"


class MoveExecutor:
    """Executes chess moves on a browser-rendered board via mouse automation."""

    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver

    def _square_offset(
        self,
        square: str,
        is_white: bool,
        board_width: float,
        board_height: float,
        jitter: float = 0.0,
    ) -> tuple[int, int]:
        """
        Calculate pixel offset from the board's top-left corner for a given square.

        Args:
            square:       Algebraic square name (e.g., "e4").
            is_white:     True if viewing the board from White's perspective.
            board_width:  Board element width in pixels.
            board_height: Board element height in pixels.
            jitter:       Random offset factor for natural-looking clicks.

        Returns:
            (x, y) pixel offset from the top-left corner of the board.
        """
        col = COLS.index(square[0])
        row = int(square[1]) - 1

        square_width = board_width / 8
        square_height = board_height / 8

        offset_x = random.uniform(-jitter, jitter) * square_width
        offset_y = random.uniform(-jitter, jitter) * square_height

        if is_white:
            x = square_width * col + square_width / 2 + offset_x
            y = square_height * (7 - row) + square_height / 2 + offset_y
        else:
            x = square_width * (7 - col) + square_width / 2 + offset_x
            y = square_height * row + square_height / 2 + offset_y

        return int(x), int(y)

    def play(self, move_uci: str, is_white: bool, board_elem) -> None:
        """
        Execute a UCI move on the board via click-and-drag.

        Args:
            move_uci:   UCI move string (e.g., "e2e4", "e7e8q").
            is_white:   True if playing as White.
            board_elem: Selenium WebElement for the chess board.
        """
        source = move_uci[0:2]
        destination = move_uci[2:4]

        size = board_elem.size
        board_width = size["width"]
        board_height = size["height"]

        jitter = random.uniform(0.15, 0.30)

        src_x, src_y = self._square_offset(source, is_white, board_width, board_height, jitter)
        dst_x, dst_y = self._square_offset(destination, is_white, board_width, board_height, jitter)

        # Convert top-left offsets to center-based offsets (ActionChains requirement)
        center_x = board_width / 2
        center_y = board_height / 2

        action = ActionChains(self.driver)
        action.move_to_element_with_offset(board_elem, src_x - center_x, src_y - center_y)
        action.pause(random.uniform(0.04, 0.12))
        action.click_and_hold()
        action.pause(random.uniform(0.02, 0.06))
        action.move_to_element_with_offset(board_elem, dst_x - center_x, dst_y - center_y)
        action.release()
        action.perform()

        # Handle pawn promotion
        if len(move_uci) == 5:
            time.sleep(0.3)
            piece = move_uci[4].lower()
            square_px = board_height / 8
            promotion_order = {"q": 0, "n": 1, "r": 2, "b": 3}
            offset = promotion_order.get(piece, 0)

            if is_white:
                promo_y = dst_y - square_px * (offset + 0.5)
            else:
                promo_y = dst_y + square_px * (offset + 0.5)

            action = ActionChains(self.driver)
            action.move_to_element_with_offset(board_elem, dst_x - center_x, promo_y - center_y)
            action.click()
            action.perform()

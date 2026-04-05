"""
Board state reader for Chess.com.

Extracts game state (moves, player color, game-over status) from
the Chess.com DOM using Selenium WebDriver.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from src.logger import log

# Chess.com board element IDs (checked in priority order)
BOARD_IDS = [
    "board-play-computer",
    "board-single",
    "board-vs-computer",
    "board-layout-main",
]

# Move list container class names (checked in priority order)
MOVELIST_CLASSES = [
    "play-controller-scrollable",
    "mode-swap-move-list-wrapper-component",
    "move-list-wrapper",
    "vertical-move-list",
]


class BoardReader:
    """Reads live game state from the Chess.com DOM."""

    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver

    def find_board(self):
        """Locate and return the chess board WebElement, or None."""
        for board_id in BOARD_IDS:
            try:
                return self.driver.find_element(By.ID, board_id)
            except NoSuchElementException:
                pass

        # Fallback: generic chess-board web component
        try:
            return self.driver.find_element(By.TAG_NAME, "chess-board")
        except NoSuchElementException:
            return None

    def detect_color(self) -> bool | None:
        """
        Determine which color the local player is controlling.

        Returns True for White, False for Black, None if undetermined.
        Detection works by reading coordinate labels overlaid on the board SVG.
        """
        for board_id in BOARD_IDS:
            try:
                svg = self.driver.find_element(
                    By.CSS_SELECTOR, f"#{board_id} svg"
                )
            except NoSuchElementException:
                continue

            labels = svg.find_elements(By.XPATH, ".//*[@x and @y]")
            if not labels:
                continue

            # Find the bottom-left label (smallest x, largest y)
            bottom_left = None
            best_x, best_y = None, None
            for label in labels:
                try:
                    x = float(label.get_attribute("x") or 0)
                    y = float(label.get_attribute("y") or 0)
                    if best_x is None or (x <= best_x and y >= best_y):
                        best_x, best_y = x, y
                        bottom_left = label
                except (ValueError, TypeError):
                    pass

            if bottom_left and bottom_left.text.strip():
                return bottom_left.text.strip() == "1"

        return None

    def is_game_over(self) -> bool:
        """Check if Chess.com is displaying a game-over modal."""
        selectors = [
            (By.CLASS_NAME, "board-modal-container"),
            (By.CLASS_NAME, "game-over-modal-content"),
            (By.CLASS_NAME, "modal-game-over"),
            (By.CSS_SELECTOR, "[class*='game-over']"),
            (By.CSS_SELECTOR, "[class*='GameOver']"),
            (By.CSS_SELECTOR, "[class*='gameOver']"),
        ]
        for by_method, value in selectors:
            try:
                self.driver.find_element(by_method, value)
                return True
            except NoSuchElementException:
                continue
        return False

    def reset(self) -> None:
        """Reset internal state between games."""
        pass

    def get_moves(self) -> list[str] | None:
        """
        Extract the ordered list of SAN moves from the Chess.com move list.

        Returns a list like ["e4", "c5", "Nf3"], an empty list if no moves
        have been played, or None if the move list element cannot be found.
        """
        try:
            result = self.driver.execute_script("""
                var selectors = [
                    '.play-controller-scrollable',
                    '.mode-swap-move-list-wrapper-component',
                    '.move-list-wrapper',
                    '.vertical-move-list'
                ];
                var container = null;
                for (var i = 0; i < selectors.length; i++) {
                    container = document.querySelector(selectors[i]);
                    if (container) break;
                }
                if (!container) return null;

                var nodes = container.querySelectorAll('div.node[data-node]');
                var moves = [];

                for (var i = 0; i < nodes.length; i++) {
                    var node = nodes[i];
                    var cls = node.className || '';
                    if (cls.indexOf('white-move') === -1 && cls.indexOf('black-move') === -1)
                        continue;

                    var figElem = node.querySelector('[data-figurine]');
                    var fig = figElem ? figElem.getAttribute('data-figurine') : '';

                    var clone = node.cloneNode(true);
                    var figClone = clone.querySelector('[data-figurine]');
                    if (figClone) figClone.remove();
                    var text = clone.textContent.trim();

                    var san = '';
                    if (!text) continue;

                    if (fig && text.indexOf('=') >= 0) {
                        san = text + fig;
                        if (san.indexOf('+') >= 0 && !san.endsWith('+')) {
                            san = san.replace(/\\+/g, '') + '+';
                        }
                        if (san.indexOf('#') >= 0 && !san.endsWith('#')) {
                            san = san.replace(/#/g, '') + '#';
                        }
                    } else if (fig) {
                        san = fig + text;
                    } else {
                        san = text;
                    }

                    san = san.replace(/[^a-hxOKQRBN0-8+#=\\-]/g, '');
                    if (san) moves.push(san);
                }

                return moves.length > 0 ? moves : [];
            """)
            return result
        except Exception as exc:
            log(f"[BoardReader] {exc}")
            return None

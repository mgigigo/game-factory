"""
棋盤核心邏輯 — 純邏輯層，不含 GUI 或 AI 程式碼。
"""
from __future__ import annotations
import copy
from collections import deque
from typing import List, Optional, Set, Tuple

from constants import EMPTY, BLACK, WHITE


class Board:
    def __init__(self, size: int):
        self.size = size
        self.grid: List[List[int]] = [[EMPTY] * size for _ in range(size)]
        self.ko_point: Optional[Tuple[int, int]] = None  # 劫點座標

    # ------------------------------------------------------------------
    # 複製
    # ------------------------------------------------------------------
    def copy(self) -> "Board":
        b = Board(self.size)
        b.grid = [row[:] for row in self.grid]
        b.ko_point = self.ko_point
        return b

    # ------------------------------------------------------------------
    # 連通塊 & 氣
    # ------------------------------------------------------------------
    def get_group(self, row: int, col: int) -> Set[Tuple[int, int]]:
        """BFS 找出 (row, col) 所屬的同色連通塊。"""
        color = self.grid[row][col]
        if color == EMPTY:
            return set()
        visited: Set[Tuple[int, int]] = set()
        queue = deque([(row, col)])
        visited.add((row, col))
        while queue:
            r, c = queue.popleft()
            for nr, nc in self._neighbors(r, c):
                if (nr, nc) not in visited and self.grid[nr][nc] == color:
                    visited.add((nr, nc))
                    queue.append((nr, nc))
        return visited

    def get_liberties(self, group: Set[Tuple[int, int]]) -> Set[Tuple[int, int]]:
        """計算連通塊的所有氣（空點鄰居集合）。"""
        liberties: Set[Tuple[int, int]] = set()
        for r, c in group:
            for nr, nc in self._neighbors(r, c):
                if self.grid[nr][nc] == EMPTY:
                    liberties.add((nr, nc))
        return liberties

    # ------------------------------------------------------------------
    # 合法性檢查
    # ------------------------------------------------------------------
    def is_legal(self, row: int, col: int, color: int) -> bool:
        """
        判斷在 (row, col) 落子是否合法：
        1. 座標在棋盤內且為空點
        2. 非劫點
        3. 落子後己方連通塊有氣，或能提掉對方無氣棋子（非自殺）
        """
        if not self._in_bounds(row, col):
            return False
        if self.grid[row][col] != EMPTY:
            return False
        # 劫規則：禁止落在劫點
        if self.ko_point == (row, col):
            return False

        # 模擬落子，判斷是否自殺
        opponent = WHITE if color == BLACK else BLACK
        # 先假裝落子
        self.grid[row][col] = color
        legal = False

        # 自身連通塊有氣 → 合法
        group = self.get_group(row, col)
        if self.get_liberties(group):
            legal = True

        # 雖然自身無氣，但能提掉對方棋子 → 合法
        if not legal:
            for nr, nc in self._neighbors(row, col):
                if self.grid[nr][nc] == opponent:
                    opp_group = self.get_group(nr, nc)
                    if not self.get_liberties(opp_group):
                        legal = True
                        break

        # 復原
        self.grid[row][col] = EMPTY
        return legal

    # ------------------------------------------------------------------
    # 落子
    # ------------------------------------------------------------------
    def place_stone(self, row: int, col: int, color: int) -> int:
        """
        在 (row, col) 落子，自動提掉無氣的對方棋子。
        回傳本手提子數。
        更新 ko_point（劫規則）。
        假設已通過 is_legal 檢查。
        """
        opponent = WHITE if color == BLACK else BLACK
        self.grid[row][col] = color
        self.ko_point = None

        captured_stones: List[Tuple[int, int]] = []
        for nr, nc in self._neighbors(row, col):
            if self.grid[nr][nc] == opponent:
                opp_group = self.get_group(nr, nc)
                if not self.get_liberties(opp_group):
                    captured_stones.extend(opp_group)
                    self._remove_group(opp_group)

        # 劫判定：提掉剛好一顆子，且自身連通塊也剛好一顆且剛好一口氣
        if len(captured_stones) == 1:
            self_group = self.get_group(row, col)
            if len(self_group) == 1 and len(self.get_liberties(self_group)) == 1:
                self.ko_point = captured_stones[0]

        return len(captured_stones)

    def _remove_group(self, group: Set[Tuple[int, int]]):
        for r, c in group:
            self.grid[r][c] = EMPTY

    # ------------------------------------------------------------------
    # 合法落子清單
    # ------------------------------------------------------------------
    def get_legal_moves(self, color: int) -> List[Tuple[int, int]]:
        moves = []
        for r in range(self.size):
            for c in range(self.size):
                if self.is_legal(r, c, color):
                    moves.append((r, c))
        return moves

    # ------------------------------------------------------------------
    # 真眼判斷（供 AI 避免填眼）
    # ------------------------------------------------------------------
    def is_eye(self, row: int, col: int, color: int) -> bool:
        """
        簡化版真眼判斷：
        - 該點為空
        - 所有鄰居皆為同色棋子
        - 對角線中，角上至少有 (n-1) 個同色（n = 角落數）
        """
        if self.grid[row][col] != EMPTY:
            return False
        neighbors = self._neighbors(row, col)
        for nr, nc in neighbors:
            if self.grid[nr][nc] != color:
                return False
        # 對角線檢查（降低誤判）
        diagonals = [
            (row + dr, col + dc)
            for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]
            if self._in_bounds(row + dr, col + dc)
        ]
        bad_diag = sum(1 for r, c in diagonals if self.grid[r][c] not in (color, EMPTY))
        # 邊角：只需 0 個壞對角；邊：最多 1 個；中間：最多 1 個
        corner_count = len(diagonals)
        if corner_count <= 2:
            return bad_diag == 0
        return bad_diag <= 1

    # ------------------------------------------------------------------
    # 輔助方法
    # ------------------------------------------------------------------
    def _in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.size and 0 <= col < self.size

    def _neighbors(self, row: int, col: int) -> List[Tuple[int, int]]:
        result = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if self._in_bounds(nr, nc):
                result.append((nr, nc))
        return result

    def __repr__(self) -> str:
        symbols = {EMPTY: ".", BLACK: "●", WHITE: "○"}
        rows = []
        for r in range(self.size):
            rows.append(" ".join(symbols[self.grid[r][c]] for c in range(self.size)))
        return "\n".join(rows)

"""
終局計分 — 中國規則（子 + 地 + 貼目）。
第一版採玩家手動標記死子，不做自動死子判定。
"""
from __future__ import annotations
from collections import deque
from typing import Dict, Set, Tuple

from board import Board
from constants import BLACK, WHITE, EMPTY, KOMI


class Scorer:
    @staticmethod
    def score_chinese(
        board: Board,
        prisoners: Dict[int, int],
        dead_stones: Set[Tuple[int, int]] = None,
        komi: float = KOMI,
    ) -> Dict:
        """
        中國規則計分。
        dead_stones: 玩家標記的死子座標集合（這些子視為已提走）。
        回傳 {BLACK: float, WHITE: float, winner: str, margin: float}
        """
        if dead_stones is None:
            dead_stones = set()

        # 建立臨時棋盤（移除死子）
        temp = board.copy()
        for r, c in dead_stones:
            color = temp.grid[r][c]
            if color != EMPTY:
                prisoners[color] += 1
                temp.grid[r][c] = EMPTY

        # 計算棋盤上存活子數
        black_stones = sum(
            temp.grid[r][c] == BLACK
            for r in range(temp.size) for c in range(temp.size)
        )
        white_stones = sum(
            temp.grid[r][c] == WHITE
            for r in range(temp.size) for c in range(temp.size)
        )

        # BFS 填充地
        territory = Scorer._flood_fill_territory(temp)
        black_territory = sum(1 for v in territory.values() if v == BLACK)
        white_territory = sum(1 for v in territory.values() if v == WHITE)

        black_score = float(black_stones + black_territory)
        white_score = float(white_stones + white_territory + komi)

        if black_score > white_score:
            winner = "黑棋"
            margin = black_score - white_score
        else:
            winner = "白棋"
            margin = white_score - black_score

        return {
            BLACK: black_score,
            WHITE: white_score,
            "black_stones": black_stones,
            "white_stones": white_stones,
            "black_territory": black_territory,
            "white_territory": white_territory,
            "winner": winner,
            "margin": margin,
        }

    @staticmethod
    def _flood_fill_territory(board: Board) -> Dict[Tuple[int, int], int]:
        """
        BFS 填充空點群，判斷地的歸屬：
        - 空點群僅被黑棋圍住 → 黑地
        - 空點群僅被白棋圍住 → 白地
        - 兩色均有接觸 → 中立（不計分）
        """
        visited: Set[Tuple[int, int]] = set()
        territory: Dict[Tuple[int, int], int] = {}

        for start_r in range(board.size):
            for start_c in range(board.size):
                if board.grid[start_r][start_c] != EMPTY:
                    continue
                if (start_r, start_c) in visited:
                    continue

                # BFS 找出連通空點群
                group: Set[Tuple[int, int]] = set()
                border_colors: Set[int] = set()
                queue = deque([(start_r, start_c)])
                group.add((start_r, start_c))

                while queue:
                    r, c = queue.popleft()
                    for nr, nc in Scorer._neighbors(board.size, r, c):
                        cell = board.grid[nr][nc]
                        if cell == EMPTY and (nr, nc) not in group:
                            group.add((nr, nc))
                            queue.append((nr, nc))
                        elif cell != EMPTY:
                            border_colors.add(cell)

                visited.update(group)

                # 判斷歸屬
                if border_colors == {BLACK}:
                    owner = BLACK
                elif border_colors == {WHITE}:
                    owner = WHITE
                else:
                    owner = EMPTY  # 中立

                if owner != EMPTY:
                    for pos in group:
                        territory[pos] = owner

        return territory

    @staticmethod
    def _neighbors(size: int, row: int, col: int):
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < size and 0 <= nc < size:
                yield nr, nc

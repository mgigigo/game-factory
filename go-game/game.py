"""
遊戲狀態管理 — 協調 Board、回合流程與歷史記錄。
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional

from board import Board
from constants import BLACK, WHITE, EMPTY


@dataclass
class MoveResult:
    success: bool
    captured: int = 0
    game_over: bool = False
    message: str = ""


class GameState:
    def __init__(self, size: int):
        self.size = size
        self.board = Board(size)
        self.current_player: int = BLACK
        # history 保存每步前的完整 Board（含 ko_point），供悔棋使用
        self.history: List[Board] = []
        self.prisoners: Dict[int, int] = {BLACK: 0, WHITE: 0}
        self.consecutive_passes: int = 0
        self.game_over: bool = False
        self.winner: Optional[str] = None
        self.last_move: Optional[tuple] = None  # 最後落子座標，供 GUI 標記

    # ------------------------------------------------------------------
    # 落子
    # ------------------------------------------------------------------
    def play(self, row: int, col: int) -> MoveResult:
        if self.game_over:
            return MoveResult(False, message="遊戲已結束")

        if not self.board.is_legal(row, col, self.current_player):
            return MoveResult(False, message="非法落子")

        # 儲存快照
        self.history.append(self.board.copy())

        captured = self.board.place_stone(row, col, self.current_player)
        opponent = WHITE if self.current_player == BLACK else BLACK
        self.prisoners[opponent] += captured
        self.consecutive_passes = 0
        self.last_move = (row, col)

        color_name = "黑棋" if self.current_player == BLACK else "白棋"
        msg = f"{color_name} 落子於 ({row},{col})"
        if captured:
            msg += f"，提子 {captured} 顆"

        self._switch_player()
        return MoveResult(True, captured=captured, message=msg)

    # ------------------------------------------------------------------
    # 傳遞（Pass）
    # ------------------------------------------------------------------
    def pass_turn(self) -> MoveResult:
        if self.game_over:
            return MoveResult(False, message="遊戲已結束")

        self.history.append(self.board.copy())
        self.consecutive_passes += 1
        self.last_move = None
        color_name = "黑棋" if self.current_player == BLACK else "白棋"

        if self.consecutive_passes >= 2:
            self.game_over = True
            return MoveResult(True, game_over=True, message=f"{color_name} 傳遞，雙方連續傳遞，遊戲結束")

        self._switch_player()
        return MoveResult(True, message=f"{color_name} 傳遞")

    # ------------------------------------------------------------------
    # 悔棋
    # ------------------------------------------------------------------
    def undo(self) -> MoveResult:
        if not self.history:
            return MoveResult(False, message="無法悔棋")
        if self.game_over:
            self.game_over = False
            self.winner = None

        prev_board = self.history.pop()
        # 還原被提子數（從前後 board 差異計算）
        # 重新計算 prisoners：比對前後棋盤棋子數
        prev_black = sum(
            prev_board.grid[r][c] == BLACK
            for r in range(self.size) for c in range(self.size)
        )
        prev_white = sum(
            prev_board.grid[r][c] == WHITE
            for r in range(self.size) for c in range(self.size)
        )
        cur_black = sum(
            self.board.grid[r][c] == BLACK
            for r in range(self.size) for c in range(self.size)
        )
        cur_white = sum(
            self.board.grid[r][c] == WHITE
            for r in range(self.size) for c in range(self.size)
        )
        # 還原被提子數
        black_diff = prev_black - cur_black  # 正值 = 悔棋後黑子增加（代表白被提的減少）
        white_diff = prev_white - cur_white
        self.prisoners[WHITE] = max(0, self.prisoners[WHITE] - max(0, -black_diff))
        self.prisoners[BLACK] = max(0, self.prisoners[BLACK] - max(0, -white_diff))

        self.board = prev_board
        # 切回上一手的玩家
        self.current_player = WHITE if self.current_player == BLACK else BLACK
        self.consecutive_passes = max(0, self.consecutive_passes - 1)
        self.last_move = None
        return MoveResult(True, message="悔棋成功")

    # ------------------------------------------------------------------
    # 認輸
    # ------------------------------------------------------------------
    def resign(self, color: int) -> MoveResult:
        if self.game_over:
            return MoveResult(False, message="遊戲已結束")
        self.game_over = True
        winner_color = WHITE if color == BLACK else BLACK
        self.winner = "黑棋" if winner_color == BLACK else "白棋"
        loser = "黑棋" if color == BLACK else "白棋"
        return MoveResult(True, game_over=True, message=f"{loser} 認輸，{self.winner} 勝！")

    # ------------------------------------------------------------------
    # 輔助
    # ------------------------------------------------------------------
    def _switch_player(self):
        self.current_player = WHITE if self.current_player == BLACK else BLACK

    def get_current_player_name(self) -> str:
        return "黑棋" if self.current_player == BLACK else "白棋"

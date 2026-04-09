"""
AI 對手：
- 簡單難度：Greedy Heuristic（評分函式）
- 中等難度：MCTS 簡化版（UCB1 + 隨機模擬）
"""
from __future__ import annotations
import math
import random
import time
from typing import List, Optional, Tuple

from board import Board
from constants import BLACK, WHITE, EMPTY, DIFFICULTY_EASY, DIFFICULTY_MEDIUM, MCTS_TIME_LIMIT, MCTS_C


class AIPlayer:
    def __init__(self, color: int, difficulty: str):
        self.color = color
        self.difficulty = difficulty

    def get_move(self, board: Board) -> Optional[Tuple[int, int]]:
        """回傳落子座標，None 表示 Pass。"""
        legal_moves = board.get_legal_moves(self.color)
        if not legal_moves:
            return None

        if self.difficulty == DIFFICULTY_EASY:
            return self._greedy_move(board, legal_moves)
        else:
            return self._mcts_move(board, legal_moves)

    # ------------------------------------------------------------------
    # 簡單難度：Greedy
    # ------------------------------------------------------------------
    def _greedy_move(self, board: Board, legal_moves: List[Tuple[int, int]]) -> Tuple[int, int]:
        best_score = float("-inf")
        best_move = legal_moves[0]

        for r, c in legal_moves:
            score = self._evaluate_move(board, r, c)
            if score > best_score:
                best_score = score
                best_move = (r, c)

        return best_move

    def _evaluate_move(self, board: Board, row: int, col: int) -> float:
        opponent = WHITE if self.color == BLACK else BLACK
        score = 0.0

        # 避免填自己的真眼
        if board.is_eye(row, col, self.color):
            return -100.0

        # 模擬落子
        sim = board.copy()
        captured = sim.place_stone(row, col, self.color)

        # 提子獎勵
        score += captured * 10

        # 落子後己方氣數
        self_group = sim.get_group(row, col)
        self_liberties = len(sim.get_liberties(self_group))
        score += self_liberties

        # 威脅對方（減少對方氣數）
        for nr, nc in sim._neighbors(row, col):
            if sim.grid[nr][nc] == opponent:
                opp_group = sim.get_group(nr, nc)
                opp_libs = len(sim.get_liberties(opp_group))
                if opp_libs <= 1:
                    score += 8
                elif opp_libs <= 2:
                    score += 3

        # 隨機擾動避免平局
        score += random.random()

        return score

    # ------------------------------------------------------------------
    # 中等難度：MCTS
    # ------------------------------------------------------------------
    def _mcts_move(self, board: Board, legal_moves: List[Tuple[int, int]]) -> Tuple[int, int]:
        mcts = MCTS(self.color, time_limit=MCTS_TIME_LIMIT, c=MCTS_C)
        return mcts.search(board, legal_moves)


# ------------------------------------------------------------------
# MCTS 實作
# ------------------------------------------------------------------
class MCTSNode:
    __slots__ = ("move", "parent", "children", "visits", "wins", "untried_moves", "color")

    def __init__(self, move: Optional[Tuple[int, int]], parent: Optional["MCTSNode"], color: int, untried_moves: List):
        self.move = move                  # 到達此節點的落子
        self.parent = parent
        self.children: List["MCTSNode"] = []
        self.visits: int = 0
        self.wins: float = 0.0
        self.untried_moves: List[Tuple[int, int]] = untried_moves[:]
        self.color = color                # 此節點輪到哪方落子


class MCTS:
    def __init__(self, ai_color: int, time_limit: float = 2.0, c: float = 1.414):
        self.ai_color = ai_color
        self.time_limit = time_limit
        self.c = c

    def search(self, board: Board, legal_moves: List[Tuple[int, int]]) -> Tuple[int, int]:
        root_color = self.ai_color
        root = MCTSNode(None, None, root_color, legal_moves)
        deadline = time.time() + self.time_limit

        while time.time() < deadline:
            node, sim_board = self._select(root, board.copy())
            node, sim_board = self._expand(node, sim_board)
            result = self._simulate(sim_board, node.color)
            self._backpropagate(node, result)

        if not root.children:
            return legal_moves[0]

        best = max(root.children, key=lambda n: n.visits)
        return best.move

    def _select(self, node: MCTSNode, board: Board) -> Tuple[MCTSNode, Board]:
        """UCB1 選擇，直到找到有未嘗試走法的節點。"""
        while not node.untried_moves and node.children:
            node = self._ucb1_select(node)
            board.place_stone(node.move[0], node.move[1], self._prev_color(node))
        return node, board

    def _expand(self, node: MCTSNode, board: Board) -> Tuple[MCTSNode, Board]:
        """展開一個未嘗試的走法。"""
        if node.untried_moves:
            move = random.choice(node.untried_moves)
            node.untried_moves.remove(move)
            next_color = self._opposite(node.color)
            board.place_stone(move[0], move[1], node.color)
            child_moves = board.get_legal_moves(next_color)
            child = MCTSNode(move, node, next_color, child_moves)
            node.children.append(child)
            return child, board
        return node, board

    def _simulate(self, board: Board, start_color: int) -> float:
        """快速隨機模擬到終局，回傳 AI 的勝率（1.0/0.0/0.5）。"""
        current = start_color
        passes = 0
        max_moves = board.size * board.size * 2

        for _ in range(max_moves):
            moves = board.get_legal_moves(current)
            # 過濾掉填真眼的走法（加速模擬品質）
            non_eye = [(r, c) for r, c in moves if not board.is_eye(r, c, current)]
            if non_eye:
                move = random.choice(non_eye)
                board.place_stone(move[0], move[1], current)
                passes = 0
            else:
                passes += 1
                if passes >= 2:
                    break
            current = self._opposite(current)

        # 簡單計分：比較棋盤上子數
        black_count = sum(board.grid[r][c] == BLACK for r in range(board.size) for c in range(board.size))
        white_count = sum(board.grid[r][c] == WHITE for r in range(board.size) for c in range(board.size))
        white_count += 6.5  # 貼目

        if self.ai_color == BLACK:
            return 1.0 if black_count > white_count else 0.0
        else:
            return 1.0 if white_count > black_count else 0.0

    def _backpropagate(self, node: MCTSNode, result: float):
        while node is not None:
            node.visits += 1
            node.wins += result
            node = node.parent

    def _ucb1_select(self, node: MCTSNode) -> MCTSNode:
        log_parent = math.log(node.visits)
        return max(
            node.children,
            key=lambda n: n.wins / n.visits + self.c * math.sqrt(log_parent / n.visits),
        )

    def _opposite(self, color: int) -> int:
        return WHITE if color == BLACK else BLACK

    def _prev_color(self, node: MCTSNode) -> int:
        """node.color 是即將落子的顏色，上一手是 opposite。"""
        return self._opposite(node.color)

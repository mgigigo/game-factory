"""
Tkinter GUI — 圍棋遊戲視覺介面。
"""
from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, simpledialog
from typing import Optional, Set, Tuple

from constants import (
    BLACK, WHITE, EMPTY,
    BOARD_SIZES, KOMI,
    DIFFICULTY_EASY, DIFFICULTY_MEDIUM,
    COLOR_BOARD, COLOR_GRID, COLOR_BLACK_STONE, COLOR_WHITE_STONE,
    COLOR_BLACK_OUTLINE, COLOR_WHITE_OUTLINE, COLOR_LAST_MOVE,
    COLOR_BG, COLOR_TERRITORY_BLACK, COLOR_TERRITORY_WHITE,
    CELL_SIZE, MARGIN, INFO_PANEL_WIDTH,
)
from game import GameState
from ai import AIPlayer
from scoring import Scorer


class GoGameGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.board_size: int = 9
        self.difficulty: str = DIFFICULTY_EASY
        self.ai_color: int = WHITE

        self.game: Optional[GameState] = None
        self.ai: Optional[AIPlayer] = None
        self.ai_thinking: bool = False

        # 終局死子標記模式
        self.dead_stone_mode: bool = False
        self.dead_stones: Set[Tuple[int, int]] = set()

        self._setup_menu()
        self._start_new_game(self.board_size)

    # ------------------------------------------------------------------
    # 選單
    # ------------------------------------------------------------------
    def _setup_menu(self):
        menubar = tk.Menu(self.root)

        game_menu = tk.Menu(menubar, tearoff=0)
        new_menu = tk.Menu(game_menu, tearoff=0)
        for size in BOARD_SIZES:
            new_menu.add_command(
                label=f"{size}×{size} 棋盤",
                command=lambda s=size: self._start_new_game(s),
            )
        game_menu.add_cascade(label="新遊戲", menu=new_menu)

        diff_menu = tk.Menu(game_menu, tearoff=0)
        diff_menu.add_command(label=DIFFICULTY_EASY, command=lambda: self._set_difficulty(DIFFICULTY_EASY))
        diff_menu.add_command(label=DIFFICULTY_MEDIUM, command=lambda: self._set_difficulty(DIFFICULTY_MEDIUM))
        game_menu.add_cascade(label="AI 難度", menu=diff_menu)

        game_menu.add_separator()
        game_menu.add_command(label="離開", command=self.root.quit)
        menubar.add_cascade(label="遊戲", menu=game_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="規則說明", command=self._show_rules)
        menubar.add_cascade(label="說明", menu=help_menu)

        self.root.config(menu=menubar)

    # ------------------------------------------------------------------
    # 開始新遊戲
    # ------------------------------------------------------------------
    def _start_new_game(self, size: int):
        self.board_size = size
        self.game = GameState(size)
        self.ai = AIPlayer(self.ai_color, self.difficulty)
        self.ai_thinking = False
        self.dead_stone_mode = False
        self.dead_stones = set()

        self._build_ui()
        self._redraw()
        self._update_info()

        # 若 AI 先手（黑棋）
        if self.ai_color == BLACK:
            self._schedule_ai_move()

    def _set_difficulty(self, diff: str):
        self.difficulty = diff
        if self.ai:
            self.ai.difficulty = diff
        self._update_info()

    # ------------------------------------------------------------------
    # 建立 UI 元件
    # ------------------------------------------------------------------
    def _build_ui(self):
        # 清除舊元件
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Menu):
                widget.destroy()

        board_px = CELL_SIZE * (self.board_size - 1) + MARGIN * 2
        canvas_width = board_px
        canvas_height = board_px

        main_frame = tk.Frame(self.root, bg=COLOR_BG)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 棋盤 Canvas
        self.canvas = tk.Canvas(
            main_frame,
            width=canvas_width,
            height=canvas_height,
            bg=COLOR_BOARD,
            highlightthickness=0,
        )
        self.canvas.pack(side=tk.LEFT, padx=10, pady=10)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # 右側資訊面板
        info_frame = tk.Frame(main_frame, bg=COLOR_BG, width=INFO_PANEL_WIDTH)
        info_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=10)
        info_frame.pack_propagate(False)

        # 標題
        tk.Label(info_frame, text="圍棋", font=("微軟正黑體", 20, "bold"),
                 bg=COLOR_BG).pack(pady=(10, 5))

        # 當前輪次
        self.turn_label = tk.Label(info_frame, text="", font=("微軟正黑體", 13),
                                   bg=COLOR_BG)
        self.turn_label.pack(pady=5)

        # 難度
        self.diff_label = tk.Label(info_frame, text="", font=("微軟正黑體", 11),
                                   bg=COLOR_BG, fg="#555555")
        self.diff_label.pack()

        # 被提子數
        prisoner_frame = tk.LabelFrame(info_frame, text="被提子數",
                                        font=("微軟正黑體", 11), bg=COLOR_BG)
        prisoner_frame.pack(fill=tk.X, padx=8, pady=8)
        self.prisoner_black_label = tk.Label(prisoner_frame, text="黑棋：0 子",
                                              font=("微軟正黑體", 11), bg=COLOR_BG)
        self.prisoner_black_label.pack(anchor="w", padx=5)
        self.prisoner_white_label = tk.Label(prisoner_frame, text="白棋：0 子",
                                              font=("微軟正黑體", 11), bg=COLOR_BG)
        self.prisoner_white_label.pack(anchor="w", padx=5)

        # AI 狀態
        self.ai_label = tk.Label(info_frame, text="", font=("微軟正黑體", 11),
                                  bg=COLOR_BG, fg="#CC6600")
        self.ai_label.pack(pady=5)

        # 按鈕
        btn_cfg = {"font": ("微軟正黑體", 12), "width": 10, "pady": 4}
        tk.Button(info_frame, text="傳遞", command=self._on_pass, **btn_cfg).pack(pady=3)
        tk.Button(info_frame, text="悔棋", command=self._on_undo, **btn_cfg).pack(pady=3)
        tk.Button(info_frame, text="認輸", command=self._on_resign, **btn_cfg).pack(pady=3)
        tk.Button(info_frame, text="重新開始", command=lambda: self._start_new_game(self.board_size), **btn_cfg).pack(pady=3)

        # 結果標籤
        self.result_label = tk.Label(info_frame, text="", font=("微軟正黑體", 12, "bold"),
                                      bg=COLOR_BG, fg="#990000", wraplength=180, justify="center")
        self.result_label.pack(pady=8)

    # ------------------------------------------------------------------
    # 繪製棋盤
    # ------------------------------------------------------------------
    def _redraw(self):
        self.canvas.delete("all")
        self._draw_board()
        self._draw_stones()

    def _draw_board(self):
        n = self.board_size
        # 格線
        for i in range(n):
            x = MARGIN + i * CELL_SIZE
            y = MARGIN + i * CELL_SIZE
            self.canvas.create_line(MARGIN, y, MARGIN + (n - 1) * CELL_SIZE, y, fill=COLOR_GRID, width=1)
            self.canvas.create_line(x, MARGIN, x, MARGIN + (n - 1) * CELL_SIZE, fill=COLOR_GRID, width=1)

        # 星位
        star_points = self._get_star_points(n)
        for sr, sc in star_points:
            x = MARGIN + sc * CELL_SIZE
            y = MARGIN + sr * CELL_SIZE
            r = 4
            self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=COLOR_GRID, outline=COLOR_GRID)

        # 座標標示
        letters = "ABCDEFGHJKLMNOPQRST"  # 跳過 I
        for i in range(n):
            # 橫（A-T）
            x = MARGIN + i * CELL_SIZE
            self.canvas.create_text(x, MARGIN // 2, text=letters[i],
                                     font=("Courier", 9), fill=COLOR_GRID)
            self.canvas.create_text(x, MARGIN + (n - 1) * CELL_SIZE + MARGIN // 2,
                                     text=letters[i], font=("Courier", 9), fill=COLOR_GRID)
            # 縱（1-19，由下往上）
            y = MARGIN + (n - 1 - i) * CELL_SIZE
            self.canvas.create_text(MARGIN // 2, y, text=str(i + 1),
                                     font=("Courier", 9), fill=COLOR_GRID)
            self.canvas.create_text(MARGIN + (n - 1) * CELL_SIZE + MARGIN // 2, y,
                                     text=str(i + 1), font=("Courier", 9), fill=COLOR_GRID)

    def _draw_stones(self):
        n = self.board_size
        r_stone = CELL_SIZE // 2 - 2

        for row in range(n):
            for col in range(n):
                color = self.game.board.grid[row][col]
                if color == EMPTY:
                    continue
                x = MARGIN + col * CELL_SIZE
                y = MARGIN + row * CELL_SIZE

                # 死子半透明標記
                if (row, col) in self.dead_stones:
                    fill = "#888888"
                    outline = "#555555"
                else:
                    fill = COLOR_BLACK_STONE if color == BLACK else COLOR_WHITE_STONE
                    outline = COLOR_BLACK_OUTLINE if color == BLACK else COLOR_WHITE_OUTLINE

                self.canvas.create_oval(
                    x - r_stone, y - r_stone, x + r_stone, y + r_stone,
                    fill=fill, outline=outline, width=1,
                )

                # 最後落子紅點
                if self.game.last_move == (row, col):
                    rr = 4
                    self.canvas.create_oval(x - rr, y - rr, x + rr, y + rr,
                                             fill=COLOR_LAST_MOVE, outline="")

    # ------------------------------------------------------------------
    # 事件處理
    # ------------------------------------------------------------------
    def _on_canvas_click(self, event):
        if self.game.game_over or self.ai_thinking:
            return

        # 轉換座標
        col = round((event.x - MARGIN) / CELL_SIZE)
        row = round((event.y - MARGIN) / CELL_SIZE)
        n = self.board_size
        if not (0 <= row < n and 0 <= col < n):
            return

        # 死子標記模式
        if self.dead_stone_mode:
            if self.game.board.grid[row][col] != EMPTY:
                pos = (row, col)
                if pos in self.dead_stones:
                    self.dead_stones.remove(pos)
                else:
                    self.dead_stones.add(pos)
                self._redraw()
            return

        # 玩家只能在自己的回合落子
        if self.game.current_player == self.ai_color:
            return

        result = self.game.play(row, col)
        if not result.success:
            self.result_label.config(text=result.message)
            return

        self.result_label.config(text="")
        self._redraw()
        self._update_info()

        if result.game_over:
            self._handle_game_over()
            return

        # 排程 AI 落子
        self._schedule_ai_move()

    def _on_pass(self):
        if self.game.game_over or self.ai_thinking:
            return
        if self.game.current_player == self.ai_color:
            return
        result = self.game.pass_turn()
        self.result_label.config(text=result.message)
        self._update_info()
        if result.game_over:
            self._handle_game_over()
            return
        self._schedule_ai_move()

    def _on_undo(self):
        if self.ai_thinking:
            return
        # 若 AI 剛落子，需要悔棋兩步（AI + 玩家）
        result = self.game.undo()
        if result.success and self.game.current_player == self.ai_color:
            self.game.undo()
        self.result_label.config(text="悔棋" if result.success else result.message)
        self._redraw()
        self._update_info()

    def _on_resign(self):
        if self.game.game_over:
            return
        player_color = WHITE if self.ai_color == WHITE else BLACK
        # 玩家顏色是 AI 的對立色
        player_color = WHITE if self.ai_color == BLACK else BLACK
        result = self.game.resign(player_color)
        self.result_label.config(text=result.message)
        self._update_info()

    # ------------------------------------------------------------------
    # AI 落子
    # ------------------------------------------------------------------
    def _schedule_ai_move(self):
        if self.game.game_over:
            return
        if self.game.current_player != self.ai_color:
            return
        self.ai_thinking = True
        self.ai_label.config(text="AI 思考中...")
        self.root.after(100, self._do_ai_move)

    def _do_ai_move(self):
        if self.game.game_over:
            self.ai_thinking = False
            self.ai_label.config(text="")
            return

        move = self.ai.get_move(self.game.board)
        self.ai_thinking = False
        self.ai_label.config(text="")

        if move is None:
            result = self.game.pass_turn()
        else:
            result = self.game.play(move[0], move[1])

        self._redraw()
        self._update_info()
        self.result_label.config(text=result.message)

        if result.game_over:
            self._handle_game_over()

    # ------------------------------------------------------------------
    # 終局處理
    # ------------------------------------------------------------------
    def _handle_game_over(self):
        if self.game.winner:
            # 認輸結束
            messagebox.showinfo("遊戲結束", f"{self.game.winner} 勝！（對方認輸）")
            return

        # 雙方 Pass 結束 → 死子標記模式
        self.dead_stone_mode = True
        self.result_label.config(text="請點擊標記死子，完成後按「計算結果」")
        # 加入計算結果按鈕
        self._add_score_button()

    def _add_score_button(self):
        btn_cfg = {"font": ("微軟正黑體", 12), "width": 10, "pady": 4}
        self.score_btn = tk.Button(
            self.result_label.master,
            text="計算結果",
            command=self._calculate_score,
            bg="#4CAF50", fg="white",
            **btn_cfg,
        )
        self.score_btn.pack(pady=5)

    def _calculate_score(self):
        result = Scorer.score_chinese(
            self.game.board,
            dict(self.game.prisoners),
            self.dead_stones,
            KOMI,
        )
        msg = (
            f"計分結果（中國規則，貼目 {KOMI}）\n\n"
            f"黑棋：{result['black_stones']} 子 + {result['black_territory']} 地 = {result[BLACK]:.1f}\n"
            f"白棋：{result['white_stones']} 子 + {result['white_territory']} 地 + {KOMI} 貼目 = {result[WHITE]:.1f}\n\n"
            f"勝者：{result['winner']}，勝差 {result['margin']:.1f} 目"
        )
        messagebox.showinfo("計分結果", msg)
        if hasattr(self, "score_btn"):
            self.score_btn.destroy()
        self.dead_stone_mode = False
        self.game.winner = result["winner"]

    # ------------------------------------------------------------------
    # 更新資訊面板
    # ------------------------------------------------------------------
    def _update_info(self):
        if not self.game:
            return
        player_name = self.game.get_current_player_name()
        stone = "●" if self.game.current_player == BLACK else "○"
        self.turn_label.config(text=f"輪到：{stone} {player_name}")
        self.diff_label.config(text=f"AI 難度：{self.difficulty}")
        self.prisoner_black_label.config(text=f"黑棋被提：{self.game.prisoners[BLACK]} 子")
        self.prisoner_white_label.config(text=f"白棋被提：{self.game.prisoners[WHITE]} 子")

    # ------------------------------------------------------------------
    # 輔助
    # ------------------------------------------------------------------
    def _get_star_points(self, n: int):
        if n == 19:
            pts = [3, 9, 15]
        elif n == 13:
            pts = [3, 6, 9]
        elif n == 9:
            pts = [2, 4, 6]
        else:
            return []
        return [(r, c) for r in pts for c in pts]

    def _show_rules(self):
        rules = (
            "圍棋基本規則\n\n"
            "1. 黑棋先下，雙方輪流落子於交叉點。\n"
            "2. 棋子落下後不能移動。\n"
            "3. 被對方完全包圍（無氣）的棋子或棋群會被提走。\n"
            "4. 禁止自殺落子（除非能提掉對方棋子）。\n"
            "5. 劫：不能立刻回提剛被提走的單子（需先在他處落子）。\n"
            "6. 雙方連續傳遞（Pass）則遊戲結束。\n"
            "7. 計分（中國規則）：棋盤上的子數 + 圍住的地數。\n"
            "   黑棋需貼 6.5 目給白棋。\n\n"
            "操作說明\n"
            "- 點擊棋盤落子\n"
            "- 傳遞：放棄本回合\n"
            "- 悔棋：撤回上一步\n"
            "- 認輸：直接認輸\n"
            "- 雙方 Pass 後進入死子標記模式，點擊死子後按「計算結果」"
        )
        messagebox.showinfo("圍棋規則說明", rules)

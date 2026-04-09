# CLAUDE.md

本文檔為 Claude Code（claude.ai/code）提供此存儲庫中的工作指引。

## 項目概要

這是一個 **Python 遊戲開發項目**，包含多款小遊戲，使用 Tkinter 和 Pygame 等框架。

### 主要項目
1. **go_game** (圍棋) — 完整的圍棋遊戲，包含 AI 對手、GUI、計分邏輯
2. **fluppy-bird** (鳥類飛行遊戲) — Pygame 2D 遊戲示範
3. **piaon-game** — 規劃中

## 技術棧
- **語言**: Python 3.8+
- **GUI 框架**: Tkinter (圍棋)、Pygame (Flappy Bird)
- **編碼**: UTF-8，支援中文

## 運行與配置

詳見 `.github/copilot-instructions.md` 完整指引。

快速開始：
```bash
python go_game/main.py       # 執行圍棋遊戲
python fluppy-bird/main.py   # 執行 Flappy Bird
```

## 項目約定
- 遊戲邏輯與 UI 分離
- 常數統一定義（colors, sizes, game rules）
- 核心模組獨立，方便重用與測試
- 中文文檔優先，代碼註解使用中文

_上次更新: 2026-04-09_

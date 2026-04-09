# 遊戲開發專案指引

這是一個小遊戲集合項目，使用 Python 開發各類遊戲應用。

## 項目結構

```
agentic_worker/
├── go_game/          # 圍棋遊戲（AI 對戰、GUI）
├── fluppy-bird/      # 2D 航班遊戲（類似 Flappy Bird）
└── piaon-game/       # 興建中...
```

## 代碼風格

### Python 規範
- **版本**: Python 3.8 以上
- **風格**: PEP 8 遵循
- **編碼**: UTF-8（支援中文註解和變數名稱）
- **每個模塊**: 添加簡短的中文描述註釋

### 模組組織
每個遊戲專案獨立配置：
- `main.py` — 程式入口
- `<module>.py` — 具體功能模組
- 核心邏輯與 UI 分離（如 `game.py` + `gui.py`）

## 架構與設計

### 圍棋遊戲 (`go_game/`)
```
game.py      → 遊戲邏輯與狀態管理
board.py     → 棋盤資料結構
gui.py       → Tkinter 使用者介面
ai.py        → AI 對手邏輯
scoring.py   → 計分機制（中國規則）
constants.py → 常數與顏色設定
```

**關鍵設計**:
- 棋盤狀態用 2D 陣列表示
- AI 採用難度等級（簡單/中等）
- GUI 使用 Tkinter（跨平台相容性）

### Flappy Bird 遊戲 (`fluppy-bird/`)
- 使用 Pygame 引擎
- 物理引擎包含重力、碰撞偵測
- 簡單狀態機（遊戲中、遊戲結束）

## 構建與執行

### 相依套件安裝
```bash
# 圍棋遊戲
# 只需 tkinter（內建於 Python）+ 標準庫

# Flappy Bird
pip install pygame
```

### 運行遊戲
```bash
# 圍棋遊戲
python go_game/main.py

# Flappy Bird
python fluppy-bird/main.py
```

### 測試
目前無自動化測試。遊戲功能通過手動測試驗證。

## 開發約定

### 命名與狀態
- 遊戲狀態常數使用大寫：`EMPTY`, `BLACK`, `WHITE`, `PLAYING`, `GAME_OVER`
- 顏色常數統一定義在 `constants.py`
- GUI 元件名稱清楚指示功能：`btn_play`, `canvas_board`

### 中文支援
- UI 標籤、按鈕資訊優先使用繁體中文（台灣用語）
- 程式碼註解使用中文
- 避免混合簡繁，選定一種方言一致使用

### 模組職責
- **邏輯層** (`game.py`, `board.py`): 不依賴 GUI，便於測試和重用
- **表示層** (`gui.py`): 只負責顯示，不包含遊戲規則邏輯
- **AI 層** (`ai.py`): 獨立決策模組，可替換演算法

## 常見工作流程

### 添加新遊戲功能
1. 在對應的 `<game>/` 資料夾建立或修改模組
2. 核心邏輯與 GUI 分離
3. 在 `main.py` 中匯入並啟動

### 改進 AI
- 編輯 `<game>/ai.py` 和 `<game>/constants.py` 的難度參數
- 確保 AI 決策邏輯獨立於 GUI

### 調整 UI
- 修改 `<game>/gui.py`
- 颜色與尺寸常數保存在 `constants.py`

## 提示與陷阱

- **圍棋計分**: 中國規則，黑棋貼 6.5 目（詳見 `scoring.py`）
- **Pygame 初始化**: 必須在導入遊戲模組之前調用 `pygame.init()`
- **Tkinter DPI**: 高分辨率螢幕需要縮放調整，參見 `go_game/main.py` 的試驗性支援

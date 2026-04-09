"""
圍棋遊戲主程式入口。
執行方式：python main.py
"""
import tkinter as tk
from gui import GoGameGUI


def main():
    root = tk.Tk()
    root.title("圍棋 — Go Game")
    root.resizable(False, False)

    # 高 DPI 螢幕支援
    try:
        root.tk.call("tk", "scaling", 1.5)
    except Exception:
        pass

    GoGameGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

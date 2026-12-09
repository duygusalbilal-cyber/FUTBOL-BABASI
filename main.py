import tkinter as tk
from tkinter import ttk
from game_engine import GameEngine
class App:
    def __init__(self, r):
        self.r, self.e = r, GameEngine(); r.title("Futbol Menejer 27"); r.geometry("700x450")
        for t in self.e.teams: tk.Button(r, text=t["name"], command=lambda i=t["id"]: self.go(i)).pack(side="left", padx=6, pady=10)
        self.lb = tk.Listbox(r, width=90, height=18); self.lb.pack()
    def go(self, i):
        self.e.select_team(i); self.e.simulate_week(); self.lb.delete(0,"end")
        for x in self.e.logs: self.lb.insert("end", x)
if __name__ == "__main__":
    root = tk.Tk(); App(root); root.mainloop()

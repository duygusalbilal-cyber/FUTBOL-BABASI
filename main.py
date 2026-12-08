import customtkinter as ctk
from game_engine import FutbolBabasiEngine

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class FutbolBabasiApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.e = FutbolBabasiEngine()
        self.title(f"{self.e.game_name} - {self.e.season}")
        self.geometry("1000x620")
        top = ctk.CTkFrame(self); top.pack(fill="x", padx=10, pady=8)
        opts = [f"{c['name']} ({c['id']})" for c in self.e.clubs]
        self.combo = ctk.CTkComboBox(top, width=210, values=opts, command=self._on_club)
        self.combo.set(opts[0]); self.combo.pack(side="left", padx=6)
        self.lbl_b = ctk.CTkLabel(top, text="", text_color="#22c55e", font=ctk.CTkFont(weight="bold"))
        self.lbl_b.pack(side="left", padx=12)
        self.lbl_w = ctk.CTkLabel(top, text="", font=ctk.CTkFont(weight="bold"))
        self.lbl_w.pack(side="left", padx=10)
        ctk.CTkButton(top, text="Haftayi Oyna", fg_color="#15803d", command=self._step).pack(side="right", padx=8)
        mid = ctk.CTkFrame(self); mid.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.sq = ctk.CTkTextbox(mid, font=ctk.CTkFont(family="Consolas", size=12))
        self.sq.pack(side="left", fill="both", expand=True, padx=(0, 5), pady=6)
        self.inf = ctk.CTkTextbox(mid, font=ctk.CTkFont(family="Consolas", size=12))
        self.inf.pack(side="right", fill="both", expand=True, padx=(5, 0), pady=6)
        self._refresh()

    def _on_club(self, v):
        self.e.selected_club_id = v.split("(")[-1].rstrip(")"); self._refresh()

    def _step(self):
        self.e.simulate_week(); self._refresh()

    def _refresh(self):
        c = self.e.get_club()
        self.lbl_b.configure(text=f"Butce: {c['budget']:,} EUR")
        self.lbl_w.configure(text=f"Hafta: {self.e.week} ({self.e.season})")
        self.sq.delete("1.0", "end")
        for p in c["squad"]:
            self.sq.insert("end", f"{p['pos']:3s} | OVR {p['ovr']} | {p['name']} | {p['value']:,} EUR\n")
        self.inf.delete("1.0", "end"); self.inf.insert("end", "=== PUAN DURUMU ===\n")
        for i, r in enumerate(self.e.sorted_table(), 1):
            self.inf.insert("end", f"{i}. {r['name']:14s} O:{r['played']} G:{r['w']} B:{r['d']} M:{r['l']} AV:{r['gf']-r['ga']:+d} P:{r['pts']}\n")
        self.inf.insert("end", "\n=== OLAYLAR ===\n")
        for h in self.e.history[-8:]:
            self.inf.insert("end", h + "\n")

if __name__ == "__main__":
    FutbolBabasiApp().mainloop()

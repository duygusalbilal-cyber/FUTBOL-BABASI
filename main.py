import customtkinter as ctk
from game_engine import FutbolBabasiEngine, TACTIC_MODIFIERS

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class FutbolBabasiApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.e = FutbolBabasiEngine()
        self.title(f"{self.e.game_name} - {self.e.season} (Kapsamli Surum)")
        self.geometry("1280x780")
        self._build_ui()
        self._refresh()

    def _build_ui(self):
        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=10, pady=8)

        l_opts = [f"{l['name']} ({l['id']})" for l in self.e.leagues]
        self.l_combo = ctk.CTkComboBox(top, width=220, values=l_opts, command=self._on_league)
        self.l_combo.set(l_opts[0])
        self.l_combo.pack(side="left", padx=4)

        self.c_combo = ctk.CTkComboBox(top, width=200, values=[], command=self._on_club)
        self.c_combo.pack(side="left", padx=4)

        self.tac_combo = ctk.CTkComboBox(top, width=165, values=list(TACTIC_MODIFIERS.keys()), command=self._on_tactic)
        self.tac_combo.pack(side="left", padx=4)

        self.lbl_b = ctk.CTkLabel(top, text="", text_color="#22c55e", font=ctk.CTkFont(weight="bold"))
        self.lbl_b.pack(side="left", padx=10)

        self.lbl_w = ctk.CTkLabel(top, text="", font=ctk.CTkFont(weight="bold"))
        self.lbl_w.pack(side="left", padx=8)

        ctk.CTkButton(top, text="Antrenman", fg_color="#1d4ed8", width=105, command=self._on_train).pack(side="right", padx=4)
        ctk.CTkButton(top, text="Haftayi Oyna", fg_color="#15803d", width=125, command=self._on_week).pack(side="right", padx=4)

        tabs = ctk.CTkTabview(self)
        tabs.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        t1 = tabs.add("Kadro, Taktik & Lig")
        t2 = tabs.add("Transfer Pazari")

        left = ctk.CTkFrame(t1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=4)
        self.sq = ctk.CTkTextbox(left, font=ctk.CTkFont(family="Consolas", size=12))
        self.sq.pack(fill="both", expand=True, padx=6, pady=6)

        act_bar = ctk.CTkFrame(left)
        act_bar.pack(fill="x", padx=6, pady=(0, 6))
        self.p_combo = ctk.CTkComboBox(act_bar, width=240, values=[])
        self.p_combo.pack(side="left", padx=4)
        ctk.CTkButton(act_bar, text="+2 Yil Sozlesme", fg_color="#0369a1", width=120, command=self._on_renew).pack(side="left", padx=4)
        ctk.CTkButton(act_bar, text="Sat", fg_color="#b91c1c", width=70, command=self._on_sell).pack(side="left", padx=4)

        right = ctk.CTkFrame(t1)
        right.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=4)
        self.inf = ctk.CTkTextbox(right, font=ctk.CTkFont(family="Consolas", size=12))
        self.inf.pack(fill="both", expand=True, padx=6, pady=6)

        m_top = ctk.CTkFrame(t2)
        m_top.pack(fill="x", padx=6, pady=6)
        self.pos_c = ctk.CTkComboBox(m_top, width=100, values=["ALL", "GK", "CB", "LB", "RB", "CDM", "CM", "CAM", "LW", "RW", "ST"], command=lambda _: self._refresh_market())
        self.pos_c.set("ALL"); self.pos_c.pack(side="left", padx=4)
        self.q_e = ctk.CTkEntry(m_top, width=220, placeholder_text="Oyuncu veya kulup ara...")
        self.q_e.pack(side="left", padx=4)
        ctk.CTkButton(m_top, text="Ara", width=80, command=self._refresh_market).pack(side="left", padx=4)

        self.mkt_box = ctk.CTkTextbox(t2, font=ctk.CTkFont(family="Consolas", size=12))
        self.mkt_box.pack(fill="both", expand=True, padx=6, pady=4)

        m_bot = ctk.CTkFrame(t2)
        m_bot.pack(fill="x", padx=6, pady=(0, 6))
        self.buy_c = ctk.CTkComboBox(m_bot, width=480, values=[])
        self.buy_c.pack(side="left", padx=4)
        ctk.CTkButton(m_bot, text="Transferi Bitir", fg_color="#15803d", width=130, command=self._on_buy).pack(side="left", padx=6)
        self.msg_lbl = ctk.CTkLabel(m_bot, text="", text_color="#38bdf8")
        self.msg_lbl.pack(side="left", padx=8)

    def _reload_clubs(self):
        lg = self.e.get_league()
        vals = [f"{c['name']} ({c['id']})" for c in lg.get("clubs", [])]
        self.c_combo.configure(values=vals)
        cur = self.e.get_club()
        label = f"{cur['name']} ({cur['id']})"
        self.c_combo.set(label if label in vals else vals[0])

    def _on_league(self, v):
        self.e.set_league(v.split("(")[-1].rstrip(")"))
        self._reload_clubs(); self._refresh()

    def _on_club(self, v):
        self.e.selected_club_id = v.split("(")[-1].rstrip(")")
        self.e.save_career(); self._refresh()

    def _on_tactic(self, v):
        self.e.set_tactic(v); self._refresh()

    def _on_train(self):
        self.msg_lbl.configure(text=self.e.train_squad()); self._refresh()

    def _on_week(self):
        self.e.simulate_week(); self._refresh()

    def _on_renew(self):
        p_name = self.p_combo.get().split(" | ")[0]
        ok, m = self.e.renew_contract(p_name)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _on_sell(self):
        p_name = self.p_combo.get().split(" | ")[0]
        ok, m = self.e.sell_player(p_name)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _on_buy(self):
        sel = self.buy_c.get()
        if "||" not in sel:
            return
        left_p, sid = sel.split("||", 1)
        p_name = left_p.split(" | ")[1].strip()
        ok, m = self.e.buy_player(sid.strip(), p_name)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _refresh_market(self):
        items = self.e.list_market_players(self.pos_c.get() or "ALL", 0, self.q_e.get() or "")
        self.mkt_box.delete("1.0", "end")
        vals = []
        for it in items[:80]:
            p, s, fee = it["player"], it["seller"], it["fee"]
            self.mkt_box.insert("end", f"{p['pos']:3s} | OVR {p['ovr']} | {p['name']:22s} | {s['name']:18s} | {fee:,} EUR\n")
            vals.append(f"OVR {p['ovr']} | {p['name']} ({s['name']}) | {fee:,} EUR ||{s['id']}")
        self.buy_c.configure(values=vals)
        if vals:
            self.buy_c.set(vals[0])

    def _refresh(self):
        self._reload_clubs()
        c = self.e.get_club()
        lg = self.e.get_league()
        self.tac_combo.set(c.get("tactic", "4-2-3-1 Dengeli"))
        self.lbl_b.configure(text=f"Butce: {c['budget']:,} EUR")
        self.lbl_w.configure(text=f"Hafta {self.e.week} | {lg['name']}")

        self.sq.delete("1.0", "end")
        p_vals = []
        for p in c.get("squad", []):
            inj = f"SAK({p['injury']}h)" if int(p.get("injury", 0)) > 0 else "HAZIR"
            self.sq.insert("end", f"{p['pos']:3s} | OVR {p['ovr']} | Kond {p.get('fitness',90)}% | Mor {p.get('morale',80)} | {inj:8s} | {p['name']:20s} | {p.get('contract', 2)}y\n")
            p_vals.append(f"{p['name']} | {p['pos']} OVR {p['ovr']}")
        self.p_combo.configure(values=p_vals)
        if p_vals:
            self.p_combo.set(p_vals[0])

        self.inf.delete("1.0", "end")
        self.inf.insert("end", f"=== {lg['name'].upper()} PUAN DURUMU ===\n")
        for i, r in enumerate(self.e.sorted_table(), 1):
            self.inf.insert("end", f"{i:2d}. {r['name']:18s} O:{r['played']:2d} G:{r['w']:2d} B:{r['d']:2d} M:{r['l']:2d} AV:{r['gf']-r['ga']:+3d} P:{r['pts']:2d}\n")
        self.inf.insert("end", "\n=== GUNLUK & MACLAR ===\n")
        for h in self.e.history[-10:]:
            self.inf.insert("end", h + "\n")

        self._refresh_market()


if __name__ == "__main__":
    FutbolBabasiApp().mainloop()


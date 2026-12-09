import customtkinter as ctk
from game_engine import FutbolBabasiEngine

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class FutbolBabasiApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.engine = FutbolBabasiEngine("data_2026_2027.json", auto_update=True)
        self.title(f"{self.engine.game_name} - {self.engine.season} (v{self.engine.version})")
        self.geometry("1220x740")
        self._build_ui()
        self._refresh_all()

    def _build_ui(self):
        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(top, text="Lig:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(8, 4))
        league_opts = [f"{lg['name']} ({lg['id']})" for lg in self.engine.leagues]
        self.league_combo = ctk.CTkComboBox(top, width=230, values=league_opts, command=self._on_league_change)
        self.league_combo.set(league_opts[0])
        self.league_combo.pack(side="left", padx=4)

        ctk.CTkLabel(top, text="Kulup:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(10, 4))
        self.club_combo = ctk.CTkComboBox(top, width=200, values=[], command=self._on_club_change)
        self.club_combo.pack(side="left", padx=4)

        self.budget_lbl = ctk.CTkLabel(top, text="", text_color="#22c55e", font=ctk.CTkFont(weight="bold"))
        self.budget_lbl.pack(side="left", padx=12)

        self.week_lbl = ctk.CTkLabel(top, text="", font=ctk.CTkFont(weight="bold"))
        self.week_lbl.pack(side="left", padx=8)

        ctk.CTkButton(top, text="Guncelleme Kontrol", fg_color="#1d4ed8", width=140, command=self._on_update).pack(side="right", padx=6)
        ctk.CTkButton(top, text="Haftayi Oyna", fg_color="#15803d", width=130, command=self._on_next_week).pack(side="right", padx=6)

        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.tab_squad = self.tabs.add("Kadro & Lig")
        self.tab_transfer = self.tabs.add("Transfer Pazari")

        # --- Kadro & Lig Sekmesi ---
        mid = ctk.CTkFrame(self.tab_squad)
        mid.pack(fill="both", expand=True, padx=4, pady=4)

        left = ctk.CTkFrame(mid)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=4)
        ctk.CTkLabel(left, text="Kadro (2026-2027)", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=8, pady=4)
        self.squad_box = ctk.CTkTextbox(left, font=ctk.CTkFont(family="Consolas", size=12))
        self.squad_box.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        sell_bar = ctk.CTkFrame(left)
        sell_bar.pack(fill="x", padx=8, pady=(0, 8))
        self.sell_combo = ctk.CTkComboBox(sell_bar, width=260, values=[])
        self.sell_combo.pack(side="left", padx=4)
        ctk.CTkButton(sell_bar, text="Oyuncu Sat", fg_color="#b91c1c", width=110, command=self._on_sell).pack(side="left", padx=6)

        right = ctk.CTkFrame(mid)
        right.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=4)
        ctk.CTkLabel(right, text="Puan Durumu & Gunluk", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=8, pady=4)
        self.info_box = ctk.CTkTextbox(right, font=ctk.CTkFont(family="Consolas", size=12))
        self.info_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # --- Transfer Pazari Sekmesi ---
        t_top = ctk.CTkFrame(self.tab_transfer)
        t_top.pack(fill="x", padx=6, pady=6)

        self.pos_combo = ctk.CTkComboBox(
            t_top, width=110, values=["ALL", "GK", "CB", "LB", "RB", "CDM", "CM", "CAM", "LW", "RW", "ST"], command=lambda _: self._refresh_market()
        )
        self.pos_combo.set("ALL")
        self.pos_combo.pack(side="left", padx=4)

        self.ovr_combo = ctk.CTkComboBox(t_top, width=120, values=["0", "75", "80", "85", "88"], command=lambda _: self._refresh_market())
        self.ovr_combo.set("75")
        self.ovr_combo.pack(side="left", padx=4)

        self.search_entry = ctk.CTkEntry(t_top, width=220, placeholder_text="Oyuncu veya kulup ara...")
        self.search_entry.pack(side="left", padx=4)
        ctk.CTkButton(t_top, text="Filtrele", width=90, command=self._refresh_market).pack(side="left", padx=4)

        self.market_box = ctk.CTkTextbox(self.tab_transfer, height=260, font=ctk.CTkFont(family="Consolas", size=12))
        self.market_box.pack(fill="both", expand=True, padx=6, pady=4)

        t_act = ctk.CTkFrame(self.tab_transfer)
        t_act.pack(fill="x", padx=6, pady=(0, 8))
        self.market_target_combo = ctk.CTkComboBox(t_act, width=480, values=[])
        self.market_target_combo.pack(side="left", padx=4)
        ctk.CTkButton(t_act, text="Transferi Tamamla", fg_color="#15803d", width=150, command=self._on_buy).pack(side="left", padx=8)
        self.transfer_msg_lbl = ctk.CTkLabel(t_act, text="", text_color="#38bdf8")
        self.transfer_msg_lbl.pack(side="left", padx=10)

    def _reload_club_options(self):
        lg = self.engine.get_league()
        opts = [f"{c['name']} ({c['id']})" for c in lg.get("clubs", [])]
        self.club_combo.configure(values=opts)
        cur = self.engine.get_club()
        cur_label = f"{cur['name']} ({cur['id']})"
        if cur_label in opts:
            self.club_combo.set(cur_label)
        elif opts:
            self.club_combo.set(opts[0])
            self.engine.selected_club_id = opts[0].split("(")[-1].rstrip(")")

    def _on_league_change(self, choice: str):
        lid = choice.split("(")[-1].rstrip(")")
        self.engine.set_league(lid)
        self._reload_club_options()
        self._refresh_all()

    def _on_club_change(self, choice: str):
        cid = choice.split("(")[-1].rstrip(")")
        self.engine.selected_club_id = cid
        self._refresh_all()

    def _on_next_week(self):
        self.engine.simulate_week()
        self._refresh_all()

    def _on_update(self):
        msg = self.engine.run_auto_update()
        self.transfer_msg_lbl.configure(text=msg)
        self.title(f"{self.engine.game_name} - {self.engine.season} (v{self.engine.version})")
        self._reload_club_options()
        self._refresh_all()

    def _on_sell(self):
        sel = self.sell_combo.get()
        if not sel:
            return
        p_name = sel.split(" | ")[0]
        ok, msg = self.engine.sell_player(p_name)
        self.transfer_msg_lbl.configure(text=msg, text_color="#22c55e" if ok else "#f87171")
        self._refresh_all()

    def _on_buy(self):
        sel = self.market_target_combo.get()
        if not sel or "||" not in sel:
            return
        left_part, seller_id = sel.split("||", 1)
        p_name = left_part.split(" | ")[1].strip()
        ok, msg = self.engine.buy_player(seller_id.strip(), p_name)
        self.transfer_msg_lbl.configure(text=msg, text_color="#22c55e" if ok else "#f87171")
        self._refresh_all()

    def _refresh_market(self):
        pos = self.pos_combo.get() or "ALL"
        min_ovr = int(self.ovr_combo.get() or "0")
        q = self.search_entry.get() or ""
        items = self.engine.list_market_players(pos_filter=pos, min_ovr=min_ovr, search_query=q)

        self.market_box.delete("1.0", "end")
        combo_vals = []
        for item in items[:80]:
            p = item["player"]
            s = item["seller"]
            lg = item["league"]
            fee = item["fee"]
            line = f"{p['pos']:3s} | {p['name']:22s} | OVR {p['ovr']} | {s['name']:18s} ({lg['id'].upper()}) | Bonservis: {fee:,} EUR"
            self.market_box.insert("end", line + "\n")
            combo_vals.append(f"OVR {p['ovr']} | {p['name']} ({s['name']}) | {fee:,} EUR ||{s['id']}")

        self.market_target_combo.configure(values=combo_vals)
        if combo_vals:
            self.market_target_combo.set(combo_vals[0])
        else:
            self.market_target_combo.set("")

    def _refresh_all(self):
        club = self.engine.get_club()
        lg = self.engine.get_league()
        self.budget_lbl.configure(text=f"Butce: {club['budget']:,} EUR")
        self.week_lbl.configure(text=f"Hafta: {self.engine.week} | {lg['name']}")

        self.squad_box.delete("1.0", "end")
        sell_vals = []
        for p in club.get("squad", []):
            self.squad_box.insert(
                "end",
                f"{p['pos']:3s} | OVR {p['ovr']} | Yas {p['age']} | {p['name']:22s} | Maas: {p['wage']:,} | Deger: {p['value']:,} EUR\n",
            )
            sell_vals.append(f"{p['name']} | Satis: {max(500000, int(p['value'] * 0.25)):,} EUR")

        self.sell_combo.configure(values=sell_vals)
        if sell_vals:
            self.sell_combo.set(sell_vals[0])
        else:
            self.sell_combo.set("")

        self.info_box.delete("1.0", "end")
        self.info_box.insert("end", f"=== {lg['name'].upper()} PUAN DURUMU ===\n")
        for idx, row in enumerate(self.engine.sorted_table(), start=1):
            av = row["gf"] - row["ga"]
            self.info_box.insert(
                "end",
                f"{idx:2d}. {row['name']:20s} O:{row['played']:2d} G:{row['w']:2d} B:{row['d']:2d} M:{row['l']:2d} AV:{av:+3d} P:{row['pts']:2d}\n",
            )

        self.info_box.insert("end", "\n=== SON OLAYLAR & GUNCELLENME ===\n")
        for line in self.engine.history[-10:]:
            self.info_box.insert("end", line + "\n")

        self._refresh_market()


if __name__ == "__main__":
    FutbolBabasiApp().mainloop()

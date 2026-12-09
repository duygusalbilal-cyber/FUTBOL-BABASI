from pathlib import Path
import customtkinter as ctk
from game_engine import FutbolBabasiEngine, TACTIC_MODIFIERS, PRESSING_MODS, TEMPO_MODS

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def get_local_pack_info() -> str:
    pack_dir = Path.home() / "Desktop" / "FUTBOL-BABASI_Pack_2.5GB"
    if not pack_dir.exists():
        return "Yerel Paket: Yok"
    total = sum(f.stat().st_size for f in pack_dir.rglob("*") if f.is_file())
    return f"Yerel Paket: {total / (1024**3):.2f} GB"


class FutbolBabasiApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.e = FutbolBabasiEngine()
        self.title(f"{self.e.game_name} - {self.e.season} (FM-2027 Hepsi Bir Arada)")
        self.geometry("1460x900")
        self.configure(fg_color="#070b14")
        self._build_ui()
        self._refresh()

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="#111827", corner_radius=12)
        header.pack(fill="x", padx=12, pady=(10, 6))

        l_opts = [f"{l['name']} ({l['id']})" for l in self.e.leagues]
        self.l_combo = ctk.CTkComboBox(header, width=205, values=l_opts, command=self._on_league)
        self.l_combo.set(l_opts[0]); self.l_combo.pack(side="left", padx=4, pady=8)

        self.c_combo = ctk.CTkComboBox(header, width=175, values=[], command=self._on_club)
        self.c_combo.pack(side="left", padx=4, pady=8)

        self.tac_combo = ctk.CTkComboBox(header, width=150, values=list(TACTIC_MODIFIERS.keys()), command=lambda _: self._on_tactics_change())
        self.tac_combo.pack(side="left", padx=3, pady=8)

        self.prs_combo = ctk.CTkComboBox(header, width=125, values=list(PRESSING_MODS.keys()), command=lambda _: self._on_tactics_change())
        self.prs_combo.pack(side="left", padx=3, pady=8)

        self.tmp_combo = ctk.CTkComboBox(header, width=130, values=list(TEMPO_MODS.keys()), command=lambda _: self._on_tactics_change())
        self.tmp_combo.pack(side="left", padx=3, pady=8)

        self.lbl_b = ctk.CTkLabel(header, text="", text_color="#22c55e", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_b.pack(side="left", padx=6)

        self.lbl_w = ctk.CTkLabel(header, text="", text_color="#e2e8f0", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_w.pack(side="left", padx=6)

        ctk.CTkButton(header, text="Hizli Hafta", fg_color="#334155", width=95, command=self._on_fast_week).pack(side="right", padx=3, pady=8)
        ctk.CTkButton(header, text="Maca Basla", fg_color="#16a34a", width=108, command=self._on_start_match).pack(side="right", padx=3, pady=8)
        ctk.CTkButton(header, text="Antrenman", fg_color="#2563eb", width=95, command=self._on_train).pack(side="right", padx=3, pady=8)

        self.tabs = ctk.CTkTabview(self, fg_color="#0f172a", corner_radius=12)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        t_home = self.tabs.add("Kadro & Taktik")
        t_match = self.tabs.add("Canli Mac Merkezi")
        t_mkt = self.tabs.add("Transfer, Kiralik & Scout")
        t_club = self.tabs.add("Kulup, Altyapi & Sezon")

        left = ctk.CTkFrame(t_home, fg_color="#111827", corner_radius=10)
        left.pack(side="left", fill="both", expand=True, padx=(4, 6), pady=6)
        self.lbl_club_meta = ctk.CTkLabel(left, text="", text_color="#38bdf8", font=ctk.CTkFont(size=13, weight="bold"))
        self.lbl_club_meta.pack(anchor="w", padx=10, pady=(8, 2))
        self.sq = ctk.CTkTextbox(left, fg_color="#070b14", font=ctk.CTkFont(family="Consolas", size=12))
        self.sq.pack(fill="both", expand=True, padx=10, pady=6)

        act_bar = ctk.CTkFrame(left, fg_color="#1e293b")
        act_bar.pack(fill="x", padx=10, pady=(0, 10))
        self.p_combo = ctk.CTkComboBox(act_bar, width=220, values=[])
        self.p_combo.pack(side="left", padx=4, pady=6)
        ctk.CTkButton(act_bar, text="XI / Yedek", fg_color="#059669", width=90, command=self._on_toggle_xi).pack(side="left", padx=3)
        ctk.CTkButton(act_bar, text="Oto XI", fg_color="#4f46e5", width=72, command=self._on_auto_xi).pack(side="left", padx=3)
        ctk.CTkButton(act_bar, text="+2y Soz.", fg_color="#0284c7", width=78, command=self._on_renew).pack(side="left", padx=3)
        ctk.CTkButton(act_bar, text="Sat", fg_color="#dc2626", width=55, command=self._on_sell).pack(side="left", padx=3)

        right = ctk.CTkFrame(t_home, fg_color="#111827", corner_radius=10)
        right.pack(side="right", fill="both", expand=True, padx=(6, 4), pady=6)
        self.inf = ctk.CTkTextbox(right, fg_color="#070b14", font=ctk.CTkFont(family="Consolas", size=12))
        self.inf.pack(fill="both", expand=True, padx=10, pady=10)

        m_score = ctk.CTkFrame(t_match, fg_color="#111827", corner_radius=10)
        m_score.pack(fill="x", padx=6, pady=6)
        self.lbl_scoreboard = ctk.CTkLabel(m_score, text="Mac bekleniyor - 'Maca Basla' butonuna tiklayin.", text_color="#fbbf24", font=ctk.CTkFont(size=17, weight="bold"))
        self.lbl_scoreboard.pack(pady=10)

        m_ctrl = ctk.CTkFrame(t_match, fg_color="#1e293b", corner_radius=10)
        m_ctrl.pack(fill="x", padx=6, pady=(0, 6))
        ctk.CTkButton(m_ctrl, text="+5 Dakika", fg_color="#16a34a", width=105, command=lambda: self._step_match(5)).pack(side="left", padx=5, pady=6)
        ctk.CTkButton(m_ctrl, text="+15 Dakika", fg_color="#0284c7", width=110, command=lambda: self._step_match(15)).pack(side="left", padx=5, pady=6)
        ctk.CTkButton(m_ctrl, text="90'a Bitir & Haftayi Tamamla", fg_color="#d97706", width=195, command=self._finish_match_week).pack(side="left", padx=5, pady=6)

        m_sub = ctk.CTkFrame(t_match, fg_color="#111827", corner_radius=10)
        m_sub.pack(fill="x", padx=6, pady=(0, 6))
        ctk.CTkLabel(m_sub, text="Cikan:", text_color="#cbd5e1").pack(side="left", padx=(8, 4))
        self.sub_out_c = ctk.CTkComboBox(m_sub, width=200, values=[])
        self.sub_out_c.pack(side="left", padx=4, pady=6)
        ctk.CTkLabel(m_sub, text="Giren:", text_color="#cbd5e1").pack(side="left", padx=(8, 4))
        self.sub_in_c = ctk.CTkComboBox(m_sub, width=200, values=[])
        self.sub_in_c.pack(side="left", padx=4, pady=6)
        ctk.CTkButton(m_sub, text="Oyuncu Degistir", fg_color="#7c3aed", width=135, command=self._on_sub).pack(side="left", padx=8)

        self.match_box = ctk.CTkTextbox(t_match, fg_color="#070b14", font=ctk.CTkFont(family="Consolas", size=12))
        self.match_box.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        m_top = ctk.CTkFrame(t_mkt, fg_color="#111827")
        m_top.pack(fill="x", padx=6, pady=6)
        self.pos_c = ctk.CTkComboBox(m_top, width=100, values=["ALL", "GK", "CB", "LB", "RB", "CDM", "CM", "CAM", "LW", "RW", "ST"], command=lambda _: self._refresh_market())
        self.pos_c.set("ALL"); self.pos_c.pack(side="left", padx=4, pady=6)
        self.q_e = ctk.CTkEntry(m_top, width=230, placeholder_text="Oyuncu veya kulup ara...")
        self.q_e.pack(side="left", padx=4, pady=6)
        ctk.CTkButton(m_top, text="Ara", width=80, command=self._refresh_market).pack(side="left", padx=4, pady=6)

        self.mkt_box = ctk.CTkTextbox(t_mkt, fg_color="#070b14", font=ctk.CTkFont(family="Consolas", size=12))
        self.mkt_box.pack(fill="both", expand=True, padx=6, pady=4)

        m_bot = ctk.CTkFrame(t_mkt, fg_color="#111827")
        m_bot.pack(fill="x", padx=6, pady=(0, 6))
        self.buy_c = ctk.CTkComboBox(m_bot, width=440, values=[])
        self.buy_c.pack(side="left", padx=6, pady=6)
        ctk.CTkButton(m_bot, text="Scout", fg_color="#4f46e5", width=85, command=self._on_scout).pack(side="left", padx=3)
        ctk.CTkButton(m_bot, text="Kirala", fg_color="#0284c7", width=85, command=self._on_loan).pack(side="left", padx=3)
        ctk.CTkButton(m_bot, text="Satin Al", fg_color="#16a34a", width=105, command=self._on_buy).pack(side="left", padx=3)
        self.msg_lbl = ctk.CTkLabel(m_bot, text="", text_color="#38bdf8")
        self.msg_lbl.pack(side="left", padx=8)

        c_top = ctk.CTkFrame(t_club, fg_color="#111827")
        c_top.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkButton(c_top, text="Altyapidan Genc Cikar (1.2M EUR)", fg_color="#7c3aed", width=230, command=self._on_youth).pack(side="left", padx=6, pady=6)
        ctk.CTkButton(c_top, text="Yeni Sezon Baslat (Sifirla)", fg_color="#b91c1c", width=210, command=self._on_reset_season).pack(side="left", padx=6, pady=6)

        self.club_box = ctk.CTkTextbox(t_club, fg_color="#070b14", font=ctk.CTkFont(family="Consolas", size=12))
        self.club_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))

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

    def _on_tactics_change(self):
        self.e.set_tactics_suite(self.tac_combo.get(), self.prs_combo.get(), self.tmp_combo.get())
        self._refresh()

    def _on_train(self):
        self.msg_lbl.configure(text=self.e.train_squad()); self._refresh()

    def _on_fast_week(self):
        self.e.simulate_week(); self._refresh()

    def _on_start_match(self):
        sess = self.e.start_week_matchday()
        if sess:
            self.tabs.set("Canli Mac Merkezi")
        self._refresh()

    def _step_match(self, mins: int):
        sess = self.e.active_match
        if not sess:
            return
        sess.step_minutes(mins)
        if sess.finished:
            self._finish_match_week()
        else:
            self._refresh()

    def _finish_match_week(self):
        sess = self.e.active_match
        if sess and not sess.finished:
            sess.step_minutes(90 - sess.minute)
        self.e.finalize_week_after_match()
        self.tabs.set("Kadro & Taktik")
        self._refresh()

    def _on_sub(self):
        sess = self.e.active_match
        if not sess or sess.finished:
            return
        ok, m = sess.substitute_player(self.e.get_club(), self.sub_out_c.get(), self.sub_in_c.get())
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171")
        self._refresh()

    def _on_toggle_xi(self):
        p_name = self.p_combo.get().split(" | ")[0]
        ok, m = self.e.toggle_xi(p_name)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _on_auto_xi(self):
        m = self.e.auto_pick_xi()
        self.msg_lbl.configure(text=m, text_color="#22c55e"); self._refresh()

    def _on_youth(self):
        ok, m = self.e.promote_youth_player()
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _on_reset_season(self):
        self.e.reset_season()
        self.msg_lbl.configure(text="Yeni sezon sifirlandi.", text_color="#38bdf8"); self._refresh()

    def _on_scout(self):
        sel = self.buy_c.get()
        if "||" not in sel:
            return
        p_name = sel.split("||", 1)[0].split(" | ")[1].strip()
        m = self.e.scout_player(p_name)
        self.msg_lbl.configure(text=m, text_color="#a78bfa"); self._refresh()

    def _on_renew(self):
        p_name = self.p_combo.get().split(" | ")[0]
        ok, m = self.e.renew_contract(p_name)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _on_sell(self):
        p_name = self.p_combo.get().split(" | ")[0]
        ok, m = self.e.sell_player(p_name)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _buy_or_loan(self, loan: bool):
        sel = self.buy_c.get()
        if "||" not in sel:
            return
        left_p, sid = sel.split("||", 1)
        p_name = left_p.split(" | ")[1].strip()
        ok, m = self.e.buy_player(sid.strip(), p_name, loan=loan)
        self.msg_lbl.configure(text=m, text_color="#22c55e" if ok else "#f87171"); self._refresh()

    def _on_buy(self):
        self._buy_or_loan(False)

    def _on_loan(self):
        self._buy_or_loan(True)

    def _refresh_market(self):
        items = self.e.list_market_players(self.pos_c.get() or "ALL", 0, self.q_e.get() or "")
        self.mkt_box.delete("1.0", "end")
        vals = []
        for it in items[:100]:
            p, s, fee, loan = it["player"], it["seller"], it["fee"], it["loan"]
            self.mkt_box.insert("end", f"{p['pos']:3s} | OVR {p['ovr']} | {p['name']:22s} | {s['name']:15s} | Bonservis:{fee:,} | Kira:{loan:,} EUR\n")
            vals.append(f"OVR {p['ovr']} | {p['name']} ({s['name']}) | {fee:,} EUR ||{s['id']}")
        self.buy_c.configure(values=vals)
        if vals:
            self.buy_c.set(vals[0])

    def _refresh_match_tab(self):
        sess = self.e.active_match
        club = self.e.get_club()
        p_names = [p["name"] for p in club.get("squad", [])]
        self.sub_out_c.configure(values=p_names)
        self.sub_in_c.configure(values=p_names)
        if p_names:
            if not self.sub_out_c.get():
                self.sub_out_c.set(p_names[0])
            if not self.sub_in_c.get():
                self.sub_in_c.set(p_names[-1])

        self.match_box.delete("1.0", "end")
        if not sess:
            self.lbl_scoreboard.configure(text="Mac bekleniyor - 'Maca Basla' butonuna tiklayin.")
            self.match_box.insert("end", "Haftalik mac gununu baslatmak icin ustteki 'Maca Basla' butonuna tiklayin.\n")
            return

        self.lbl_scoreboard.configure(
            text=f"{sess.minute}' | {sess.home['name']}  {sess.home_goals} - {sess.away_goals}  {sess.away['name']}   (Top: %{sess.home_possession}-%{100-sess.home_possession} | Sut: {sess.home_shots}-{sess.away_shots} | xG: {sess.home_xg}-{sess.away_xg} | Deg: {sess.subs_used}/{sess.max_subs})"
        )
        for ev in sess.events:
            self.match_box.insert("end", ev + "\n")

    def _refresh_club_tab(self):
        c = self.e.get_club()
        lg = self.e.get_league()
        wk_wage = sum(p.get("wage", 25000) for p in c.get("squad", [])) // 4
        wk_inc = int(c.get("reputation", 75) * 26000)
        self.club_box.delete("1.0", "end")
        self.club_box.insert("end", f"=== KULUP, YONETIM & FINANS ({c['name']}) ===\n")
        self.club_box.insert("end", f"Lig: {lg['name']} | Stadyum: {c.get('stadium','-')}\n")
        self.club_box.insert("end", f"Hedef: {c.get('objective','Lig Basarisi')} | Yonetim Guveni: %{c.get('board_confidence',80)}\n")
        self.club_box.insert("end", f"Butce: {c['budget']:,} EUR | Haftalik Gelir: +{wk_inc:,} EUR | Maas Gideri: -{wk_wage:,} EUR\n\n")
        self.club_box.insert("end", "=== SCOUT NOTLARI ===\n")
        for n in self.e.scout_notes[-10:]:
            self.club_box.insert("end", n + "\n")

    def _refresh(self):
        self._reload_clubs()
        c = self.e.get_club()
        lg = self.e.get_league()
        self.tac_combo.set(c.get("tactic", "4-2-3-1 Dengeli"))
        self.prs_combo.set(c.get("pressing", "Orta Blok"))
        self.tmp_combo.set(c.get("tempo", "Dengeli Tempo"))
        self.lbl_b.configure(text=f"Butce: {c['budget']:,} EUR")
        self.lbl_w.configure(text=f"H{self.e.week} | {lg['id'].upper()} | {get_local_pack_info()}")
        xi_count = sum(1 for p in c.get("squad", []) if p.get("xi", True))
        self.lbl_club_meta.configure(text=f"{c['name']} | XI: {xi_count}/11 | Guc: {self.e.club_strength(c)} | Guven: %{c.get('board_confidence',80)}")

        self.sq.delete("1.0", "end")
        p_vals = []
        for p in c.get("squad", []):
            role = "XI " if p.get("xi", True) else "YDK"
            inj = f"SAK({p['injury']}h)" if int(p.get("injury", 0)) > 0 else "OK "
            self.sq.insert(
                "end",
                f"{role} | {p['pos']:3s} | OVR {p['ovr']} | Frm {p.get('form',80)} | Knd {int(p.get('fitness',90))}% | {inj:6s} | {p['name']:20s} | {p.get('contract',2)}y\n",
            )
            p_vals.append(f"{p['name']} | {p['pos']} OVR {p['ovr']}")
        self.p_combo.configure(values=p_vals)
        if p_vals:
            self.p_combo.set(p_vals[0])

        self.inf.delete("1.0", "end")
        self.inf.insert("end", f"=== {lg['name'].upper()} PUAN DURUMU ===\n")
        for i, r in enumerate(self.e.sorted_table(), 1):
            self.inf.insert("end", f"{i:2d}. {r['name']:18s} O:{r['played']:2d} G:{r['w']:2d} B:{r['d']:2d} M:{r['l']:2d} AV:{r['gf']-r['ga']:+3d} P:{r['pts']:2d}\n")
        self.inf.insert("end", "\n=== SON OLAYLAR ===\n")
        for h in self.e.history[-10:]:
            self.inf.insert("end", h + "\n")

        self._refresh_match_tab()
        self._refresh_market()
        self._refresh_club_tab()


if __name__ == "__main__":
    FutbolBabasiApp().mainloop()

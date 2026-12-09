import json
import random
import sys
from pathlib import Path

TACTIC_MODIFIERS = {
    "4-3-3 Hucum": {"atk": 4.5, "def": -2.0, "fit_drain": 7, "poss_bias": 4},
    "4-2-3-1 Hucum": {"atk": 3.5, "def": -0.5, "fit_drain": 6, "poss_bias": 2},
    "4-2-3-1 Dengeli": {"atk": 1.5, "def": 1.5, "fit_drain": 5, "poss_bias": 1},
    "4-4-2 Kontra": {"atk": -1.0, "def": 4.5, "fit_drain": 5, "poss_bias": -4},
    "3-5-2": {"atk": 2.5, "def": 0.5, "fit_drain": 6, "poss_bias": 3},
}

PRESSING_MODS = {
    "Yuksek Pres": {"atk": 2.0, "def": -1.0, "fit_drain": 2, "xg_boost": 0.015},
    "Orta Blok": {"atk": 0.5, "def": 1.0, "fit_drain": 0, "xg_boost": 0.004},
    "Derin Blok": {"atk": -1.5, "def": 3.0, "fit_drain": -1, "xg_boost": -0.008},
}

TEMPO_MODS = {
    "Hizli Tempo": {"atk": 1.5, "fit_drain": 1, "chance_boost": 0.012},
    "Dengeli Tempo": {"atk": 0.5, "fit_drain": 0, "chance_boost": 0.004},
    "Yavas Tempo": {"atk": -0.5, "fit_drain": -1, "chance_boost": -0.005},
}

ACADEMY_NAMES = [
    "Emre Yildirim", "Arda Kaya", "Mert Demir", "Kaan Sahin",
    "Efe Celik", "Burak Arslan", "Cenk Aydin", "Taha Koç",
]


def resolve_path(filename: str) -> Path:
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / filename)
        mp = getattr(sys, "_MEIPASS", None)
        if mp:
            candidates.append(Path(mp) / filename)
    candidates.append(Path.cwd() / filename)
    candidates.append(Path(__file__).resolve().parent / filename)
    for c in candidates:
        if c.exists():
            return c
    return Path(filename)


class LiveMatchSession:
    def __init__(self, engine, home_club: dict, away_club: dict, is_user_match: bool = True):
        self.engine = engine
        self.home = home_club
        self.away = away_club
        self.is_user_match = is_user_match
        self.minute = 0
        self.home_goals = 0
        self.away_goals = 0
        self.home_shots = 0
        self.away_shots = 0
        self.home_xg = 0.0
        self.away_xg = 0.0
        self.home_possession = 50
        self.subs_used = 0
        self.max_subs = 5
        self.finished = False
        self.events: list[str] = [
            f"0' | {self.home['name']} ({self.home.get('stadium', 'Stadyum')}) vs {self.away['name']} - Santra yapildi!"
        ]

    def _active_squad(self, club: dict) -> list[dict]:
        xi = [p for p in club.get("squad", []) if p.get("xi", True) and int(p.get("injury", 0)) <= 0]
        if len(xi) >= 7:
            return xi
        active = [p for p in club.get("squad", []) if int(p.get("injury", 0)) <= 0]
        return active if active else club.get("squad", [])

    def substitute_player(self, club: dict, out_name: str, in_name: str) -> tuple[bool, str]:
        if self.subs_used >= self.max_subs:
            return False, f"Maksimum oyuncu degisikligi ({self.max_subs}) hakki doldu."
        if out_name == in_name:
            return False, "Ayni oyuncuyu secemezsiniz."
        squad = club.get("squad", [])
        p_out = next((p for p in squad if p["name"] == out_name), None)
        p_in = next((p for p in squad if p["name"] == in_name), None)
        if not p_out or not p_in:
            return False, "Oyuncu bulunamadi."
        p_out["xi"] = False
        p_in["xi"] = True
        p_in["fitness"] = min(100, int(p_in.get("fitness", 90)) + 8)
        self.subs_used += 1
        msg = f"{self.minute}' | DEGISIKLIK ({club['name']}): {p_in['name']} oyunda, {p_out['name']} kenarda."
        self.events.append(msg)
        return True, msg

    def step_minutes(self, minutes: int = 10) -> bool:
        if self.finished:
            return False
        target = min(90, self.minute + minutes)
        h_mod = TACTIC_MODIFIERS.get(self.home.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0, "poss_bias": 0})
        a_mod = TACTIC_MODIFIERS.get(self.away.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0, "poss_bias": 0})
        h_pr = PRESSING_MODS.get(self.home.get("pressing", "Orta Blok"), {"atk": 0, "def": 0, "xg_boost": 0})
        a_pr = PRESSING_MODS.get(self.away.get("pressing", "Orta Blok"), {"atk": 0, "def": 0, "xg_boost": 0})
        h_tm = TEMPO_MODS.get(self.home.get("tempo", "Dengeli Tempo"), {"atk": 0, "chance_boost": 0})
        a_tm = TEMPO_MODS.get(self.away.get("tempo", "Dengeli Tempo"), {"atk": 0, "chance_boost": 0})

        h_str = self.engine.club_strength(self.home) + (h_mod["atk"] + h_pr["atk"] + h_tm["atk"]) * 0.45 - (a_mod["def"] + a_pr["def"]) * 0.35
        a_str = self.engine.club_strength(self.away) + (a_mod["atk"] + a_pr["atk"] + a_tm["atk"]) * 0.45 - (h_mod["def"] + h_pr["def"]) * 0.35
        diff = h_str - a_str
        self.home_possession = max(30, min(70, int(50 + diff * 0.75 + h_mod["poss_bias"] - a_mod["poss_bias"])))

        h_attackers = [p for p in self._active_squad(self.home) if p["pos"] in ("ST", "LW", "RW", "CAM", "CM")] or self._active_squad(self.home)
        a_attackers = [p for p in self._active_squad(self.away) if p["pos"] in ("ST", "LW", "RW", "CAM", "CM")] or self._active_squad(self.away)

        for m in range(self.minute + 1, target + 1):
            self.minute = m
            for p in self._active_squad(self.home):
                p["fitness"] = max(45, int(p.get("fitness", 90)) - 0.08)
            for p in self._active_squad(self.away):
                p["fitness"] = max(45, int(p.get("fitness", 90)) - 0.08)

            h_chance = 0.068 + h_tm["chance_boost"] + h_pr["xg_boost"] + max(-0.025, min(0.06, diff * 0.0022))
            a_chance = 0.056 + a_tm["chance_boost"] + a_pr["xg_boost"] + max(-0.025, min(0.05, -diff * 0.0020))

            if random.random() < h_chance:
                self.home_shots += 1
                shot_xg = round(random.uniform(0.06, 0.38), 2)
                self.home_xg = round(self.home_xg + shot_xg, 2)
                shooter = random.choice(h_attackers)
                if random.random() < (0.18 + shot_xg * 0.45):
                    self.home_goals += 1
                    shooter["form"] = min(99, int(shooter.get("form", 80)) + 2)
                    self.events.append(f"{m}' | GOL! {self.home['name']} {self.home_goals}-{self.away_goals} {self.away['name']} -> {shooter['name']} (xG {shot_xg})")
                elif shot_xg >= 0.24:
                    self.events.append(f"{m}' | Net pozisyon! {shooter['name']} ({self.home['name']}) kaleciyi gecemedi.")

            if random.random() < a_chance:
                self.away_shots += 1
                shot_xg = round(random.uniform(0.05, 0.35), 2)
                self.away_xg = round(self.away_xg + shot_xg, 2)
                shooter = random.choice(a_attackers)
                if random.random() < (0.17 + shot_xg * 0.42):
                    self.away_goals += 1
                    shooter["form"] = min(99, int(shooter.get("form", 80)) + 2)
                    self.events.append(f"{m}' | GOL! {self.home['name']} {self.home_goals}-{self.away_goals} {self.away['name']} -> {shooter['name']} (xG {shot_xg})")
                elif shot_xg >= 0.22:
                    self.events.append(f"{m}' | Tehlikeli atak! {shooter['name']} ({self.away['name']}) diregi/kaleyi yokladi.")

            if random.random() < 0.006:
                c_club = random.choice([self.home, self.away])
                c_player = random.choice(self._active_squad(c_club))
                self.events.append(f"{m}' | SARI KART: {c_player['name']} ({c_club['name']})")

        if self.minute >= 90:
            self.finished = True
            self.events.append(f"90' | MAC SONUCU: {self.home['name']} {self.home_goals} - {self.away_goals} {self.away['name']} (xG: {self.home_xg} - {self.away_xg})")
        return True


class FutbolBabasiEngine:
    def __init__(self, path: str = "data_2026_2027.json"):
        base_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
        self.save_path = base_dir / "career_save_2026_27.json"
        if self.save_path.exists():
            raw = json.loads(self.save_path.read_text(encoding="utf-8-sig"))
        else:
            raw = json.loads(resolve_path(path).read_text(encoding="utf-8-sig"))

        self.game_name = raw.get("game_name", "FUTBOL-BABASI")
        self.version = raw.get("version", "2027.2.0")
        self.season = raw.get("season", "2026-2027")
        self.week = int(raw.get("starting_week", 1))
        self.leagues = raw.get("leagues", [])
        self.selected_league_id = raw.get("selected_league_id", self.leagues[0]["id"])
        lg = self.get_league()
        self.selected_club_id = raw.get("selected_club_id", lg["clubs"][0]["id"])
        self.scout_notes: list[str] = raw.get("scout_notes") or ["Gozlemci ekibi 2026-27 transfer listesini izlemeye aldi."]

        self.standings = raw.get("standings") or {
            l["id"]: {c["id"]: {"name": c["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0} for c in l.get("clubs", [])}
            for l in self.leagues
        }
        self.history = raw.get("history") or [f"{self.game_name} ({self.season}) FM-2027 tam kariyer basladi."]
        self.active_match: LiveMatchSession | None = None
        self._pending_week_pairs: list[tuple[str, dict, dict]] = []

    def save_career(self):
        payload = {
            "game_name": self.game_name,
            "version": self.version,
            "season": self.season,
            "starting_week": self.week,
            "selected_league_id": self.selected_league_id,
            "selected_club_id": self.selected_club_id,
            "leagues": self.leagues,
            "standings": self.standings,
            "history": self.history[-200:],
            "scout_notes": self.scout_notes[-50:],
        }
        self.save_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def reset_season(self):
        if self.save_path.exists():
            self.save_path.unlink()
        raw = json.loads(resolve_path("data_2026_2027.json").read_text(encoding="utf-8-sig"))
        self.week = int(raw.get("starting_week", 1))
        self.leagues = raw.get("leagues", [])
        self.selected_league_id = self.leagues[0]["id"]
        self.selected_club_id = self.leagues[0]["clubs"][0]["id"]
        self.standings = {
            l["id"]: {c["id"]: {"name": c["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0} for c in l.get("clubs", [])}
            for l in self.leagues
        }
        self.history = [f"{self.game_name} ({self.season}) yeni sezon basladi."]
        self.scout_notes = ["Yeni sezon icin gozlemci raporu hazirlaniyor."]
        self.active_match = None
        self._pending_week_pairs = []
        self.save_career()

    def get_league(self, lid=None):
        target = lid or self.selected_league_id
        return next((l for l in self.leagues if l["id"] == target), self.leagues[0])

    def set_league(self, lid):
        self.selected_league_id = lid
        lg = self.get_league(lid)
        if lg.get("clubs"):
            self.selected_club_id = lg["clubs"][0]["id"]
        self.save_career()

    def all_clubs(self):
        return [(l, c) for l in self.leagues for c in l.get("clubs", [])]

    def get_club(self, cid=None):
        target = cid or self.selected_club_id
        for _, c in self.all_clubs():
            if c["id"] == target:
                return c
        return self.get_league()["clubs"][0]

    def set_tactics_suite(self, tactic: str, pressing: str, tempo: str):
        club = self.get_club()
        if tactic in TACTIC_MODIFIERS:
            club["tactic"] = tactic
        if pressing in PRESSING_MODS:
            club["pressing"] = pressing
        if tempo in TEMPO_MODS:
            club["tempo"] = tempo
        self.history.append(f"[TAKTIK] {club['name']}: {club['tactic']} | {club.get('pressing','Orta Blok')} | {club.get('tempo','Dengeli Tempo')}")
        self.save_career()

    def toggle_xi(self, player_name: str) -> tuple[bool, str]:
        club = self.get_club()
        p = next((x for x in club.get("squad", []) if x["name"] == player_name), None)
        if not p:
            return False, "Oyuncu bulunamadi."
        current_xi = [x for x in club.get("squad", []) if x.get("xi", True)]
        if p.get("xi", True):
            if len(current_xi) <= 7:
                return False, "Ilk 11'de en az 7 oyuncu kalmali."
            p["xi"] = False
            msg = f"[KADRO] {p['name']} yedek kulubesine cekildi."
        else:
            if len(current_xi) >= 11:
                return False, "Ilk 11 zaten 11 oyuncu. Once birini yedek cekin."
            p["xi"] = True
            msg = f"[KADRO] {p['name']} Ilk 11'e alindi."
        self.history.append(msg)
        self.save_career()
        return True, msg

    def auto_pick_xi(self) -> str:
        club = self.get_club()
        squad = club.get("squad", [])
        ranked = sorted(squad, key=lambda x: (0 if int(x.get("injury", 0)) == 0 else 1, -int(x.get("ovr", 75)), -int(x.get("fitness", 85))))
        xi_names = {p["name"] for p in ranked[:11]}
        for p in squad:
            p["xi"] = p["name"] in xi_names
        msg = f"[KADRO] {club['name']} icin en formda Ilk 11 otomatik secildi."
        self.history.append(msg)
        self.save_career()
        return msg

    def promote_youth_player(self) -> tuple[bool, str]:
        club = self.get_club()
        cost = 1200000
        if club["budget"] < cost:
            return False, f"Altyapi cikisi icin {cost:,} EUR gerekli."
        club["budget"] -= cost
        existing = {p["name"] for p in club.get("squad", [])}
        choices = [n for n in ACADEMY_NAMES if n not in existing]
        name = random.choice(choices) if choices else f"Genc Yetenek #{random.randint(10, 99)}"
        pos = random.choice(["ST", "LW", "RW", "CM", "CAM", "CB", "LB", "RB"])
        ovr = random.randint(73, 79)
        player = {
            "name": name, "pos": pos, "ovr": ovr, "age": random.randint(17, 19),
            "wage": 25000, "value": 4500000, "contract": 4,
            "morale": 88, "fitness": 95, "injury": 0, "form": 80, "xi": False
        }
        club.setdefault("squad", []).append(player)
        msg = f"[ALTYAPI] {name} ({pos}, OVR {ovr}) A takima cikti (-{cost:,} EUR)."
        self.history.append(msg)
        self.save_career()
        return True, msg

    def scout_player(self, player_name: str) -> str:
        for _, cl in self.all_clubs():
            for p in cl.get("squad", []):
                if p["name"] == player_name:
                    note = f"[SCOUT] {p['name']} ({p['pos']}, {cl['name']}) -> OVR {p['ovr']} | Yas {p['age']} | Deger {p.get('value',0):,} EUR | Onay: {'Yildiz Katki' if p['ovr']>=84 else 'Rotasyon/Gelisim'}"
                    self.scout_notes.append(note)
                    self.save_career()
                    return note
        return "Oyuncu bulunamadi."

    def renew_contract(self, player_name: str) -> tuple[bool, str]:
        club = self.get_club()
        p = next((x for x in club.get("squad", []) if x["name"] == player_name), None)
        if not p:
            return False, "Oyuncu bulunamadi."
        bonus = int(p.get("wage", 50000) * 6)
        if club["budget"] < bonus:
            return False, f"Sozlesme imzasi icin {bonus:,} EUR gerekli."
        club["budget"] -= bonus
        p["contract"] = int(p.get("contract", 2)) + 2
        p["wage"] = int(p.get("wage", 50000) * 1.12)
        p["morale"] = min(100, int(p.get("morale", 80)) + 8)
        msg = f"[SOZLESME] {p['name']} +2 yil imzaladi (-{bonus:,} EUR)."
        self.history.append(msg)
        self.save_career()
        return True, msg

    def train_squad(self) -> str:
        club = self.get_club()
        cost = 400000
        if club["budget"] < cost:
            return f"Antrenman icin {cost:,} EUR gerekli."
        club["budget"] -= cost
        for p in club.get("squad", []):
            p["fitness"] = min(100, int(p.get("fitness", 90)) + 8)
            p["morale"] = min(100, int(p.get("morale", 80)) + 4)
            p["form"] = min(99, int(p.get("form", 80)) + 2)
            if random.random() < 0.15 and p["ovr"] < 95:
                p["ovr"] += 1
        msg = f"[ANTRENMAN] {club['name']} yogun idman tamamladi (-{cost:,} EUR)."
        self.history.append(msg)
        self.save_career()
        return msg

    def club_strength(self, club: dict) -> float:
        xi = [p for p in club.get("squad", []) if p.get("xi", True) and int(p.get("injury", 0)) <= 0]
        squad = xi if len(xi) >= 7 else ([p for p in club.get("squad", []) if int(p.get("injury", 0)) <= 0] or club.get("squad", []))
        if not squad:
            return float(club.get("reputation", 75))
        eff = []
        for p in squad:
            fit_m = 0.75 + (int(p.get("fitness", 90)) / 100.0) * 0.25
            mor_m = 0.85 + (int(p.get("morale", 80)) / 100.0) * 0.15
            form_m = 0.90 + (int(p.get("form", 80)) / 100.0) * 0.10
            eff.append(p["ovr"] * fit_m * mor_m * form_m)
        tmod = TACTIC_MODIFIERS.get(club.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0})
        pmod = PRESSING_MODS.get(club.get("pressing", "Orta Blok"), {"atk": 0, "def": 0})
        return round((sum(eff) / len(eff)) * 0.72 + club.get("reputation", 75) * 0.28 + (tmod["atk"] + tmod["def"] + pmod["atk"] + pmod["def"]) * 0.35, 2)

    def transfer_fee(self, player: dict) -> int:
        return max(1000000, int(player.get("value", 4000000) * 0.30))

    def loan_fee(self, player: dict) -> int:
        return max(350000, int(player.get("value", 4000000) * 0.08))

    def list_market_players(self, pos="ALL", min_ovr=0, q=""):
        ql = q.strip().lower()
        out = []
        for lg, club in self.all_clubs():
            if club["id"] == self.selected_club_id:
                continue
            for p in club.get("squad", []):
                if pos != "ALL" and p["pos"] != pos:
                    continue
                if p["ovr"] < min_ovr:
                    continue
                if ql and ql not in p["name"].lower() and ql not in club["name"].lower():
                    continue
                out.append({"player": p, "seller": club, "league": lg, "fee": self.transfer_fee(p), "loan": self.loan_fee(p)})
        out.sort(key=lambda x: (-x["player"]["ovr"], x["fee"]))
        return out

    def buy_player(self, seller_id: str, player_name: str, loan: bool = False):
        buyer = self.get_club()
        seller = self.get_club(seller_id)
        p = next((x for x in seller.get("squad", []) if x["name"] == player_name), None)
        if not p:
            return False, "Oyuncu bulunamadi."
        fee = self.loan_fee(p) if loan else self.transfer_fee(p)
        if buyer["budget"] < fee:
            return False, f"Butce yetersiz ({fee:,} EUR gerekli)."
        buyer["budget"] -= fee
        seller["budget"] += fee
        seller["squad"].remove(p)
        p["morale"] = 88
        p["form"] = 84
        p["xi"] = False
        if loan:
            p["contract"] = 1
        buyer["squad"].append(p)
        tag = "KIRALIK" if loan else "TRANSFER"
        msg = f"[{tag}] {p['name']} ({p['pos']}, OVR {p['ovr']}) -> {buyer['name']} ({fee:,} EUR)"
        self.history.append(msg)
        self.save_career()
        return True, msg

    def sell_player(self, player_name: str):
        club = self.get_club()
        if len(club.get("squad", [])) <= 3:
            return False, "Kadroda en az 3 oyuncu kalmali."
        p = next((x for x in club.get("squad", []) if x["name"] == player_name), None)
        if not p:
            return False, "Oyuncu bulunamadi."
        price = max(500000, int(p.get("value", 3000000) * 0.25))
        club["squad"].remove(p)
        club["budget"] += price
        msg = f"[SATIS] {p['name']} -> {price:,} EUR karsiliginda satildi."
        self.history.append(msg)
        self.save_career()
        return True, msg

    def start_week_matchday(self) -> LiveMatchSession | None:
        if self.active_match and not self.active_match.finished:
            return self.active_match
        self._pending_week_pairs = []
        user_pair = None
        for lg in self.leagues:
            pool = lg.get("clubs", [])[:]
            random.shuffle(pool)
            for i in range(0, len(pool) - 1, 2):
                h, a = pool[i], pool[i + 1]
                if h["id"] == self.selected_club_id or a["id"] == self.selected_club_id:
                    user_pair = (lg["id"], h, a)
                else:
                    self._pending_week_pairs.append((lg["id"], h, a))
        if user_pair:
            _, h, a = user_pair
            self.active_match = LiveMatchSession(self, h, a, is_user_match=True)
            return self.active_match
        self.simulate_week()
        return None

    def _record_result(self, lid: str, h: dict, a: dict, hg: int, ag: int):
        lg_st = self.standings.setdefault(lid, {})
        hs = lg_st.setdefault(h["id"], {"name": h["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0})
        as_ = lg_st.setdefault(a["id"], {"name": a["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0})
        hs["played"] += 1; as_["played"] += 1
        hs["gf"] += hg; hs["ga"] += ag; as_["gf"] += ag; as_["ga"] += hg
        if hg > ag:
            hs["w"] += 1; hs["pts"] += 3; as_["l"] += 1
        elif ag > hg:
            as_["w"] += 1; as_["pts"] += 3; hs_["l"] += 1
        else:
            hs["d"] += 1; as_["d"] += 1; hs["pts"] += 1; as_["pts"] += 1

        if h["id"] == self.selected_club_id or a["id"] == self.selected_club_id:
            u_club = self.get_club()
            won = (h["id"] == u_club["id"] and hg > ag) or (a["id"] == u_club["id"] and ag > hg)
            draw = hg == ag
            delta = 3 if won else (0 if draw else -4)
            u_club["board_confidence"] = max(20, min(100, int(u_club.get("board_confidence", 80)) + delta))

        line = f"[{lid.upper()} H{self.week}] {h['name']} {hg} - {ag} {a['name']}"
        if lid == self.selected_league_id or h["id"] == self.selected_club_id or a["id"] == self.selected_club_id:
            self.history.append(line)

    def finalize_week_after_match(self):
        if self.active_match and self.active_match.finished:
            lg_obj = self.find_club_league(self.active_match.home["id"])
            lid = lg_obj["id"] if lg_obj else self.selected_league_id
            self._record_result(lid, self.active_match.home, self.active_match.away, self.active_match.home_goals, self.active_match.away_goals)

        for lid, h, a in self._pending_week_pairs:
            h_pow = self.club_strength(h) + random.uniform(-5, 7)
            a_pow = self.club_strength(a) + random.uniform(-6, 6)
            hg = max(0, int(round((h_pow - a_pow + 9) / 8 + random.uniform(-0.7, 1.3))))
            ag = max(0, int(round((a_pow - h_pow + 8) / 8 + random.uniform(-0.7, 1.2))))
            self._record_result(lid, h, a, hg, ag)

        self._end_of_week_updates()
        self.active_match = None
        self._pending_week_pairs = []

    def find_club_league(self, cid: str):
        for l, c in self.all_clubs():
            if c["id"] == cid:
                return l
        return None

    def _end_of_week_updates(self):
        for _, c in self.all_clubs():
            tmod = TACTIC_MODIFIERS.get(c.get("tactic", "4-2-3-1 Dengeli"), {"fit_drain": 5})
            pmod = PRESSING_MODS.get(c.get("pressing", "Orta Blok"), {"fit_drain": 0})
            tmods = TEMPO_MODS.get(c.get("tempo", "Dengeli Tempo"), {"fit_drain": 0})
            drain = max(2, tmod["fit_drain"] + pmod["fit_drain"] + tmods["fit_drain"])
            wage = sum(p.get("wage", 25000) for p in c.get("squad", [])) // 4
            income = int(c.get("reputation", 75) * 26000)
            c["budget"] += income - wage
            for p in c.get("squad", []):
                if int(p.get("injury", 0)) > 0:
                    p["injury"] = max(0, int(p["injury"]) - 1)
                else:
                    p["fitness"] = max(55, int(p.get("fitness", 90)) - drain)
                if random.random() < 0.025:
                    p["injury"] = random.randint(1, 3)
                    if c["id"] == self.selected_club_id:
                        self.history.append(f"[SAKATLIK] {p['name']} {p['injury']} hafta sakatlandi.")
        self.week += 1
        self.save_career()

    def simulate_week(self):
        for lg in self.leagues:
            pool = lg.get("clubs", [])[:]
            random.shuffle(pool)
            for i in range(0, len(pool) - 1, 2):
                h, a = pool[i], pool[i + 1]
                h_pow = self.club_strength(h) + random.uniform(-5, 7)
                a_pow = self.club_strength(a) + random.uniform(-6, 6)
                hg = max(0, int(round((h_pow - a_pow + 9) / 8 + random.uniform(-0.7, 1.3))))
                ag = max(0, int(round((a_pow - h_pow + 8) / 8 + random.uniform(-0.7, 1.2))))
                self._record_result(lg["id"], h, a, hg, ag)
        self._end_of_week_updates()

    def sorted_table(self, lid=None):
        rows = list(self.standings.get(lid or self.selected_league_id, {}).values())
        return sorted(rows, key=lambda x: (x["pts"], x["gf"] - x["ga"], x["gf"]), reverse=True)

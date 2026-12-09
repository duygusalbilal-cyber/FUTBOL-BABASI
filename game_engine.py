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
        self.home_possession = 50
        self.subs_used = 0
        self.max_subs = 5
        self.finished = False
        self.events: list[str] = [
            f"0' | {self.home['name']} ({self.home.get('stadium', 'Stadyum')}) vs {self.away['name']} - Santra yapildi!"
        ]

    def _active_squad(self, club: dict) -> list[dict]:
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
        idx_out = squad.index(p_out)
        idx_in = squad.index(p_in)
        squad[idx_out], squad[idx_in] = p_in, p_out
        p_in["fitness"] = min(100, int(p_in.get("fitness", 90)) + 8)
        self.subs_used += 1
        msg = f"{self.minute}' | DEGISIKLIK ({club['name']}): {p_in['name']} girdi, {p_out['name']} cikti."
        self.events.append(msg)
        return True, msg

    def step_minutes(self, minutes: int = 10) -> bool:
        if self.finished:
            return False
        target = min(90, self.minute + minutes)
        h_mod = TACTIC_MODIFIERS.get(self.home.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0, "poss_bias": 0})
        a_mod = TACTIC_MODIFIERS.get(self.away.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0, "poss_bias": 0})

        h_str = self.engine.club_strength(self.home) + h_mod["atk"] * 0.5 - a_mod["def"] * 0.35
        a_str = self.engine.club_strength(self.away) + a_mod["atk"] * 0.5 - h_mod["def"] * 0.35
        diff = h_str - a_str
        self.home_possession = max(32, min(68, int(50 + diff * 0.75 + h_mod["poss_bias"] - a_mod["poss_bias"])))

        h_attackers = [p for p in self._active_squad(self.home) if p["pos"] in ("ST", "LW", "RW", "CAM", "CM")] or self._active_squad(self.home)
        a_attackers = [p for p in self._active_squad(self.away) if p["pos"] in ("ST", "LW", "RW", "CAM", "CM")] or self._active_squad(self.away)

        for m in range(self.minute + 1, target + 1):
            self.minute = m
            for p in self._active_squad(self.home):
                p["fitness"] = max(48, int(p.get("fitness", 90)) - 0.08)
            for p in self._active_squad(self.away):
                p["fitness"] = max(48, int(p.get("fitness", 90)) - 0.08)

            h_chance = 0.065 + max(-0.025, min(0.055, diff * 0.0022))
            a_chance = 0.055 + max(-0.025, min(0.050, -diff * 0.0020))

            if random.random() < h_chance:
                self.home_shots += 1
                shooter = random.choice(h_attackers)
                if random.random() < 0.24:
                    self.home_goals += 1
                    shooter["form"] = min(99, int(shooter.get("form", 80)) + 2)
                    self.events.append(f"{m}' | GOL! {self.home['name']} {self.home_goals}-{self.away_goals} {self.away['name']} -> {shooter['name']}!")
                else:
                    if random.random() < 0.28:
                        self.events.append(f"{m}' | Tehlikeli sut! {shooter['name']} ({self.home['name']}) kaleyi yokladi.")

            if random.random() < a_chance:
                self.away_shots += 1
                shooter = random.choice(a_attackers)
                if random.random() < 0.22:
                    self.away_goals += 1
                    shooter["form"] = min(99, int(shooter.get("form", 80)) + 2)
                    self.events.append(f"{m}' | GOL! {self.home['name']} {self.home_goals}-{self.away_goals} {self.away['name']} -> {shooter['name']}!")
                else:
                    if random.random() < 0.25:
                        self.events.append(f"{m}' | Kontra atak! {shooter['name']} ({self.away['name']}) sansini denedi.")

            if random.random() < 0.006:
                card_club = random.choice([self.home, self.away])
                card_player = random.choice(self._active_squad(card_club))
                self.events.append(f"{m}' | SARI KART: {card_player['name']} ({card_club['name']})")

        if self.minute >= 90:
            self.finished = True
            self.events.append(f"90' | MAC SONUCU: {self.home['name']} {self.home_goals} - {self.away_goals} {self.away['name']}")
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
        self.version = raw.get("version", "2026.27.3")
        self.season = raw.get("season", "2026-2027")
        self.week = int(raw.get("starting_week", 1))
        self.leagues = raw.get("leagues", [])
        self.selected_league_id = raw.get("selected_league_id", self.leagues[0]["id"])
        lg = self.get_league()
        self.selected_club_id = raw.get("selected_club_id", lg["clubs"][0]["id"])

        self.standings = raw.get("standings") or {
            l["id"]: {c["id"]: {"name": c["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0} for c in l.get("clubs", [])}
            for l in self.leagues
        }
        self.history = raw.get("history") or [f"{self.game_name} ({self.season}) FM-2027 tarzi kariyer basladi."]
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
        }
        self.save_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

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

    def set_tactic(self, tactic_name: str):
        club = self.get_club()
        if tactic_name in TACTIC_MODIFIERS:
            club["tactic"] = tactic_name
            self.history.append(f"[TAKTIK] {club['name']} -> {tactic_name}")
            self.save_career()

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
        squad = [p for p in club.get("squad", []) if int(p.get("injury", 0)) <= 0] or club.get("squad", [])
        if not squad:
            return float(club.get("reputation", 75))
        eff = []
        for p in squad:
            fit_m = 0.75 + (int(p.get("fitness", 90)) / 100.0) * 0.25
            mor_m = 0.85 + (int(p.get("morale", 80)) / 100.0) * 0.15
            form_m = 0.90 + (int(p.get("form", 80)) / 100.0) * 0.10
            eff.append(p["ovr"] * fit_m * mor_m * form_m)
        tmod = TACTIC_MODIFIERS.get(club.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0})
        return round((sum(eff) / len(eff)) * 0.72 + club.get("reputation", 75) * 0.28 + (tmod["atk"] + tmod["def"]) * 0.45, 2)

    def transfer_fee(self, player: dict) -> int:
        return max(1000000, int(player.get("value", 4000000) * 0.30))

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
                out.append({"player": p, "seller": club, "league": lg, "fee": self.transfer_fee(p)})
        out.sort(key=lambda x: (-x["player"]["ovr"], x["fee"]))
        return out

    def buy_player(self, seller_id: str, player_name: str):
        buyer = self.get_club()
        seller = self.get_club(seller_id)
        p = next((x for x in seller.get("squad", []) if x["name"] == player_name), None)
        if not p:
            return False, "Oyuncu bulunamadi."
        fee = self.transfer_fee(p)
        if buyer["budget"] < fee:
            return False, f"Butce yetersiz ({fee:,} EUR gerekli)."
        buyer["budget"] -= fee
        seller["budget"] += fee
        seller["squad"].remove(p)
        p["morale"] = 88
        p["form"] = 84
        buyer["squad"].append(p)
        msg = f"[TRANSFER] {p['name']} ({p['pos']}, OVR {p['ovr']}) -> {buyer['name']} ({fee:,} EUR)"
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
        line = f"[{lid.upper()} H{self.week}] {h['name']} {hg} - {ag} {a['name']}"
        if lid == self.selected_league_id:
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
            wage = sum(p.get("wage", 25000) for p in c.get("squad", [])) // 4
            income = int(c.get("reputation", 75) * 25000)
            c["budget"] += income - wage
            for p in c.get("squad", []):
                if int(p.get("injury", 0)) > 0:
                    p["injury"] = max(0, int(p["injury"]) - 1)
                else:
                    p["fitness"] = max(55, int(p.get("fitness", 90)) - tmod["fit_drain"])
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

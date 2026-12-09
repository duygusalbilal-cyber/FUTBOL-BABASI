import json, random, sys
from pathlib import Path

TACTIC_MODIFIERS = {
    "4-3-3 Hucum": {"atk": 4.0, "def": -2.0, "fit_drain": 7},
    "4-2-3-1 Dengeli": {"atk": 1.5, "def": 1.5, "fit_drain": 5},
    "4-4-2 Kontra": {"atk": -1.0, "def": 4.0, "fit_drain": 5},
    "3-5-2": {"atk": 2.5, "def": 0.5, "fit_drain": 6},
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

class FutbolBabasiEngine:
    def __init__(self, path: str = "data_2026_2027.json"):
        self.save_path = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent) / "career_save_2026_27.json"
        if self.save_path.exists():
            raw = json.loads(self.save_path.read_text(encoding="utf-8-sig"))
            self.loaded_save = True
        else:
            raw = json.loads(resolve_path(path).read_text(encoding="utf-8-sig"))
            self.loaded_save = False

        self.game_name = raw.get("game_name", "FUTBOL-BABASI")
        self.version = raw.get("version", "2026.27.2")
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
        self.history = raw.get("history") or [f"{self.game_name} ({self.season}) kariyeri basladi."]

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
            "history": self.history[-150:],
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
            self.history.append(f"[TAKTIK] {club['name']} dizilisini '{tactic_name}' olarak guncelledi.")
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
        msg = f"[SOZLESME] {p['name']} sozlesmesini +2 yil uzatti (Imza: {bonus:,} EUR)."
        self.history.append(msg)
        self.save_career()
        return True, msg

    def train_squad(self) -> str:
        club = self.get_club()
        cost = 350000
        if club["budget"] < cost:
            return f"Antrenman kampi icin {cost:,} EUR butce gerekli."
        club["budget"] -= cost
        for p in club.get("squad", []):
            p["fitness"] = min(100, int(p.get("fitness", 90)) + 7)
            p["morale"] = min(100, int(p.get("morale", 80)) + 3)
            if random.random() < 0.12 and p["ovr"] < 94:
                p["ovr"] += 1
        msg = f"[ANTRENMAN] {club['name']} takimi kondisyon ve moral depoladi (-{cost:,} EUR)."
        self.history.append(msg)
        self.save_career()
        return msg

    def club_strength(self, club: dict) -> float:
        squad = [p for p in club.get("squad", []) if int(p.get("injury", 0)) <= 0] or club.get("squad", [])
        if not squad:
            return float(club.get("reputation", 75))
        eff_scores = []
        for p in squad:
            fit_mult = 0.75 + (int(p.get("fitness", 90)) / 100.0) * 0.25
            mor_mult = 0.85 + (int(p.get("morale", 80)) / 100.0) * 0.15
            eff_scores.append(p["ovr"] * fit_mult * mor_mult)
        tmod = TACTIC_MODIFIERS.get(club.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0})
        return round((sum(eff_scores) / len(eff_scores)) * 0.75 + club.get("reputation", 75) * 0.25 + (tmod["atk"] + tmod["def"]) * 0.4, 2)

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
        p["morale"] = 86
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

    def simulate_week(self):
        for lg in self.leagues:
            clubs = lg.get("clubs", [])
            pool = clubs[:]
            random.shuffle(pool)
            lg_st = self.standings.setdefault(lg["id"], {})
            for i in range(0, len(pool) - 1, 2):
                h, a = pool[i], pool[i + 1]
                h_t = TACTIC_MODIFIERS.get(h.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0})
                a_t = TACTIC_MODIFIERS.get(a.get("tactic", "4-2-3-1 Dengeli"), {"atk": 0, "def": 0})
                h_pow = self.club_strength(h) + h_t["atk"] * 0.45 - a_t["def"] * 0.35 + random.uniform(-5, 7)
                a_pow = self.club_strength(a) + a_t["atk"] * 0.45 - h_t["def"] * 0.35 + random.uniform(-6, 6)
                hg = max(0, int(round((h_pow - a_pow + 9) / 8 + random.uniform(-0.7, 1.3))))
                ag = max(0, int(round((a_pow - h_pow + 8) / 8 + random.uniform(-0.7, 1.2))))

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

                scorers = [p["name"] for p in h.get("squad", []) if p["pos"] in ("ST", "LW", "RW", "CAM", "CM")]
                line = f"[{lg['id'].upper()} H{self.week}] {h['name']} {hg} - {ag} {a['name']}"
                if hg > 0 and scorers:
                    line += f" (Gol: {random.choice(scorers)})"
                if lg["id"] == self.selected_league_id:
                    self.history.append(line)

        for _, c in self.all_clubs():
            tmod = TACTIC_MODIFIERS.get(c.get("tactic", "4-2-3-1 Dengeli"), {"fit_drain": 5})
            wage = sum(p.get("wage", 25000) for p in c.get("squad", [])) // 4
            income = int(c.get("reputation", 75) * 24000)
            c["budget"] += income - wage
            for p in c.get("squad", []):
                if int(p.get("injury", 0)) > 0:
                    p["injury"] = max(0, int(p["injury"]) - 1)
                else:
                    p["fitness"] = max(55, int(p.get("fitness", 90)) - tmod["fit_drain"])
                if random.random() < 0.03:
                    p["injury"] = random.randint(1, 3)
                    if c["id"] == self.selected_club_id:
                        self.history.append(f"[SAKATLIK] {p['name']} {p['injury']} hafta sakatlandi.")

        self.week += 1
        self.save_career()

    def sorted_table(self, lid=None):
        rows = list(self.standings.get(lid or self.selected_league_id, {}).values())
        return sorted(rows, key=lambda x: (x["pts"], x["gf"] - x["ga"], x["gf"]), reverse=True)

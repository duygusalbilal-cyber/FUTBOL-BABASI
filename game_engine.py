import json, random, sys
from pathlib import Path

def resolve_data_file(filename: str) -> Path:
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / filename)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass) / filename)
    candidates.append(Path.cwd() / filename)
    candidates.append(Path(__file__).resolve().parent / filename)
    for cand in candidates:
        if cand.exists():
            return cand
    return Path(filename)

class FutbolBabasiEngine:
    def __init__(self, path="data_2026_2027.json"):
        data_file = resolve_data_file(path)
        raw = json.loads(data_file.read_text(encoding="utf-8"))
        self.game_name = raw["game_name"]
        self.season = raw["season"]
        self.week = raw["starting_week"]
        self.clubs = raw["clubs"]
        self.selected_club_id = self.clubs[0]["id"]
        self.standings = {
            c["id"]: {"name": c["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0}
            for c in self.clubs
        }
        self.history = [f"{self.game_name} ({self.season}) basladi."]

    def get_club(self, cid=None):
        target = cid or self.selected_club_id
        return next((c for c in self.clubs if c["id"] == target), self.clubs[0])

    def strength(self, c):
        return (sum(p["ovr"] for p in c["squad"]) / max(1, len(c["squad"]))) * 0.75 + c["reputation"] * 0.25

    def simulate_week(self):
        pool = self.clubs[:]
        random.shuffle(pool)
        for i in range(0, len(pool) - 1, 2):
            h, a = pool[i], pool[i + 1]
            hg = max(0, int(round((self.strength(h) - self.strength(a) + 9) / 8 + random.uniform(-0.8, 1.3))))
            ag = max(0, int(round((self.strength(a) - self.strength(h) + 8) / 8 + random.uniform(-0.8, 1.2))))
            hs, as_ = self.standings[h["id"]], self.standings[a["id"]]
            hs["played"] += 1; as_["played"] += 1
            hs["gf"] += hg; hs["ga"] += ag; as_["gf"] += ag; as_["ga"] += hg
            if hg > ag: hs["w"] += 1; hs["pts"] += 3; as_["l"] += 1
            elif ag > hg: as_["w"] += 1; as_["pts"] += 3; hs["l"] += 1
            else: hs["d"] += 1; as_["d"] += 1; hs["pts"] += 1; as_["pts"] += 1
            self.history.append(f"H{self.week}: {h['name']} {hg}-{ag} {a['name']}")
        for c in self.clubs:
            c["budget"] += int(c["reputation"] * 18000) - sum(p["wage"] for p in c["squad"]) // 4
        self.week += 1

    def sorted_table(self):
        return sorted(self.standings.values(), key=lambda x: (x["pts"], x["gf"] - x["ga"], x["gf"]), reverse=True)

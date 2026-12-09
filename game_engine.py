import json
import random
from pathlib import Path
from auto_updater import check_and_apply_updates, ensure_local_data_file


class FutbolBabasiEngine:
    def __init__(self, path: str = "data_2026_2027.json", auto_update: bool = True):
        self.filename = path
        self.data_path = ensure_local_data_file(path)
        self.update_status = "Baslatiliyor..."

        raw = None
        if auto_update:
            updated, status_msg, remote_raw = check_and_apply_updates(filename=path)
            self.update_status = status_msg
            if remote_raw is not None and updated:
                raw = remote_raw

        if raw is None:
            raw = json.loads(self.data_path.read_text(encoding="utf-8-sig"))

        self.game_name = raw.get("game_name", "FUTBOL-BABASI")
        self.version = raw.get("version", "2026.27.1")
        self.season = raw.get("season", "2026-2027")
        self.week = int(raw.get("starting_week", 1))
        self.leagues = raw.get("leagues", [])

        self.selected_league_id = self.leagues[0]["id"] if self.leagues else "tsl"
        first_league = self.get_league()
        self.selected_club_id = first_league["clubs"][0]["id"] if first_league and first_league.get("clubs") else ""

        self.standings: dict[str, dict[str, dict]] = {}
        for lg in self.leagues:
            self.standings[lg["id"]] = {
                c["id"]: {"name": c["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0}
                for c in lg.get("clubs", [])
            }

        self.history: list[str] = [f"{self.game_name} ({self.season} | v{self.version}) - {self.update_status}"]

    def save_data(self):
        payload = {
            "game_name": self.game_name,
            "version": self.version,
            "season": self.season,
            "starting_week": self.week,
            "leagues": self.leagues,
        }
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        self.data_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8-sig")

    def run_auto_update(self) -> str:
        updated, msg, remote_raw = check_and_apply_updates(current_version=self.version, filename=self.filename)
        self.update_status = msg
        if updated and remote_raw is not None:
            self.version = str(remote_raw.get("version", self.version))
            self.season = str(remote_raw.get("season", self.season))
            self.leagues = remote_raw.get("leagues", self.leagues)
            for lg in self.leagues:
                self.standings.setdefault(lg["id"], {})
                for c in lg.get("clubs", []):
                    self.standings[lg["id"]].setdefault(
                        c["id"],
                        {"name": c["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0},
                    )
        self.history.append(f"[GUNCELLENME] {msg}")
        return msg

    def get_league(self, league_id: str | None = None) -> dict:
        lid = league_id or self.selected_league_id
        for lg in self.leagues:
            if lg["id"] == lid:
                return lg
        return self.leagues[0]

    def set_league(self, league_id: str):
        lg = self.get_league(league_id)
        self.selected_league_id = lg["id"]
        if lg.get("clubs"):
            self.selected_club_id = lg["clubs"][0]["id"]

    def all_clubs(self) -> list[tuple[dict, dict]]:
        result = []
        for lg in self.leagues:
            for c in lg.get("clubs", []):
                result.append((lg, c))
        return result

    def get_club(self, club_id: str | None = None) -> dict:
        cid = club_id or self.selected_club_id
        for _, c in self.all_clubs():
            if c["id"] == cid:
                return c
        lg = self.get_league()
        return lg["clubs"][0]

    def find_club_league(self, club_id: str) -> dict | None:
        for lg, c in self.all_clubs():
            if c["id"] == club_id:
                return lg
        return None

    def club_strength(self, club: dict) -> float:
        squad = club.get("squad", [])
        if not squad:
            return float(club.get("reputation", 75))
        avg_ovr = sum(p["ovr"] for p in squad) / len(squad)
        return round(avg_ovr * 0.75 + club.get("reputation", 75) * 0.25, 2)

    def transfer_fee(self, player: dict) -> int:
        return max(1000000, int(player.get("value", 4000000) * 0.30))

    def list_market_players(self, pos_filter: str = "ALL", min_ovr: int = 0, search_query: str = "") -> list[dict]:
        buyer_id = self.selected_club_id
        q = search_query.strip().lower()
        market = []
        for lg, club in self.all_clubs():
            if club["id"] == buyer_id:
                continue
            for p in club.get("squad", []):
                if pos_filter != "ALL" and p["pos"] != pos_filter:
                    continue
                if p["ovr"] < min_ovr:
                    continue
                if q and q not in p["name"].lower() and q not in club["name"].lower() and q not in lg["name"].lower():
                    continue
                fee = self.transfer_fee(p)
                market.append({
                    "player": p,
                    "seller": club,
                    "league": lg,
                    "fee": fee,
                })
        market.sort(key=lambda item: (-item["player"]["ovr"], item["fee"]))
        return market

    def buy_player(self, seller_id: str, player_name: str) -> tuple[bool, str]:
        buyer = self.get_club(self.selected_club_id)
        if buyer["id"] == seller_id:
            return False, "Kendi oyuncunuzu tekrar satin alamazsiniz."
        seller = self.get_club(seller_id)
        player = next((p for p in seller.get("squad", []) if p["name"] == player_name), None)
        if not player:
            return False, "Oyuncu bulunamadi."

        fee = self.transfer_fee(player)
        weekly_wage = int(player.get("wage", 30000))
        if buyer["budget"] < fee:
            return False, f"Bonservis icin butce yetersiz ({fee:,} EUR gerekli)."
        if buyer["budget"] < fee + weekly_wage * 4:
            return False, f"4 haftalik maas + bonservis icin en az {fee + weekly_wage * 4:,} EUR gerekli."

        buyer["budget"] -= fee
        seller["budget"] += fee
        seller["squad"].remove(player)
        buyer["squad"].append(player)
        self.save_data()

        msg = f"[TRANSFER] {player['name']} ({player['pos']}, OVR {player['ovr']}) -> {buyer['name']} | {seller['name']}'den {fee:,} EUR"
        self.history.append(msg)
        return True, msg

    def sell_player(self, player_name: str) -> tuple[bool, str]:
        club = self.get_club(self.selected_club_id)
        squad = club.get("squad", [])
        if len(squad) <= 3:
            return False, "Kadroda en az 3 oyuncu kalmali."
        player = next((p for p in squad if p["name"] == player_name), None)
        if not player:
            return False, "Oyuncu kadroda bulunamadi."

        sale_price = max(500000, int(player.get("value", 3000000) * 0.25))
        squad.remove(player)
        club["budget"] += sale_price
        self.save_data()

        msg = f"[SATIS] {player['name']} ({club['name']}) serbest/havuz takimina {sale_price:,} EUR karsiliginda satildi."
        self.history.append(msg)
        return True, msg

    def _ai_transfer_tick(self):
        all_c = self.all_clubs()
        if len(all_c) < 2:
            return
        for _ in range(2):
            _, buyer = random.choice(all_c)
            _, seller = random.choice(all_c)
            if buyer["id"] == seller["id"] or buyer["id"] == self.selected_club_id:
                continue
            if len(seller.get("squad", [])) <= 3:
                continue
            cand = random.choice(seller["squad"])
            fee = self.transfer_fee(cand)
            if buyer["budget"] >= fee + 5000000 and cand["ovr"] >= 78:
                buyer["budget"] -= fee
                seller["budget"] += fee
                seller["squad"].remove(cand)
                buyer["squad"].append(cand)
                self.history.append(f"[AI TRANSFER] {cand['name']} -> {buyer['name']} ({seller['name']}, {fee:,} EUR)")
                break

    def simulate_week(self) -> list[str]:
        week_logs: list[str] = []

        for lg in self.leagues:
            clubs = lg.get("clubs", [])
            pool = clubs[:]
            random.shuffle(pool)
            lg_table = self.standings.setdefault(lg["id"], {})
            for i in range(0, len(pool) - 1, 2):
                h, a = pool[i], pool[i + 1]
                hg = max(0, int(round((self.club_strength(h) - self.club_strength(a) + 9) / 8 + random.uniform(-0.8, 1.3))))
                ag = max(0, int(round((self.club_strength(a) - self.club_strength(h) + 8) / 8 + random.uniform(-0.8, 1.2))))

                hs = lg_table.setdefault(h["id"], {"name": h["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0})
                as_ = lg_table.setdefault(a["id"], {"name": a["name"], "played": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0})
                hs["played"] += 1
                as_["played"] += 1
                hs["gf"] += hg
                hs["ga"] += ag
                as_["gf"] += ag
                as_["ga"] += hg

                if hg > ag:
                    hs["w"] += 1
                    hs["pts"] += 3
                    as_["l"] += 1
                elif ag > hg:
                    as_["w"] += 1
                    as_["pts"] += 3
                    hs["l"] += 1
                else:
                    hs["d"] += 1
                    as_["d"] += 1
                    hs["pts"] += 1
                    as_["pts"] += 1

                line = f"[{lg['id'].upper()} H{self.week}] {h['name']} {hg} - {a['name']} {ag}"
                week_logs.append(line)
                if lg["id"] == self.selected_league_id:
                    self.history.append(line)

        for _, c in self.all_clubs():
            weekly_wage = sum(p.get("wage", 25000) for p in c.get("squad", [])) // 4
            matchday_income = int(c.get("reputation", 75) * 22000)
            c["budget"] += matchday_income - weekly_wage

        self._ai_transfer_tick()
        self.week += 1
        self.save_data()
        return week_logs

    def sorted_table(self, league_id: str | None = None) -> list[dict]:
        lid = league_id or self.selected_league_id
        rows = list(self.standings.get(lid, {}).values())
        return sorted(rows, key=lambda x: (x["pts"], x["gf"] - x["ga"], x["gf"]), reverse=True)


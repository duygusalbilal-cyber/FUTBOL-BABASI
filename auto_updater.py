import json
import sys
import urllib.request
from pathlib import Path

REMOTE_DATA_URLS = [
    "https://raw.githubusercontent.com/duygusalbilal-cyber/FUTBOL-BABASI/main/data_2026_2027.json",
]


def resolve_path(filename: str) -> Path:
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / filename)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass) / filename)
    candidates.append(Path.cwd() / filename)
    candidates.append(Path(__file__).resolve().parent / filename)
    for item in candidates:
        if item.exists():
            return item
    return Path(filename)


def get_writable_data_path(filename: str = "data_2026_2027.json") -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / filename
    return Path(__file__).resolve().parent / filename


def ensure_local_data_file(filename: str = "data_2026_2027.json") -> Path:
    target = get_writable_data_path(filename)
    if target.exists():
        return target
    source = resolve_path(filename)
    if source.exists() and source.resolve() != target.resolve():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source.read_text(encoding="utf-8-sig"), encoding="utf-8-sig")
    return target


def check_and_apply_updates(current_version: str = "2026.27.0", filename: str = "data_2026_2027.json") -> tuple[bool, str, dict | None]:
    local_file = ensure_local_data_file(filename)
    local_data = None
    if local_file.exists():
        try:
            local_data = json.loads(local_file.read_text(encoding="utf-8-sig"))
            current_version = str(local_data.get("version", current_version))
        except Exception:
            local_data = None

    for url in REMOTE_DATA_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FUTBOL-BABASI-Updater/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                raw_text = resp.read().decode("utf-8")
            remote_data = json.loads(raw_text)
            if "leagues" not in remote_data or not remote_data["leagues"]:
                continue
            remote_ver = str(remote_data.get("version", "2026.27.1"))
            if remote_ver != current_version or not local_file.exists():
                local_file.parent.mkdir(parents=True, exist_ok=True)
                local_file.write_text(json.dumps(remote_data, indent=2, ensure_ascii=False), encoding="utf-8-sig")
                return True, f"Otomatik guncelleme uygulandi: v{remote_ver} ({remote_data.get('season', '2026-2027')})", remote_data
            return False, f"Guncel surum aktif: v{current_version}", local_data
        except Exception:
            continue

    if local_data is not None:
        return False, f"Cevrimdisi/yerel veri aktif (v{current_version})", local_data
    return False, "Yerel 2026-2027 verisi yuklendi.", None


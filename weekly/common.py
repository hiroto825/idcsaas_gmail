"""Shared helpers for the weekly new-business pipeline (no paid APIs)."""
import os, re, time, json, unicodedata, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
UA = "Mozilla/5.0 (compatible; idc-research-bot/0.1)"
JPX_PAGE = "https://www.jpx.co.jp/markets/statistics-equities/misc/01.html"


def get(url, timeout=30, retries=3, wait=1.0):
    """GET with polite delay and simple retry. Returns bytes or None."""
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            time.sleep(wait)
            return data
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(wait * (i + 2))
    print(f"  ! GET failed {url}: {last}")
    return None


def norm(name: str) -> str:
    """Normalize a company name for matching."""
    s = unicodedata.normalize("NFKC", name or "")
    s = re.sub(r"[（(].*?[)）]", "", s)
    for w in ("株式会社", "(株)", "ホールディングス", "グループ", "HD"):
        s = s.replace(w, "")
    s = re.sub(r"[\s・･\-‐－—]", "", s)
    return s.lower()


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)

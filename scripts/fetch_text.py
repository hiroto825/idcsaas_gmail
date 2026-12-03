#!/usr/bin/env python3
"""Fetch a URL and print readable text (HTML or PDF). Usage: fetch_text.py URL [maxchars]"""
import sys, subprocess, tempfile, re, urllib.request
url = sys.argv[1]; maxc = int(sys.argv[2]) if len(sys.argv) > 2 else 15000
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research bot)"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(); ctype = r.headers.get("Content-Type", ""); final = r.geturl()
except Exception as e:
    print(f"FETCH_ERROR: {e}"); sys.exit(1)
print(f"URL: {final}\nCONTENT-TYPE: {ctype}\n")
if "pdf" in ctype or data[:4] == b"%PDF":
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data); f.flush()
        txt = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
else:
    from bs4 import BeautifulSoup
    enc = None
    mh = re.search(r'charset=([\w-]+)', ctype)
    m = re.search(rb'charset=["\']?([\w-]+)', data[:3000])
    if mh: enc = mh.group(1)
    elif m: enc = m.group(1).decode()
    if data[:2] == b"\x1f\x8b":
        import gzip; data = gzip.decompress(data)
    soup = BeautifulSoup(data, "html.parser", from_encoding=enc)
    for t in soup(["script", "style", "noscript", "svg"]): t.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    metas = [m.get("content") for m in soup.find_all("meta") if m.get("property") in ("article:published_time", "article:modified_time") or m.get("name") in ("date", "pubdate")]
    txt = f"TITLE: {title}\nMETA-DATES: {metas}\n\n" + re.sub(r"\n\s*\n+", "\n", soup.get_text("\n", strip=True))
print(txt[:maxc])

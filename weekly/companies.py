"""Download the JPX listed-company list and save domestic stocks as JSON.

Usage: python3 weekly/companies.py
Output: weekly/data/companies.json  [{code, name, market, sector33, size}], plus base date.
"""
import io, re, os
from openpyxl import load_workbook
from common import get, save_json, DATA, JPX_PAGE

html = get(JPX_PAGE).decode("utf-8", "ignore")
href = re.search(r'href="([^"]+data_j\.xlsx?)"', html).group(1)
xbytes = get("https://www.jpx.co.jp" + href)
wb = load_workbook(io.BytesIO(xbytes), read_only=True)
rows = list(wb.active.iter_rows(values_only=True))[1:]
comps = [
    dict(code=str(r[1]), name=r[2], market=r[3], sector33=r[5], size=r[9])
    for r in rows if "内国株式" in str(r[3])
]
base = str(rows[0][0])
save_json(os.path.join(DATA, "companies.json"), {"base_date": base, "source": JPX_PAGE, "companies": comps})
print(f"saved {len(comps)} companies (base {base})")

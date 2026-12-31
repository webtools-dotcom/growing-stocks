"""Pull latest quarterly results, capex signals (CWIP, fixed assets) and industry from Screener.in.

Results are cached in data/ and loaded into the market DB by data_sync.load_screener:
  data/screener_q.csv     long form: symbol, quarter_end, sales_cr, op_profit_cr, opm_pct, net_profit_cr
  data/screener_meta.csv  one row per symbol: industry, capex, P/E, ROCE, fetched date

Usage: python screener_refresh.py SYM1,SYM2,...
"""
import io
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from safeio import save_csv
from bs4 import BeautifulSoup

DATA = Path(__file__).resolve().parent / "data"
Q_CACHE, META_CACHE = DATA / "screener_q.csv", DATA / "screener_meta.csv"
H = {"User-Agent": "Mozilla/5.0"}
ALIASES = {"Revenue": "Sales", "Financing Profit": "Operating Profit", "Financing Margin %": "OPM %"}

# the sector code inside Screener's industry links (/market/IN05/IN0501/...) -> the name NSE's index lists use
SECTORS = {"IN0101": "Chemicals", "IN0102": "Construction Materials", "IN0103": "Metals & Mining", "IN0104": "Forest Materials",
           "IN0201": "Automobile and Auto Components", "IN0202": "Consumer Durables", "IN0203": "Textiles",
           "IN0204": "Media Entertainment & Publication", "IN0205": "Realty", "IN0206": "Consumer Services",
           "IN0301": "Oil Gas & Consumable Fuels", "IN0401": "Fast Moving Consumer Goods", "IN0501": "Financial Services",
           "IN0601": "Healthcare", "IN0701": "Construction", "IN0702": "Capital Goods", "IN0801": "Information Technology",
           "IN0901": "Services", "IN1001": "Telecommunication", "IN1101": "Power", "IN1102": "Utilities", "IN1201": "Diversified"}


def year_labels(cols):
    """'Mar 2017  (S)' (Screener marks years shown standalone on a consolidated page) -> 'Mar 2017'; a clash keeps the first."""
    out, seen = [], set()
    for c in cols:
        c = re.sub(r"\s*\(S\)\s*$", "", str(c)).strip()
        while c in seen:
            c += " "
        seen.add(c)
        out.append(c)
    return out


def table(soup, sec_id):
    sec = soup.find("section", id=sec_id)
    if not sec or not sec.find("table"):
        return None
    t = pd.read_html(io.StringIO(str(sec.find("table"))))[0]
    t = t.set_index(t.columns[0])
    # "Sales\xa0+" -> "Sales"; "CFO/EBITDA  Share of operating profit..." (tooltip text) -> "CFO/EBITDA"
    t.index = [re.split(r"\s{2,}", str(s).replace("\xa0", " "))[0].rstrip(" +").strip() for s in t.index]
    t = t.rename(index=ALIASES)
    t.columns = year_labels(t.columns)
    return t.apply(lambda c: pd.to_numeric(c.astype(str).str.replace(",", "").str.replace("%", ""), errors="coerce"))


def ratio(soup, name):
    for li in soup.select("#top-ratios li"):
        if li.find("span", class_="name").get_text(strip=True) == name:
            v = li.find("span", class_="number")
            return float(v.get_text(strip=True).replace(",", "")) if v and v.get_text(strip=True) else None
    return None


def header(soup):
    """What the top of a company page says: sector, industry, P/E, ROCE, size."""
    a = soup.find("a", title="Industry")
    code = re.search(r"/(IN\d{4})/", a["href"]) if a else None
    return dict(sector=SECTORS.get(code[1]) if code else None, industry=a.get_text(strip=True) if a else None,
                pe=ratio(soup, "Stock P/E"), roce=ratio(soup, "ROCE"), mcap=ratio(soup, "Market Cap"))


def fetch(sym):
    """-> (meta dict, quarters DataFrame) or (None, None) if Screener has no usable page."""
    for path in ("consolidated/", ""):
        r = requests.get(f"https://www.screener.in/company/{sym}/{path}", headers=H, timeout=20)
        if r.status_code in (403, 429) or r.status_code >= 500:  # blocked or down is not the same as "no page"
            raise RuntimeError(f"Screener returned {r.status_code}")
        if r.status_code != 200:
            continue
        soup = BeautifulSoup(r.text, "lxml")
        q = table(soup, "quarters")
        if q is None or "Sales" not in q.index or q.loc["Sales"].fillna(0).eq(0).all():
            continue
        qe = pd.to_datetime(list(q.columns), format="%b %Y", errors="coerce") + pd.offsets.MonthEnd(0)
        quarters = pd.DataFrame({
            "symbol": sym, "quarter_end": qe,
            "sales_cr": q.loc["Sales"].values,
            "op_profit_cr": q.loc["Operating Profit"].values if "Operating Profit" in q.index else None,
            "opm_pct": q.loc["OPM %"].values if "OPM %" in q.index else None,
            "net_profit_cr": q.loc["Net Profit"].values,
        }).dropna(subset=["quarter_end", "sales_cr"])
        bs = table(soup, "balance-sheet")
        fa = list(bs.loc["Fixed Assets"].iloc[-3:]) if bs is not None and "Fixed Assets" in bs.index else []
        cw = list(bs.loc["CWIP"].iloc[-3:]) if bs is not None and "CWIP" in bs.index else []
        # capex signal: fixed assets up >30% over the shown years, or big capital-work-in-progress pipeline
        capex = bool((len(fa) >= 2 and fa[0] and fa[-1] / fa[0] > 1.3) or (cw and fa and fa[-1] and cw[-1] / fa[-1] > .25))
        head = header(soup)
        if path and head["mcap"] is None:  # some group pages have an empty top: size and industry are on the plain page
            r = requests.get(f"https://www.screener.in/company/{sym}/", headers=H, timeout=20)
            if r.status_code == 200:
                head = header(BeautifulSoup(r.text, "lxml"))
                ttm, rt = quarters.net_profit_cr.iloc[-4:].sum(), table(soup, "ratios")  # P/E and ROCE stay the group's own
                head["pe"] = round(head["mcap"] / ttm, 1) if head["mcap"] and len(quarters) >= 4 and ttm > 0 else None
                roce = rt.loc["ROCE %"].dropna() if rt is not None and "ROCE %" in rt.index else []
                head["roce"] = float(roce.iloc[-1]) if len(roce) else None
        meta = dict(symbol=sym, **head, fixed_assets=fa, cwip=cw, capex=capex, fetched=date.today().isoformat())
        import fundamentals  # here, not at the top: it imports this module
        fundamentals.store(sym, soup, path)
        return meta, quarters
    return None, None


def _save(metas, qs, none=()):
    """Merge fetched companies into the caches (replacing their old rows); crash-safe file swap.
    none: companies Screener has no results page for. Only the date is noted, so they aren't asked for on every update."""
    done = {m["symbol"] for m in metas}
    old_m = pd.read_csv(META_CACHE) if META_CACHE.exists() else pd.DataFrame()
    old_q = pd.read_csv(Q_CACHE, parse_dates=["quarter_end"]) if Q_CACHE.exists() else pd.DataFrame()
    if len(old_m):
        old_m = old_m[~old_m.symbol.isin(done)]
        old_q = old_q[~old_q.symbol.isin(done)]
        old_m.loc[old_m.symbol.isin(none), "fetched"] = date.today().isoformat()
    metas = metas + [dict(symbol=s, fetched=date.today().isoformat()) for s in none if not len(old_m) or s not in set(old_m.symbol)]
    pd.concat([old_m, pd.DataFrame(metas)]).pipe(save_csv, META_CACHE, index=False)
    pd.concat([old_q, *qs]).pipe(save_csv, Q_CACHE, index=False)


def refresh(syms, pause=1.2, every=25, log=print):
    """Fetch each symbol and save progress every `every` companies, so a crash, sleep or closed laptop mid-run loses
    at most that many: the next update skips companies already fetched since their latest results."""
    DATA.mkdir(exist_ok=True)
    metas, qs, none, saved, failed = [], [], [], 0, 0
    for i, s in enumerate(syms, 1):
        try:
            m, q = fetch(s)
            failed = 0
            if not m:
                none.append(s)
        except Exception as e:  # one bad page shouldn't kill the batch
            log(f"{s}: {e}")
            m, q, failed = None, None, failed + 1
        if m:
            metas.append(m)
            qs.append(q)
        if i % every == 0 or i == len(syms) or failed == 8:
            if metas or none:
                _save(metas, qs, none)
                saved += len(metas)
                metas, qs, none = [], [], []
            log(f"screener {i}/{len(syms)} · saved")
        if failed == 8:  # blocked, down or offline: asking for the rest would only make it worse
            log("Screener isn't answering, so the rest waits for the next update")
            break
        time.sleep(pause)
    return saved


if __name__ == "__main__":
    print(refresh(sys.argv[1].split(",")), "symbols cached")

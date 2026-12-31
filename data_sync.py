"""Standalone market data: builds and updates data/market.duckdb from public NSE files + Screener.in.

  instruments        NSE equity list (symbol, ISIN, name) + market cap from Screener
  daily_market       NSE end-of-day "bhavcopy" (OHLC, volume, delivery %, turnover)
  quarterly_results  Screener.in quarterly results (via screener_refresh cache)
  corporate_filings  NSE corporate announcements
  older_results      quarters before Screener's 13 (Jun 2021 - Jun 2023), from NSE's XBRL filings; only the backtests read it
  result_dates       when each company actually filed each quarter's results (NSE), delisted companies included
  delisted           companies that left NSE's main list since 2022 (mergers, buyouts): backtests only, never shown

No API key needed. Usage:
  python data_sync.py update               # daily: new prices, filings (first run backfills ~1.5 years)
  python data_sync.py backfill 1100        # longer price history for the backtests
  python data_sync.py result-dates 2022-07-01   # one-time: actual result filing dates since then
  python data_sync.py delisted             # one-time: prices + results of companies delisted since 2022 (~30 min)
  python data_sync.py import-alphasniper   # one-time: copy history from an AlphaSniper DuckDB (ALPHASNIPER_DIR)
"""
import io
import os
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from config import DATA, nse_session, open_db

SCHEMA = """
create table if not exists instruments (isin varchar primary key, symbol varchar, company_name varchar,
    series varchar, sector varchar, market_cap_cr double, updated_at date);
create table if not exists daily_market (isin varchar, trade_date date, open double, high double, low double,
    close double, volume double, delivery_qty double, delivery_pct double, turnover_cr double, primary key (isin, trade_date));
create table if not exists quarterly_results (isin varchar, quarter_end date, sales_cr double, op_profit_cr double,
    opm_pct double, net_profit_cr double, primary key (isin, quarter_end));
create table if not exists corporate_filings (filing_id varchar primary key, isin varchar, symbol varchar,
    filing_datetime timestamp, category varchar, headline varchar);
create table if not exists older_results (isin varchar, quarter_end date, sales_cr double, op_profit_cr double, opm_pct double,
  net_profit_cr double, primary key (isin, quarter_end));
create table if not exists result_dates (isin varchar, quarter_end date, filed timestamp, symbol varchar,
    company_name varchar, primary key (isin, quarter_end));
create table if not exists delisted (isin varchar primary key, symbol varchar, company_name varchar);
"""
FIRST_RUN_DAYS = 550   # ~1.5 years: enough for 200-day averages, 1-year returns and the yearly comparison
PAUSE = 0.35           # seconds between NSE file downloads — be polite


MAX_DAILY_MOVE = .25  # NSE price bands cap normal moves at ~20%; anything bigger is a corporate action or a bad print


def adjust_prices(close):
    """Raw NSE closes (Series, or DataFrame dates x stocks) -> prices adjusted for splits, bonuses and one-day bad
    prints, in today's price units. NSE files are not adjusted, so a 2-for-1 split looks like a -50% crash.
    - a >25% move that reverses the next day is a bad print: that day is dropped
    - any other >25% move is a split/bonus/data break: earlier prices are scaled to match
    ponytail: rule-based, not NSE's corporate-action list; a genuine >25% day (rare: no-band F&O stocks) gets
    flattened. Upgrade path: apply exact ratios from /api/corporates-corporateActions."""
    r = close.pct_change(fill_method=None)
    spike = (r.abs() > MAX_DAILY_MOVE) & (((1 + r) * (1 + r.shift(-1)) - 1).abs() < .10)
    clean = close.mask(spike)
    r = clean.ffill(limit=5).pct_change(fill_method=None)
    r = r.mask(r.abs() > MAX_DAILY_MOVE, 0.0)
    growth = (1 + r.fillna(0)).cumprod().where(clean.notna())
    return growth * (clean.ffill().iloc[-1] / growth.ffill().iloc[-1])


def connect():
    con = open_db(read_only=False)
    con.execute(SCHEMA)
    return con


def sync_instruments(con, s, log=print):
    r = s.get("https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv", timeout=30)
    r.raise_for_status()
    e = pd.read_csv(io.StringIO(r.text))
    e.columns = e.columns.str.strip()
    e = pd.DataFrame({"isin": e["ISIN NUMBER"].str.strip(), "symbol": e["SYMBOL"].str.strip(),
                      "company_name": e["NAME OF COMPANY"].str.strip(), "series": e["SERIES"].str.strip()})
    con.register("e", e)
    # keep market cap / sector already learned; update names, symbols (renames keep the same ISIN)
    con.execute("""insert into instruments (isin, symbol, company_name, series, updated_at)
                   select isin, symbol, company_name, series, current_date from e
                   on conflict (isin) do update set symbol = excluded.symbol, company_name = excluded.company_name,
                   series = excluded.series, updated_at = excluded.updated_at""")
    merged = merge_isin_changes(con, e)
    con.unregister("e")
    log(f"instruments: {len(e)} listed equities" + (f", {merged} ISIN changes merged" if merged else ""))


def merge_isin_changes(con, current):
    """A split / face-value change often gets a NEW ISIN for the same symbol. Move the old ISIN's price history and
    results onto the current ISIN (keeping the current one's rows where both exist) and retire the old ISIN, so the
    company keeps one continuous history. -> number of old ISINs merged."""
    con.register("cur", current[["isin", "symbol"]])
    pairs = con.execute("""select i.isin as old_isin, c.isin as new_isin from instruments i join cur c on i.symbol = c.symbol
                           where i.isin <> c.isin""").fetchall()
    con.unregister("cur")
    for old, new in pairs:
        con.execute("""insert or ignore into daily_market select ?, trade_date, open, high, low, close, volume, delivery_qty,
                       delivery_pct, turnover_cr from daily_market where isin = ?""", [new, old])
        con.execute("""insert or ignore into quarterly_results select ?, quarter_end, sales_cr, op_profit_cr, opm_pct,
                       net_profit_cr from quarterly_results where isin = ?""", [new, old])
        con.execute("update instruments set market_cap_cr = coalesce(market_cap_cr, (select market_cap_cr from instruments "
                    "where isin = ?)), sector = coalesce(sector, (select sector from instruments where isin = ?)) where isin = ?",
                    [old, old, new])
        for tbl in ("daily_market", "quarterly_results", "instruments"):
            con.execute(f"delete from {tbl} where isin = ?", [old])
    return len(pairs)


def bhavcopy(s, d):
    """-> DataFrame of one trading day, or None (holiday / not published yet)."""
    r = s.get(f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{d:%d%m%Y}.csv", timeout=30)
    if r.status_code in (403, 429) or r.status_code >= 500:  # blocked / NSE down: fail loudly, don't pass as "holiday"
        raise RuntimeError(f"NSE returned {r.status_code} for the {d:%d %b} price file — try again in a few minutes")
    if r.status_code != 200 or not r.text.startswith("SYMBOL"):
        return None
    b = pd.read_csv(io.StringIO(r.text), skipinitialspace=True)
    b.columns = b.columns.str.strip()
    b = b[b.SERIES.str.strip().isin(["EQ", "BE", "BZ", "SM", "ST"])]
    if len(b) and pd.to_datetime(str(b.DATE1.iloc[0]).strip(), format="%d-%b-%Y").date() != d:
        return None  # file is for another day: never store it under the wrong date
    num = lambda c: pd.to_numeric(b[c].astype(str).str.strip(), errors="coerce")
    return pd.DataFrame({"symbol": b.SYMBOL.str.strip(), "trade_date": d, "open": num("OPEN_PRICE"), "high": num("HIGH_PRICE"),
                         "low": num("LOW_PRICE"), "close": num("CLOSE_PRICE"), "volume": num("TTL_TRD_QNTY"),
                         "delivery_qty": num("DELIV_QTY"), "delivery_pct": num("DELIV_PER"),
                         "turnover_cr": num("TURNOVER_LACS") / 100})


def sync_prices(con, s, since, log=print):
    # a day counts as loaded only if it has most of the market (~1,700+ stocks since 2022); a partly loaded day (old import, crash) is fetched again
    have = {r[0] for r in con.execute("""select trade_date from daily_market where trade_date >= ?
                                         group by 1 having count(*) >= 1500""", [since]).fetchall()}
    days = [since + timedelta(n) for n in range((date.today() - since).days + 1)]
    days = [d for d in days if d.weekday() < 5 and d not in have]
    added = 0
    for n, d in enumerate(days, 1):
        if store_day(con, s, d):
            added += 1
        if n % 50 == 0:
            log(f"prices: {n}/{len(days)} days checked, {added} trading days added")
        time.sleep(PAUSE)
    log(f"prices: {added} new trading days")


def sync_filings(con, s, days=7, log=print):
    rows, end = [], date.today()
    start = end - timedelta(days=days)
    while start <= end:
        stop = min(start + timedelta(days=6), end)
        r = s.get("https://www.nseindia.com/api/corporate-announcements?index=equities"
                  f"&from_date={start:%d-%m-%Y}&to_date={stop:%d-%m-%Y}", timeout=40)
        try:
            items = r.json() if r.status_code == 200 else []
        except ValueError:  # NSE sometimes answers with an HTML block page
            items = []
        for x in items if isinstance(items, list) else []:
            rows.append(dict(filing_id=str(x.get("seq_id") or f"{x.get('symbol')}_{x.get('an_dt')}"), isin=x.get("sm_isin"),
                             symbol=x.get("symbol"), filing_datetime=pd.to_datetime(x.get("an_dt"), format="%d-%b-%Y %H:%M:%S", errors="coerce"),
                             category=x.get("desc"), headline=str(x.get("attchmntText") or "")[:500]))
        start = stop + timedelta(days=1)
        time.sleep(PAUSE)
    if rows:
        f = pd.DataFrame(rows).drop_duplicates("filing_id")
        con.register("f", f)
        con.execute("insert or replace into corporate_filings select filing_id, isin, symbol, filing_datetime, category, headline from f")
        con.unregister("f")
    log(f"filings: {len(rows)} announcements in the last {days} days")


def _nse_json(s, url, what):
    r = s.get(url, timeout=60)
    if r.status_code in (403, 429) or r.status_code >= 500:
        raise RuntimeError(f"NSE returned {r.status_code} for {what}")
    try:
        return r.json()
    except ValueError:  # an HTML block page: fail loudly rather than store a gap
        raise RuntimeError(f"NSE sent no data for {what}")


def sync_result_dates(con, s, since, log=print):
    """First filing time of each company's quarterly results (standalone or consolidated, whichever came first),
    filed on or after `since`. Lets the backtests use a quarter only once it was public. Two NSE feeds: the
    financial-results feed (to 2024) and the integrated-filing feed (2025 on, when SEBI moved results there)."""
    rows, start, end = [], since, date.today()
    while start <= end:
        stop = min(start + timedelta(days=9), end)
        span, what = f"&from_date={start:%d-%m-%Y}&to_date={stop:%d-%m-%Y}", f"results filed {start:%d %b %Y} – {stop:%d %b %Y}"
        old = _nse_json(s, "https://www.nseindia.com/api/corporates-financial-results?index=equities&period=Quarterly" + span, what)
        rows += [dict(isin=x.get("isin"), quarter_end=x.get("toDate"), filed=x.get("filingDate") or x.get("broadCastDate"),
                      symbol=x.get("symbol"), company_name=x.get("companyName")) for x in old if isinstance(x, dict)]
        new = _nse_json(s, "https://www.nseindia.com/api/integrated-filing-results?index=equities&period=Quarterly&size=5000" + span, what)
        items = new.get("data") or [] if isinstance(new, dict) else []
        if len(items) >= 5000:
            raise RuntimeError(f"NSE capped {what} at 5000 rows: shorten the window")
        rows += [dict(isin=None, quarter_end=x.get("qe_Date"), filed=x.get("broadcast_Date"), symbol=x.get("symbol"),
                      company_name=x.get("cmName")) for x in items if "Financ" in str(x.get("type"))]
        start = stop + timedelta(days=1)
        time.sleep(PAUSE)
    if not rows:
        return log("result dates: none filed")
    f = pd.DataFrame(rows)
    # the integrated feed has no ISIN: take it from the listing, or from the company's earlier filings (delisted)
    known = pd.concat([con.execute("select symbol, isin from instruments").df(),
                       con.execute("select symbol, isin from result_dates").df(), f.dropna(subset=["isin"])[["symbol", "isin"]]])
    f["isin"] = f["isin"].fillna(f.symbol.map(known.drop_duplicates("symbol").set_index("symbol")["isin"]))
    f["quarter_end"] = pd.to_datetime(f.quarter_end.str.title(), format="%d-%b-%Y", errors="coerce").dt.date
    f["filed"] = pd.to_datetime(f.filed, format="mixed", dayfirst=True, errors="coerce")
    f = f.dropna(subset=["isin", "quarter_end", "filed"]).sort_values("filed").drop_duplicates(["isin", "quarter_end"])
    con.register("f", f)
    # keep the earliest filing if a quarter was already stored (a later re-filing or correction doesn't move it)
    con.execute("""insert into result_dates select isin, quarter_end, filed, symbol, company_name from f
                   on conflict (isin, quarter_end) do update set filed = least(result_dates.filed, excluded.filed)""")
    con.unregister("f")
    log(f"result dates: {len(f)} quarterly filings since {since:%d %b %Y}")


def filed_late(filed, asof_q, on):
    """ISINs whose `asof_q` results were filed after the close on `on` (entry is at that day's close).
    `filed`: DataFrame isin, quarter_end, filed (timestamps)."""
    close_bell = pd.Timestamp(on).normalize() + pd.Timedelta(hours=15, minutes=30)
    return set(filed[(filed.quarter_end == pd.Timestamp(asof_q)) & (filed.filed > close_bell)]["isin"])


def price_move(con, since):
    """since: symbol -> date. How much each price moved from that day's close to the latest one (split-adjusted), so a market
    cap read weeks ago can be brought up to today without downloading the company's page again."""
    since = pd.to_datetime(since)
    p = con.execute("select i.symbol, d.trade_date, d.close from daily_market d join instruments i using (isin) where trade_date >= ?",
                    [(since.min() - pd.Timedelta(days=10)).date()]).df()
    p = adjust_prices(p.pivot_table(index="trade_date", columns="symbol", values="close").sort_index()).ffill()
    return pd.Series({s: p[s].iloc[-1] / p[s].asof(d) for s, d in since.items() if s in p}, dtype=float)


def load_screener(con, log=print):
    """Copy Screener quarterly results + market cap (cached by screener_refresh.py) into the DB."""
    qp, mp = DATA / "screener_q.csv", DATA / "screener_meta.csv"
    if qp.exists():
        q = pd.read_csv(qp, parse_dates=["quarter_end"])
        con.register("q", q)
        con.execute("""insert or replace into quarterly_results
                       select i.isin, q.quarter_end::date, q.sales_cr, q.op_profit_cr, q.opm_pct, q.net_profit_cr
                       from q join instruments i using (symbol) where q.sales_cr is not null""")
        con.unregister("q")
    if mp.exists():
        m = pd.read_csv(mp)
        if "mcap" in m:
            m["mcap"] = m.mcap * price_move(con, m.set_index("symbol").fetched).reindex(m.symbol).fillna(1).to_numpy()
            con.register("m", m[["symbol", "mcap", "sector"]])
            con.execute("""update instruments set market_cap_cr = m.mcap, sector = coalesce(cast(m.sector as varchar), instruments.sector)
                           from m where instruments.symbol = m.symbol and m.mcap is not null""")
            con.unregister("m")
    n = con.execute("select count(distinct isin) from quarterly_results").fetchone()[0]
    log(f"fundamentals: {n} companies with quarterly results in the database")


def liquid_universe(con, min_turnover_cr=1.0):
    """Symbols worth fetching fundamentals for: median turnover >= ₹1 Cr/day over the last 60 sessions."""
    return [r[0] for r in con.execute("""
        with recent as (select isin, turnover_cr from daily_market
                        where trade_date >= (select max(trade_date) from daily_market) - 90)
        select i.symbol from recent join instruments i using (isin)
        group by i.symbol having median(turnover_cr) >= ? order by i.symbol""", [min_turnover_cr]).fetchall()]


def update(log=print):
    s = nse_session()
    with connect() as con:
        if con.execute("select count(*) from instruments").fetchone()[0] == 0 or date.today().weekday() == 0:
            sync_instruments(con, s, log)
        last = con.execute("select max(trade_date) from daily_market").fetchone()[0]
        sync_prices(con, s, (last + timedelta(1)) if last else date.today() - timedelta(FIRST_RUN_DAYS), log)
        sync_filings(con, s, 7 if last else 30, log)
        # reach back to the last update, so results filed while the app wasn't used for weeks are still noticed
        sync_result_dates(con, s, min(date.today() - timedelta(10), max(last, date.today() - timedelta(100)) if last else date.today()), log)


OLDER = (date(2021, 6, 30), date(2023, 6, 30))  # the last one overlaps Screener: used to check the two sources agree


def parse_xbrl(x):
    """One NSE results filing (Ind-AS XBRL text) -> (sales, operating profit, margin %, net profit) in Rs crore for the quarter
    itself (context OneD), the way Screener defines them; None when it has no sales line (banks use another format)."""
    def v(tag):
        m = re.search(rf'<[\w-]+:{tag}\s[^>]*contextRef="OneD"[^>]*>\s*(-?[\d.]+)', x)
        return float(m[1]) / 1e7 if m else None
    sales, pat = v("RevenueFromOperations"), v("ProfitLossForPeriod")
    pbt = v("ProfitBeforeExceptionalItemsAndTax")
    pbt = v("ProfitBeforeTax") if pbt is None else pbt
    if not sales or sales <= 0 or pat is None or pbt is None:
        return None
    op = pbt + (v("FinanceCosts") or 0) + (v("DepreciationDepletionAndAmortisationExpense") or 0) - (v("OtherIncome") or 0)
    return sales, op, op / sales * 100, pat


def older_results(log=print):
    """One-time, ~45 minutes, resumable: quarters Screener no longer shows, so the growth rules can be tested from mid-2023.
    (Growth compares with a year earlier, so without these the labels only exist from December 2024.)"""
    from concurrent.futures import ThreadPoolExecutor
    s, rows = nse_session(), []
    for a in pd.date_range("2021-07-01", "2023-10-01", freq="MS"):
        rows += _nse_json(s, "https://www.nseindia.com/api/corporates-financial-results?index=equities&period=Quarterly"
                             f"&from_date={a:%d-%m-%Y}&to_date={a + pd.offsets.MonthEnd(0):%d-%m-%Y}", f"filings {a:%b %Y}") or []
        time.sleep(PAUSE)
    f = pd.DataFrame(rows)
    f["q"], f["filed"] = pd.to_datetime(f.toDate, errors="coerce"), pd.to_datetime(f.filingDate, errors="coerce")
    f = f[f.xbrl.astype(str).str.endswith(".xml") & f.q.between(*map(pd.Timestamp, OLDER)) & (f.cumulative != "Cumulative")]
    with connect() as con:
        liquid = con.execute("""select isin, symbol from (select isin, symbol from instruments union all select isin, symbol from delisted
                                where isin not in (select isin from instruments)) join daily_market using (isin)
                                group by all having median(turnover_cr) >= 0.7""").df()
        done = set(con.execute("select isin || quarter_end::varchar from older_results").df().iloc[:, 0])
    f = f.drop(columns="isin").merge(liquid.drop_duplicates("symbol"), on="symbol")  # today's ISIN, not the one on the old filing
    # the group's figures when it files them (Screener does the same); the first filing, as investors saw it
    f = f.assign(alone=f.consolidated != "Consolidated").sort_values(["alone", "filed"]).drop_duplicates(["isin", "q"])
    f = f[~(f["isin"] + f.q.dt.strftime("%Y-%m-%d")).isin(done)]
    log(f"older results: {len(f):,} filings to read")

    def read(r):
        for wait in (3, 6, 9):
            try:
                x = s.get(r.xbrl, timeout=25)
                time.sleep(PAUSE)
                return (r.isin, r.q.date(), *(parse_xbrl(x.text) if x.ok and parse_xbrl(x.text) else (None,) * 4))
            except requests.RequestException:
                time.sleep(wait)
    todo = list(f[["isin", "q", "xbrl"]].itertuples(index=False))
    with ThreadPoolExecutor(4) as ex:
        for k in range(0, len(todo), 400):
            got = [x for x in ex.map(read, todo[k:k + 400]) if x]
            with connect() as con:  # short writes, so the app can keep reading
                con.executemany("insert or replace into older_results values (?, ?, ?, ?, ?, ?)", got)
            log(f"older results: {min(k + 400, len(todo)):,}/{len(todo):,}")


def store_day(con, s, d):
    """Replace one trading day with NSE's file. The file is authoritative: rows it doesn't list are removed, so
    leftovers from an older import or a wrong-date file can't survive. -> True if NSE had the day."""
    b = bhavcopy(s, d)
    if b is None or not len(b):
        return False
    con.execute("delete from daily_market where trade_date = ?", [d])
    con.register("b", b)
    con.execute("""insert or replace into daily_market
                   select i.isin, b.trade_date, b.open, b.high, b.low, b.close, b.volume, b.delivery_qty,
                          b.delivery_pct, b.turnover_cr from b join (
                       select isin, symbol, updated_at from instruments
                       union all select isin, symbol, null from delisted where symbol not in (select symbol from instruments)
                   ) i using (symbol)
                   qualify row_number() over (partition by i.symbol order by i.updated_at desc nulls last) = 1""")
    con.unregister("b")
    return True


def refetch(since, log=print):
    """Re-download every stored day from `since` (weekend special sessions included) so the whole history matches
    NSE's official files. ~1 s a day."""
    s = nse_session()
    with connect() as con:
        days = [r[0] for r in con.execute("select distinct trade_date from daily_market where trade_date >= ? order by 1",
                                          [since]).fetchall()]
    for n, d in enumerate(days, 1):
        with connect() as con:  # one short write per day, so the app can still read during a long refetch
            if not store_day(con, s, d):
                con.execute("delete from daily_market where trade_date = ?", [d])
                log(f"   {d}: no NSE file, removed")
        if n % 100 == 0:
            log(f"refetch: {n}/{len(days)} days")
        time.sleep(PAUSE)
    log(f"refetch: {len(days)} days checked against NSE")


def suspect_days(con, share=.02):
    """Trading days whose stored prices look like another day's or a broken import: many stocks jump >15% and
    snap straight back the next session. On a real day this is ~0% of stocks; a wrong file shows 3-14%."""
    p = con.execute("select isin, trade_date, close from daily_market").df().pivot(index="trade_date", columns="isin", values="close")
    p = p.sort_index()
    prev, nxt = p.shift(1), p.shift(-1)
    spike = ((p / prev - 1).abs() > .15) & ((p / nxt - 1).abs() > .15) & ((nxt / prev - 1).abs() < .15)
    frac = spike.sum(axis=1) / p.notna().sum(axis=1)
    return [pd.Timestamp(d).date() for d in frac[frac > share].index]


def repair(log=print):
    """Re-download suspect days from NSE (weekend special sessions included) and replace them; a day NSE has no
    file for is removed, since a wrong day is worse than a missing one."""
    s = nse_session()
    with connect() as con:
        days = suspect_days(con)
        for d in days:
            ok = store_day(con, s, d)
            if not ok:
                con.execute("delete from daily_market where trade_date = ?", [d])
            log(f"repaired {d}: " + ("re-downloaded from NSE" if ok else "no NSE file, removed"))
            time.sleep(PAUSE)
        log(f"price check: {len(days)} suspect day(s)" + (f", still suspect after repair: {suspect_days(con)}" if days else ""))


def backfill(days, log=print):
    s = nse_session()
    with connect() as con:
        if con.execute("select count(*) from instruments").fetchone()[0] == 0:
            sync_instruments(con, s, log)
        sync_prices(con, s, date.today() - timedelta(int(days)), log)
    repair(log)


def sync_delisted(log=print):
    """Survivorship fix: companies that filed results since 2022 but are no longer on NSE's main list. Their prices
    and quarterly results go into the shared tables under their own ISIN, which the backtests read; the app's
    screens list companies from `instruments`, so they never show there."""
    import screener_refresh as sr
    with connect() as con:
        con.execute("delete from delisted")
        con.execute("""insert into delisted select isin, any_value(symbol), any_value(company_name) from result_dates
                       where isin not in (select isin from instruments) and symbol not in (select symbol from instruments)
                       group by isin""")
        todo = con.execute("select isin, symbol from delisted order by symbol").fetchall()
    log(f"delisted: {len(todo)} companies")
    got = 0
    for n, (isin, sym) in enumerate(todo, 1):
        try:
            _, q = sr.fetch(sym)  # Screener keeps merged/delisted companies' pages ("... (Merged)")
        except Exception as e:
            log(f"   {sym}: {e}")
            q = None
        if q is not None and len(q):
            with connect() as con:
                con.register("q", q.assign(isin=isin))
                con.execute("""insert or replace into quarterly_results select isin, quarter_end::date, sales_cr,
                               op_profit_cr, opm_pct, net_profit_cr from q""")
                con.unregister("q")
            got += 1
        if n % 25 == 0:
            log(f"   screener {n}/{len(todo)}")
        time.sleep(1.2)
    log(f"delisted: results for {got} of {len(todo)}; now re-reading NSE's daily price files for their prices")
    with connect() as con:
        since = con.execute("select min(trade_date) from daily_market").fetchone()[0]
    refetch(since, log)


def _with_con(fn, *a):
    s = nse_session()
    with connect() as con:
        fn(con, s, *a)


def import_alphasniper(log=print):
    src = Path(os.getenv("ALPHASNIPER_DIR", "")) / "local_data" / "alpha_terminal.duckdb"
    if not src.exists():
        sys.exit(f"not found: {src} — set ALPHASNIPER_DIR in .env")
    with connect() as con:
        con.execute(f"attach '{src}' as a (read_only)")
        con.execute("""insert or replace into instruments (isin, symbol, company_name, sector, market_cap_cr, updated_at)
                       select isin, symbol, company_name, nullif(sector, 'Unknown'), market_cap_cr, current_date from a.instruments""")
        con.execute("insert or replace into daily_market select isin, trade_date, open, high, low, close, volume, delivery_qty, delivery_pct, turnover_cr from a.daily_market")
        con.execute("insert or replace into quarterly_results select isin, quarter_end, sales_cr, op_profit_cr, opm_pct, net_profit_cr from a.quarterly_results")
        con.execute("insert or replace into corporate_filings select filing_id, isin, symbol, filing_datetime, category, headline from a.corporate_filings")
        for t in ("instruments", "daily_market", "quarterly_results", "corporate_filings"):
            log(f"{t}: {con.execute(f'select count(*) from {t}').fetchone()[0]:,} rows")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "update"
    {"update": lambda: update(), "backfill": lambda: backfill(sys.argv[2] if len(sys.argv) > 2 else 1100),
     "repair": lambda: repair(), "refetch": lambda: refetch(sys.argv[2] if len(sys.argv) > 2 else "2022-01-01"),
     "import-alphasniper": import_alphasniper, "delisted": lambda: sync_delisted(),
     "older-results": older_results,
     "result-dates": lambda: _with_con(sync_result_dates, date.fromisoformat(sys.argv[2] if len(sys.argv) > 2 else "2022-07-01"))}[cmd]()

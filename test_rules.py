import numpy as np
"""Self-check for the status + exit rules. Run: python test_rules.py"""
import pandas as pd

from rising import classify, position_alerts


def row(**kw):
    base = dict(streak=3, sales_yoy=.40, pat_yoy=.60, seq_ups=3, sales_yoy_2=.30, opm_chg=2.0,
                above_200=True, off_high=.95, ret1y=.30)
    return base | kw


f = pd.DataFrame([
    row(),                                    # 0 accelerating, confirmed, not run -> EMERGING
    row(ret1y=1.2),                           # 1 already ran (but not too hot) -> LEADER
    row(above_200=False, off_high=.75),       # 2 not confirmed -> WAIT
    row(above_200=False, off_high=.50),       # 3 too far below high -> nothing
    row(sales_yoy=.10),                       # 4 growth too slow -> nothing
    row(sales_yoy_2=.60, opm_chg=-1),         # 5 decelerating -> nothing (not LEADER either: ret1y < .8)
    row(above_200=False, ret1y=1.5),          # 6 ran + broken trend -> nothing (WAIT is only for not-yet-run)
    row(ret1y=2.0),                           # 7 too hot (up 200%): leaders this hot got stopped out most -> HOT
])
got = classify(f).fillna("-").tolist()
assert got == ["EMERGING", "LEADER", "WAIT", "-", "-", "-", "-", "HOT"], got

# the "how it was ranked" panel must always agree with the real label
from rising import explain  # noqa: E402

for i, r in f.assign(close=100.0, dma200=90.0, high52=105.0).iterrows():
    e = explain(r)
    assert (e["label"] or "-") == got[i], (i, e["label"], got[i])
    if e["label"] == "EMERGING":
        assert any("LEADER" in why for _, _, why in e["next"]), e["next"]   # shows the price that makes it a leader
    if e["label"] is None:
        assert e["next"] and "stopped at" in e["next"][0][1], e["next"]   # says which gate it failed
    if e["label"] == "HOT":
        assert e["next"] and "too hot" in e["next"][0][1], e["next"]      # says it ran too far
    if e["label"] == "LEADER":
        assert any("too hot" in why for _, _, why in e["next"]), e["next"]  # shows the price where it gets too hot

lv = lambda a: [x[0] for x in a]
assert lv(position_alerts(100, "2026-10-01", 95, "2026-11-01", "EMERGING")) == []
assert lv(position_alerts(100, "2026-10-01", 79, "2026-11-01", "EMERGING")) == ["EXIT"]           # 20% stop
assert lv(position_alerts(100, "2026-01-01", 130, "2026-08-01", "LEADER")) == ["REVIEW"]           # 6m, still on board
assert lv(position_alerts(100, "2026-01-01", 130, "2026-08-01", "not on board")) == ["EXIT"]      # 6m, dropped off
assert position_alerts(100, "2026-01-01", 300, "2026-08-01", "HOT")[0][0] == "REVIEW"            # 6m, ran far, still strong: keep
q = dict(quarter_end="2026-09-30", sales_yoy=.05, pat_yoy=.40)
assert lv(position_alerts(100, "2026-10-01", 105, "2026-11-01", "EMERGING", q)) == ["WARN"]       # growth slowed

# price adjustment: 2-for-1 split, one-day bad print, and a normal 10% day must all come out right
from data_sync import adjust_prices  # noqa: E402

raw = pd.Series([100, 110, 55, 60.5, 30, 60, 66.0])  # split after day 2, bad print on day 5
a = adjust_prices(raw).round(2).tolist()
assert a[:4] == [50, 55, 55, 60.5], a                 # pre-split prices halved; the split is not a "crash"
assert pd.isna(a[4]) and a[5:] == [60, 66], a         # bad print dropped, the rebound is not a +100% "rally"
print("all rule checks passed")

# AI brief verdict block: parsed out of the answer, and only the allowed scale is kept
from brief import split_verdicts  # noqa: E402

md_, v_ = split_verdicts('```json\n{"business": ["Good", "ok"], "war_risk": ["Excellent", "not on scale"]}\n```\n### In one line\nx')
assert md_.startswith("### In one line") and v_["business"] == ["Good", "ok"] and "war_risk" not in v_, (md_, v_)
print("brief verdict parsing ok")

# freshness banner: never nags after a successful update; holidays and late files don't loop
from rising import freshness  # noqa: E402

T = pd.Timestamp
wed = "2026-11-04"  # board data from Wednesday
assert freshness(wed, {}, T("2026-11-05 12:00"))[0] == "ok"                                   # Thu noon: nothing new yet
assert freshness(wed, {}, T("2026-11-05 19:30"))[0] == "stale"                                # Thu 7:30 pm: Thu file may be out
ok = {"ok": True, "checked_at": "2026-11-05 19:45"}
assert freshness(wed, ok, T("2026-11-05 22:00"))[0] == "ok"                                   # updated, NSE had nothing (holiday)
assert freshness(wed, ok, T("2026-11-06 19:30"))[0] == "stale"                                # next evening: ask again
assert freshness("2026-11-06", {"ok": True, "checked_at": "2026-11-06 20:00"}, T("2026-11-08 10:00"))[0] == "ok"  # weekend
assert freshness(wed, {"ok": False, "checked_at": "2026-11-05 20:00", "error": "x"}, T("2026-11-05 21:00"))[0] == "failed"
print("freshness banner ok")

# a fresh "update running" marker must read as running (a timezone slip once made every marker look hours old)
import os  # noqa: E402

import rising  # noqa: E402

_had = rising.RUNNING.read_text() if rising.RUNNING.exists() else None
rising.RUNNING.write_text(str(os.getpid()))
assert rising.update_running()                  # a live update
rising.RUNNING.write_text("999999")
assert not rising.update_running()              # a marker left by a crashed update (process gone)
if _had is None:
    rising.RUNNING.unlink()
else:
    rising.RUNNING.write_text(_had)
print("update marker ok")

# bad-day detector: a day where many stocks spike and snap back is flagged; a real market-wide fall is not
import duckdb  # noqa: E402

from data_sync import suspect_days  # noqa: E402

_c = duckdb.connect()
_d = pd.bdate_range("2026-01-05", periods=6)
_rows = []
for k in range(50):
    for j, day in enumerate(_d):
        px_ = 100.0
        if j == 2 and k < 10:
            px_ = 20.0                      # day 3: 20% of stocks show a wrong price, then snap back
        if j >= 4:
            px_ = 80.0                      # day 5 on: everything really falls 20% and stays down
        _rows.append((f"I{k}", day.date(), px_))
_c.execute("create table daily_market (isin varchar, trade_date date, close double)")
_c.executemany("insert into daily_market values (?, ?, ?)", _rows)
assert suspect_days(_c) == [_d[2].date()], suspect_days(_c)
print("bad-day detector ok")

# older Upstox candles join Rising's: rescaled by the overlap (a 1:2 split since), refused across a hole
from breakouts import clean_joined, stitch  # noqa: E402

dt = pd.bdate_range("2022-01-03", periods=60)
new = pd.DataFrame(dict(date=dt[30:], open=50.0, high=51.0, low=49.0, close=50.0, volume=200.0))
old = pd.DataFrame(dict(date=dt[:50], open=100.0, high=102.0, low=98.0, close=100.0, volume=100.0))
s = stitch(old, new)
assert len(s) == 60 and s.close.iloc[0] == 50 and s.volume.iloc[0] == 200 and s.date.is_monotonic_increasing
gap = pd.concat([old.head(5), old[old.date >= dt[30]]])  # old stops 5 weeks before the seam
assert len(stitch(gap.assign(date=list(dt[:5] - pd.Timedelta(days=60)) + list(gap.date[5:])), new)) == 30
assert len(stitch(old.assign(close=[100.0, 300.0] * 25), new)) == 30  # sources disagree: new only
_j = pd.DataFrame(dict(date=dt, open=1.0, high=1.0, low=1.0, close=[800.0] * 20 + [100.0] * 40, volume=1.0))
_j = clean_joined(_j.assign(close=_j.close.where(_j.index != 40, 900.0)))  # a demerger, then a one-day bad print
assert len(_j) == 59 and (_j.close == 100).all(), _j.close.tolist()
print("stitch ok")

# long-term lens: the lab's checks score a synthetic company the same way
import longterm  # noqa: E402

yrs = ["Mar 2021", "Mar 2022", "Mar 2023", "Mar 2024", "Mar 2025", "Mar 2026"]
pg = {"tables": {
    "annual": pd.DataFrame({y: [100 * 1.2 ** i, 15, 10 * 1.2 ** i] for i, y in enumerate(yrs)}, index=["Sales", "OPM %", "Net Profit"]),
    "balance": pd.DataFrame({y: [10, 90, 20, 50, 5] for y in yrs}, index=["Equity Capital", "Reserves", "Borrowings", "Fixed Assets", "CWIP"]),
    "cashflow": pd.DataFrame({y: [11 * 1.2 ** i] for i, y in enumerate(yrs)}, index=["Cash from Operating Activity"]),
    "ratios": pd.DataFrame({y: [20] for y in yrs}, index=["ROCE %"])}}
_t = longterm.traits(longterm.tables(pg), pd.Timestamp("2026-11-20"))
_x = {k: v for k, v in longterm.extra(longterm.tables(pg), pd.Timestamp("2026-11-20")).items() if k != "profit_hist"}
_d = longterm._finish(pd.DataFrame([dict(symbol="X", mcap=500.0, price=10.0, past_1y=.2, past_12_1=.1, above_200=1.0,
                                         pe_own=np.nan, turnover_cr=1.0, **_t, **_x)]))
assert _d.warnings.iloc[0] == "" and "profit up 15%+ last year" in _d.signals.iloc[0], (_d.warnings.iloc[0], _d.signals.iloc[0])
assert _d.core.iloc[0] == 6 and not _d.fin.iloc[0], _d.T
assert abs(_t["sales_g3"] - .2) < 1e-9 and _t["loss_years"] == 0 and abs(_t["de"] - .2) < 1e-9
print("long-term checks ok")
_tt = pd.DataFrame(dict(ps_rank=[.1, .1, .1, .8, .8, .5, .9], core=[5, 5, 2, 3, 5, 6, 1], pe=[10, 10, 12, 30, 80, None, 90],
                       past_1y=[0, 0, 0, .2, .2, 0, 2], fscore=[7, 6, 3, 5, 5, 5, 5], int_cover=[9, 9, 9, 9, 9, 9, 9],
                       debt=[1] * 7, n_signals=[3, 2, 4, 0, 0, 0, 0]))
assert list(longterm.tier(_tt)) == [1, 2, 3, 4, 5, 6, 7], list(longterm.tier(_tt))  # weak F-score: not "healthy", just cheap
print("long-term tiers ok")

# backtests use a quarter only once it was public: filed after 3:30 pm counts from the next day
from data_sync import filed_late  # noqa: E402

_f = pd.DataFrame(dict(isin=["A", "B", "C", "D"], quarter_end=pd.to_datetime(["2025-03-31"] * 3 + ["2024-12-31"]),
                       filed=pd.to_datetime(["2025-05-29 14:00", "2025-05-29 18:00", "2025-06-05 10:00", "2025-06-05 10:00"])))
assert filed_late(_f, "2025-03-31", "2025-05-29") == {"B", "C"}  # D is another quarter; A was out before the close
assert filed_late(_f, "2025-03-31", "2025-05-30") == {"C"}
print("result dates ok")

# AI model names: litellm needs the provider in front; people type the bare name
import settings  # noqa: E402

assert settings.full_model("gemini", "gemini-3.5-flash") == "gemini/gemini-3.5-flash"
assert settings.full_model("gemini", " gemini/gemini-3.5-flash ") == "gemini/gemini-3.5-flash"
assert settings.full_model("openrouter", "z-ai/glm-5.3-flash") == "openrouter/z-ai/glm-5.3-flash"
print("model names ok")

# one stock a month: best score that is affordable, not owned, not vetoed; None when nothing passes
import monthly  # noqa: E402

_b = pd.DataFrame(dict(symbol=["HOTT", "DEAR", "MINE", "FLAG", "GOOD", "NEXT"], status=["WAIT"] + ["LEADER"] * 3 + ["HOT", "EMERGING"],
                       strength=[99, 90, 80, 70, 60, 50], turn_cr=[9, 9, 9, 9, 9, 9], close=[10, 900, 10, 10, 400, 10], industry="x"))
_r, _p = monthly.choose(_b, 500, {"MINE"}, {"FLAG": "on NSE's watch list"})
assert _r.symbol == "GOOD" and [s for s, _ in _p] == ["DEAR", "MINE", "FLAG"], (_r, _p)
assert [monthly.restricted(f"Measure (LTASM) - Stage {x}") for x in ("I", "II", "IV")] == [False, True, True] and monthly.restricted("Graded Surveillance Measure - Stage I")
import re  # noqa: E402
import longterm as _lt  # noqa: E402
assert not re.search(_lt.SERIOUS, "capacity addition in hose & braiding, motor winding") and re.search(_lt.SERIOUS, "income tax raid at plant")
assert monthly.choose(_b.assign(turn_cr=1), 500)[0] is None and monthly.choose(_b.drop(columns="strength"), 500)[0] is None  # thinly traded; old file
assert monthly.choose(_b, 500, exclude=["x"])[0] is None and monthly.choose(_b, 5)[0] is None
_rec = monthly.record(pd.DataFrame(dict(date=["2026-12-01"], price=[100.0], now=[110.0])), "2026-12-21", {"2026-12-01": 200, "2026-12-21": 210})
assert round(_rec.ret[0] - _rec.nifty[0], 4) == .05
print("monthly pick ok")

# older NSE filings: operating profit and margin the way Screener defines them; banks (no sales line) are skipped
from data_sync import parse_xbrl  # noqa: E402

_t = lambda k, v, c="OneD": f'<in-bse-fin:{k} contextRef="{c}" unitRef="INR" decimals="-4">{v}</in-bse-fin:{k}>'
_doc = (_t("RevenueFromOperations", 9e9, "FourD") + _t("RevenueFromOperations", 1000000000) + _t("OtherIncome", 20000000) + _t("FinanceCosts", 10000000)
        + _t("DepreciationDepletionAndAmortisationExpense", 30000000) + _t("ProfitBeforeTax", 130000000) + _t("ProfitLossForPeriod", 100000000))
assert parse_xbrl(_doc) == (100.0, 15.0, 15.0, 10.0), parse_xbrl(_doc)
assert parse_xbrl(_t("InterestEarned", 5) + _t("ProfitLossForPeriod", 5)) is None
print("older filings ok")

from breakouts import warning  # noqa: E402
assert warning("box_break", .3, 20) == "weak year · low delivery"
assert warning("box_near", .8, 20) == "" and warning("box_break", .8, 25) == ""
assert warning("line_break", float("nan"), float("nan")) == ""  # a young stock or missing delivery data: no claim
print("breakout warnings ok")

# the phone link: closed until switched on, needs the code, hands out nothing but its own files, stops after too many guesses
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402
from urllib.error import HTTPError  # noqa: E402
from urllib.request import urlopen  # noqa: E402

import phone  # noqa: E402


def _ask(path, code=None):
    try:
        with urlopen(f"http://127.0.0.1:8798{path}", data=code, timeout=10) as r:
            return r.status
    except HTTPError as e:
        return e.code


with tempfile.TemporaryDirectory() as _d:
    phone.STATE, phone.payload, phone.time.sleep = Path(_d) / "phone.json", lambda: dict(ok=1), lambda s: None
    _code = phone.state()["code"].encode()
    assert len(_code) == 8 and not phone.state()["on"] and phone.start(8798)
    assert _ask("/sync", _code) == 403  # off
    phone.save_json(phone.STATE, {**phone.state(), "on": True})
    assert _ask("/") == 200 and _ask("/.env") == _ask("/../.env") == _ask("/data/trades.csv") == 404
    assert _ask("/sync", b"wrong") == 403 and _ask("/sync", _code) == 200
    phone.Link.wrong = phone.MAX_WRONG
    assert _ask("/sync", _code) == 403
    phone.stop()
print("phone link ok")

# the teacher: every sentence gets the numbers it needs, every section it is asked for exists, nothing is said without data
import re  # noqa: E402
import teach  # noqa: E402
teach.demo()
_app, _page = (Path(__file__).with_name("app.py").read_text(encoding="utf-8"), (Path(__file__).parent / "android" / "index.html").read_text(encoding="utf-8"))
_used = set(re.findall(r'how\("(\w+)"', _app + _page))
assert _used and _used <= set(teach.GUIDES), _used - set(teach.GUIDES)
print("teacher ok")

# daily update: a filed quarter counts as missing until the database has it; no-page companies are only dated, never wiped
import duckdb, tempfile  # noqa: E402, E401
import data_sync, screener_refresh as sr  # noqa: E402, E401
_c = duckdb.connect(); _c.execute(data_sync.SCHEMA)
_c.execute("insert into instruments (isin, symbol) values ('1','HAS'),('2','LATE'),('3','NEVER_NEW'),('4','NEVER_OLD')")
_c.execute("insert into quarterly_results (isin, quarter_end) values ('1','2026-09-30'),('2','2026-06-30')")
_c.execute("insert into result_dates (isin, quarter_end, filed) values ('1','2026-09-30',current_date-5),('2','2026-09-30',current_date-50),"
           "('3','2026-09-30',current_date-5),('4','2026-09-30',current_date-50)")
assert set(rising.missing_results(_c).symbol) == {"LATE", "NEVER_NEW"}
_c.execute("insert into daily_market (isin, trade_date, close) select '1', current_date - 9 + n::int, 100 + n from range(10) t(n)")
assert abs(data_sync.price_move(_c, pd.Series({"HAS": str(pd.Timestamp.today().date() - pd.Timedelta(days=4))}))["HAS"] - 109 / 105) < 1e-9
with tempfile.TemporaryDirectory() as _t:
    _old = sr.Q_CACHE, sr.META_CACHE
    sr.Q_CACHE, sr.META_CACHE = Path(_t) / "q.csv", Path(_t) / "m.csv"
    sr._save([dict(symbol="A", mcap=5, fetched="2026-01-01")], [pd.DataFrame(dict(symbol=["A"], quarter_end=["2026-09-30"], sales_cr=[1]))])
    sr._save([], [], ["A", "B"])
    _m, _q = pd.read_csv(sr.META_CACHE).set_index("symbol"), pd.read_csv(sr.Q_CACHE)
    assert _m.mcap["A"] == 5 and _m.fetched["A"] == _m.fetched["B"] != "2026-01-01" and len(_q) == 1
    sr.Q_CACHE, sr.META_CACHE = _old
from bs4 import BeautifulSoup  # noqa: E402
_h = sr.header(BeautifulSoup('<a href="/market/IN05/IN0501/IN050102/IN050102003/" title="Industry">Other Bank</a><ul id="top-ratios"></ul>', "lxml"))
assert _h == dict(sector="Financial Services", industry="Other Bank", pe=None, roce=None, mcap=None)
_n, _fetch, _sv = [], sr.fetch, sr._save  # Screener down: stop after 8 failures in a row instead of asking 50 times
sr.fetch, sr._save = lambda s: _n.append(s) or 1 / 0, lambda *a: None
assert sr.refresh([str(i) for i in range(50)], pause=0, log=lambda *a: None) == 0 and len(_n) == 8
sr.fetch, sr._save = _fetch, _sv
with tempfile.TemporaryDirectory() as _t:  # a first install where Screener named no sector at all
    _old, data_sync.DATA = data_sync.DATA, Path(_t)
    pd.DataFrame(dict(symbol=["HAS"], mcap=[500.0], sector=[None], fetched=[str(pd.Timestamp.today().date())])).to_csv(Path(_t) / "screener_meta.csv", index=False)
    data_sync.load_screener(_c, log=lambda *a: None)
    assert _c.execute("select market_cap_cr from instruments where symbol = 'HAS'").fetchone()[0] == 500
    data_sync.DATA = _old
print("daily update ok")

# tradebooks from other brokers, and half-filled ledger rows
import io, portfolio as _pf  # noqa: E402, E401
def _book(txt):  # noqa: E302
    f = io.BytesIO(txt.encode())
    f.name = "a.csv"
    return _pf.parse_tradebook(f).iloc[0]
_b = _book('My trades,,,,\nsymbol,date,side,qty,price\nTITAN,2026-12-01,BUY,"1,000","₹3,000.50"\n')
assert (_b.qty, _b.price, _b.side) == (1000, 3000.5, "buy")
_b = _book("Stock name,Symbol,ISIN,Type,Quantity,Value,Exchange,Exchange Order Id,Execution date and time,Order status\n"
           "Idea,IDEA,INE2,BUY,9,90,NSE,2,01-12-2026 10:00 AM,Cancelled\nTitan,TITAN,INE1,SELL,2,6000,NSE,1,02-12-2026 10:00 AM,Executed\n")
assert (_b.symbol, _b.price, _b.side, str(_b.date)) == ("TITAN", 3000, "sell", "2026-12-02")
with tempfile.TemporaryDirectory() as _t:
    _old, _pf.LEDGER = _pf.LEDGER, Path(_t) / "l.csv"
    _pf.save(pd.DataFrame([dict(symbol="A", side="buy", date=None, qty=1, price=1), dict(symbol="B", side="buy", date="2026-01-01", qty=1, price=1)]))
    assert list(_pf.load(actions=False).symbol) == ["B"]
    _pf.LEDGER = _old
print("tradebooks ok")

# the published test stands in until this copy's own reaches as far back
from safeio import save_json  # noqa: E402
with tempfile.TemporaryDirectory() as _t:
    _old, rising.DATA = rising.DATA, Path(_t)
    _pub, _own = rising.track_record()
    assert len(_pub) >= 50 and not _own
    save_json(Path(_t) / "backtest.json", [r for r in _pub if r["on"] > "2026"])
    assert rising.track_record() == (_pub, False)
    save_json(Path(_t) / "backtest.json", _pub)
    assert rising.track_record() == (_pub, True)
    rising.DATA = _old
print("track record ok")

"""The phone app's link to this computer: everything the phone shows, sent over your own Wi-Fi and nowhere else.

Off until you switch it on in settings. While the app is open, a small server hands the data to a phone that knows
the code; the phone keeps a copy, so it works anywhere afterwards. The phone app itself is android/index.html.

    python phone.py          # size of what would be sent, without starting anything
"""
import base64
import gzip
import ipaddress
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pandas as pd

import breakouts
import longterm
import monthly
import portfolio
import rising
import teach
from config import DATA, HERE, open_db
from data_sync import adjust_prices
from safeio import read_json, save_json

STATE, PORT = DATA / "phone.json", 8765
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/mono.ttf": ("mono.ttf", "font/ttf"), "/mono-bold.ttf": ("mono-bold.ttf", "font/ttf"),
         "/rising.apk": ("rising.apk", "application/vnd.android.package-archive")}  # nothing else on this computer can be asked for
MAX_WRONG = 30  # wrong codes in a row before the link stops answering until the app is reopened


# ------------------------------------------------------------------ what the phone shows
def _r(x, d=3):
    """A JSON-safe value: rounded, NaN and infinity as null."""
    if x is None or isinstance(x, (str, bool)):
        return x
    if pd.isna(x) or abs(float(x)) == float("inf"):
        return None
    x = round(float(x), d)
    return int(x) if x == int(x) else x


def _csv(name, **kw):
    p = DATA / name
    return pd.read_csv(p, **kw) if p.exists() else pd.DataFrame()


def _market(symbols):
    """-> (names, {symbol: weekly closes for a year}, {symbol: last close as traded}, {symbol: [[quarter, sales, profit], ...]})"""
    c = open_db(wait=20)
    try:
        names = dict(c.execute("select symbol, company_name from instruments").fetchall())
        px = c.execute("""select i.symbol, d.trade_date, d.close from daily_market d join instruments i using (isin)
                          where d.trade_date >= (select max(trade_date) from daily_market) - 700""").df()
        qr = c.execute("""select i.symbol, r.quarter_end, r.sales_cr, r.net_profit_cr from quarterly_results r
                          join instruments i using (isin)""").df()
    finally:
        c.close()
    px = px[px.symbol.isin(symbols)].pivot_table(index="trade_date", columns="symbol", values="close").sort_index()
    raw = px.ffill().iloc[-1]
    px = adjust_prices(px)
    avg = px.rolling(200, min_periods=150).mean()
    weekly = {s: [[_r(v, 1 if v > 100 else 2) for v in px[s].ffill().iloc[::-5][:53][::-1]],
                  [_r(v, 1 if v > 100 else 2) for v in avg[s].iloc[::-5][:53][::-1]]] for s in px}
    more = _csv("screener_q.csv")
    qr = pd.concat([qr, more]) if len(more) else qr
    qr["quarter_end"] = pd.to_datetime(qr.quarter_end)
    qr = qr[qr.symbol.isin(symbols)].drop_duplicates(["symbol", "quarter_end"], keep="last").sort_values("quarter_end")
    quarters = {s: [[f"{t:%b %y}", _r(a, 1), _r(b, 1)] for t, a, b in zip(g.quarter_end, g.sales_cr, g.net_profit_cr)][-9:]
                for s, g in qr.groupby("symbol")}
    return names, weekly, raw, quarters, qr


def _latest_q(qr, symbol):
    """Latest quarter against the same quarter a year before, as position_alerts wants it."""
    d = qr[qr.symbol == symbol].set_index("quarter_end")
    if d.empty or d.index[-1] - pd.offsets.QuarterEnd(4) not in d.index:
        return None
    now, old = d.iloc[-1], d.loc[d.index[-1] - pd.offsets.QuarterEnd(4)]
    yoy = lambda k: (now[k] - old[k]) / abs(old[k]) if old[k] else float("nan")
    return dict(quarter_end=d.index[-1], sales_yoy=yoy("sales_cr"), pat_yoy=yoy("net_profit_cr"))


def payload():
    b, u, lt, bo = _csv("rising_latest.csv"), _csv("universe.csv"), _csv("longterm.csv"), _csv("breakouts.csv")
    if b.empty or u.empty:
        raise RuntimeError("no market data yet: press update data on the computer first")
    asof = pd.Timestamp(b["asof"].iloc[0])
    pos = portfolio.open_positions()
    bs = b.set_index("symbol")
    names, weekly, raw, quarters, qr = _market(set(u.symbol) | set(b.symbol) | set(pos.symbol) | set(lt.get("symbol", [])))

    gates, stocks = None, {}
    for r, lab in zip(u.to_dict("records"), rising.classify(u)):
        e = rising.explain(r, label=lab)
        gates = gates or [dict(name=g["name"], tests=[dict(name=t["name"], fmt=t["fmt"]) for t in g["tests"]]) for g in e["gates"]]
        stocks[r["symbol"]] = dict(l=e["label"], c=_r(r["close"], 2), y=_r(r["ret1y"]), m3=_r(r["ret3m"]),
                                   t=[[_r(t["value"]), _r(t["need"]), int(t["passed"])] for g in e["gates"] for t in g["tests"]])
    for r in b.to_dict("records"):
        s = stocks.setdefault(r["symbol"], dict(c=_r(r["close"], 2), y=_r(r["ret1y"])))
        why = ("a sector hidden by default" if r["industry"] in rising.DEFAULT_EXCLUDE else "one-off or uneven quarters" if r["lumpy"] in (True, "True")
               else "very small company" if (r["market_cap_cr"] or 0) < 300 else None)
        s.update(l=r["status"], d=_r(r["chg1d"], 4), sc=_r(r["score"], 0), parts=[_r(r[k], 0) for k in ("s_size", "s_calm", "s_accum", "s_margin")],
                 i=r["industry"] if isinstance(r["industry"], str) else None, pe=_r(r["pe"], 1), roce=_r(r["roce"], 0), mc=_r(r["market_cap_cr"], 0),
                 tr=_r(r["trigger"], 2), cap=r["capex"] in (True, "True"), new=bool(r["new"]), hid=why, nx=rising.explain(r, label=r["status"])["next"] if r["status"] != "BROKE" else [])
    core = [k for k in longterm.CORE if k in lt]
    for r in lt.to_dict("records"):
        s = stocks.setdefault(r["symbol"], dict(c=_r(r["price"], 2), y=_r(r["past_1y"])))
        s.setdefault("pe", _r(r["pe"], 1))
        s.setdefault("mc", _r(r["mcap"], 0))
        s["lt"] = dict(t=_r(r["tier"]), ok=[int(r[k] in (True, "True")) for k in core], ps=_r(r["ps_rank"], 2), f=_r(r["fscore"]), n=_r(r["n_signals"]),
                       w=[w for w in str(r["warnings"]).split("; ") if w and w != "nan"])
    for s, r in stocks.items():
        r["n"] = names.get(s, "")
        if s in weekly:
            r["p"], r["a"] = weekly[s]
        if s in quarters:
            r["q"] = quarters[s]
    lt_rows, scan, lenders = {r["symbol"]: r for r in lt.to_dict("records")}, {r["symbol"]: r for r in u.to_dict("records")}, longterm._financials() | teach.LENDERS
    for s, r in stocks.items():
        x = lt_rows.get(s)
        if x and s in lenders:
            x["fin"] = True
        r["say"] = teach.lesson(x, scan.get(s), r.get("p", ()), r.get("a", ()), r.get("q", ()), r.get("pe"), r.get("roce"), r.get("mc"))

    mine = []
    for p in pos.itertuples():
        if p.symbol not in raw or pd.isna(raw[p.symbol]):
            continue
        st, last = bs.status.get(p.symbol, "–"), float(raw[p.symbol])
        al = rising.position_alerts(p.buy_price, p.buy_date, last, asof, st, _latest_q(qr, p.symbol))
        mine.append(dict(s=p.symbol, q=_r(p.qty, 2), b=_r(p.buy_price, 2), c=_r(last, 2), stop=_r(p.buy_price * (1 - rising.STOP_PCT), 2),
                         on=str(p.buy_date)[:10], rev=str((pd.Timestamp(p.buy_date) + pd.Timedelta(days=rising.REVIEW_DAYS)).date()), al=al))
        stocks.setdefault(p.symbol, dict(c=_r(last, 2), n=names.get(p.symbol, "")))

    picks, plan, vetoes = monthly.picks(), monthly.plan(), monthly.vetoes()
    index = read_json(monthly.INDEX, {})  # what is already saved: no download while a phone waits
    rec = []
    for p in picks.to_dict("records"):
        w = isinstance(p["symbol"], str)
        rec.append(dict(m=p["month"], on=p["date"], s=p["symbol"] if w else None, p=_r(p["price"], 2), sc=_r(p["score"], 0), sk=p["skipped"] if isinstance(p["skipped"], str) else "",
                        now=_r(raw.get(p["symbol"]), 2) if w else None,  # ponytail: as traded; a split since the pick needs the PC app's adjusted figure
                        ni=_r(index[str(asof.date())] / index[p["date"]] - 1) if p["date"] in index and str(asof.date()) in index else None))

    bt = pd.DataFrame(rising.track_record()[0])
    agg = bt.groupby("status").agg(n=("n", "mean"), median=("median", "mean"), hit=("hit", "mean"), p10=("p10", "mean")) if len(bt) else bt
    h = _csv("rising_history.csv")
    seen = []
    if len(h):
        h = h[h.status != "BROKE"].sort_values("asof").groupby("symbol").agg(on=("asof", "min"), c0=("close", "first"), then=("status", "first"))
        now = bs.close.combine_first(u.set_index("symbol").close)
        seen = [[s, r.on[:10], r.then, bs.status.get(s), _r(now.get(s) / r.c0 - 1)] for s, r in h.sort_values("on", ascending=False).iterrows() if s in now]
    al = read_json(DATA / "alerts.json", {})
    watch = (DATA / "watchlist.txt").read_text().split() if (DATA / "watchlist.txt").exists() else []
    cal = _csv("results_calendar.csv")
    want = set(pos.symbol) | set(watch) | set(b.symbol[b.status.isin(["LEADER", "EMERGING"])])
    cal = cal[cal.symbol.isin(want) & (cal.date >= str(asof.date())) & (cal.date <= str((asof + pd.Timedelta(days=12)).date()))] if len(cal) else cal
    live = bo[bo.grade.isin(["A", "B"])] if len(bo) else bo
    ev = breakouts.evidence()["patterns"]
    return dict(
        asof=str(asof.date()), sent=time.strftime("%d %b %H:%M"), rules=rising.RULES, stop=rising.STOP_PCT, gates=gates, stocks=stocks, mine=mine, watch=watch,
        plan=dict(amount=plan["amount"], share=plan["stock_share"]), picks=rec, proof=monthly.PROOF, bars=[list(x) for x in monthly.PROOF_BARS],
        funnel=read_json(DATA / "funnel.json", {}), core=[longterm.PLAIN[k] for k in core],
        tiers=[dict(n=n, d=d, up=_r(e["doubled"]), lost=_r(e["lost"]), upv=_r(e["doubled_vs"]), five=_r(e["basket5"]["lost"]))
               for n, d, k, _ in longterm.TIERS for e in [longterm.evidence()["round2"]["tiers"][k]]],
        bo=[dict(s=r["symbol"], k=breakouts.SETUP[r["setup"]], g=r["grade"], c=_r(r["close"], 2), tr=_r(r["trigger"], 2), gap=_r(r["gap"]), stop=_r(r["stop"], 2),
                 risk=_r(r["risk"]), t1=_r(r["target1"], 2), w=r["warning"] if isinstance(r.get("warning"), str) else "", pt=r["pattern"]) for r in live.to_dict("records")],
        boev={k: dict(n=v["events"], won=_r(v["won"]), stop=_r(v["stopped"]), vs=_r(v["vs_market"])) for k, v in ev.items()},
        test=[[k, *[_r(r[c]) for c in ("n", "median", "hit", "p10")]] for k, r in agg.iterrows()], seen=seen,
        strong=[[r.symbol, _r(r.strength, 0), vetoes.get(r.symbol, "")] for r in rising.strong(b).head(20).itertuples()],
        teach=dict(say=teach.SAY, good=teach.GOOD, guide=teach.GUIDES, more=teach.MORE),
        news=[[s, i["date"], i["text"], i["url"]] for s, items in al.get("items", {}).items() for i in items], results=cal[["symbol", "date"]].values.tolist() if len(cal) else [])


# ------------------------------------------------------------------ the link
def state():
    """{on, code}: the code is made once and kept, so a phone is paired only once."""
    s = read_json(STATE, {})
    if not s.get("code"):
        s = dict(on=False, code="".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(8)))
        save_json(STATE, s)
    return s


def switch(on):
    save_json(STATE, {**state(), "on": bool(on)})
    start() if on else stop()


def new_code():
    """Forget every paired phone."""
    save_json(STATE, dict(on=state()["on"], code=""))
    return state()["code"]


HOTSPOT = "192.168.137.1"  # what Windows always calls itself on the hotspot it makes


def addresses():
    """This computer's addresses on the networks it is on, the likeliest first. A VPN or a second network can own the default
    route, so one guess isn't enough. (No packet is sent: connect() on UDP only asks which way one would go.)"""
    found = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            found.append(s.getsockname()[0])
        except OSError:
            pass
    try:
        found += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    ok = [a for a in dict.fromkeys(found) if ipaddress.ip_address(a).is_private and not a.startswith(("127.", "169.254."))]
    return [f"{a}:{PORT}" for a in ok]


def firewall():
    """Does Windows let a phone in on the kind of network this computer is on now? -> "ok", "blocked", or None (can't tell)."""
    if os.name != "nt":
        return None
    ps = ("$p=New-Object -ComObject HNetCfg.FwPolicy2;$t=$p.CurrentProfileTypes;$on=$false;"
          "foreach($x in 1,2,4){if(($t -band $x) -and $p.FirewallEnabled($x)){$on=$true}};if(!$on){'ok';exit};"
          "$r=$p.Rules|?{$_.Enabled -and $_.Direction -eq 1 -and ($_.Profiles -band $t) -and $_.ApplicationName -eq $env:RISING_EXE -and $_.Protocol -in 6,256};"
          "if($r|?{$_.Action -eq 0}){'blocked'}elseif($r|?{$_.Action -eq 1}){'ok'}else{'blocked'}")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=20,
                             creationflags=subprocess.CREATE_NO_WINDOW, env={**os.environ, "RISING_EXE": sys.executable}).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out if out in ("ok", "blocked") else None


def allow():
    """Ask Windows (its own yes/no box) to let phones on the same network reach this app, on this one port. Clicking Cancel on
    Windows' first question leaves a rule that blocks the app, and a block beats any permission, so that one is removed."""
    exe = sys.executable.replace("'", "''")
    ps = (f"Get-NetFirewallApplicationFilter -Program '{exe}' -EA SilentlyContinue|Get-NetFirewallRule|?{{$_.Direction -eq 'Inbound' -and $_.Action -eq 'Block'}}|Remove-NetFirewallRule;"
          "Remove-NetFirewallRule -DisplayName 'Rising phone link' -EA SilentlyContinue;"
          + "".join(f"New-NetFirewallRule -DisplayName 'Rising phone link' -Direction Inbound -Action Allow -Program '{exe}' -Protocol {p} -LocalPort {PORT} -RemoteAddress LocalSubnet -Profile Any;"
                    for p in ("TCP", "UDP")))
    code = base64.b64encode(ps.encode("utf-16-le")).decode()
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    f"Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -ArgumentList '-NoProfile','-EncodedCommand','{code}'"],
                   capture_output=True, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)


class Link(BaseHTTPRequestHandler):
    wrong, cache, lock = 0, (None, b""), threading.Lock()
    seen = None  # (when, what happened) the last time a phone reached this computer
    timeout = 20

    def _send(self, body, kind, status=200, **head):
        self.send_response(status)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body)), "Access-Control-Allow-Origin": "*", "Cache-Control": "no-store",
                     **{k.replace("_", "-"): v for k, v in head.items()}}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # the page itself holds no data, so it needs no code
        if self.path == "/hello":  # the phone checks that it can get here at all before asking for the data
            if self.client_address[0] != "127.0.0.1":
                Link.seen = time.time(), "it can reach this computer"
            return self._send(b"rising", "text/plain")
        name, kind = FILES.get(self.path, ("", ""))
        f = HERE / "android" / name
        self._send(f.read_bytes(), kind) if f.is_file() else self._send(b"not here", "text/plain", 404)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        code = self.rfile.read(min(size, 64)).decode("utf-8", "replace").strip().lower()
        s = state()
        if Link.wrong >= MAX_WRONG:
            return self._send(b"too many wrong codes: close Rising on the computer, open it again and try once more", "text/plain", 403)
        if self.path != "/sync" or not s["on"]:
            return self._send(b"the link is off: switch it on in settings on the computer", "text/plain", 403)
        if not secrets.compare_digest(code.encode(), s["code"].encode()):
            Link.wrong += 1
            Link.seen = time.time(), "it typed a wrong code"
            time.sleep(1)
            return self._send(b"wrong code: it is in settings on the computer", "text/plain", 403)
        Link.wrong = 0
        try:
            with Link.lock:  # built once per change of the data, not once per phone
                key = tuple(p.stat().st_mtime for p in sorted(DATA.glob("*.csv")) + sorted(DATA.glob("*.json")) if p != STATE)
                if Link.cache[0] != key:
                    Link.cache = (key, gzip.compress(json.dumps(payload(), separators=(",", ":"), ensure_ascii=False, default=str, allow_nan=False).encode()))
        except Exception as e:
            return self._send(f"the computer couldn't prepare the data: {e}".encode(), "text/plain; charset=utf-8", 500)
        self._send(Link.cache[1], "application/json", Content_Encoding="gzip")
        Link.seen = time.time(), "it copied the data"

    def log_message(self, *a):
        pass


_server = _finder = None


def _answer(sock):
    """A phone looking for this computer sends one small packet to everyone on the network; say who we are. No data, no code."""
    while True:
        try:
            q, who = sock.recvfrom(64)
            if q == b"rising?":
                sock.sendto(b"rising!" + socket.gethostname().encode()[:40], who)
        except ConnectionResetError:  # Windows: an earlier answer didn't arrive
            continue
        except OSError:  # closed by stop()
            return


def start(port=PORT):
    """Answer phones in the background. -> False if the port is taken (another copy of the app already answers)."""
    global _server, _finder
    if _server:
        return True
    ThreadingHTTPServer.allow_reuse_address = False  # Windows would let two servers share the port
    try:
        _server = ThreadingHTTPServer(("0.0.0.0", port), Link)
    except OSError:
        return False
    _server.daemon_threads = True
    threading.Thread(target=_server.serve_forever, daemon=True).start()
    try:
        _finder = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        _finder.bind(("0.0.0.0", port))
        threading.Thread(target=_answer, args=(_finder,), daemon=True).start()
    except OSError:  # typing the address still works
        _finder = None
    return True


def stop():
    """Close the door: nothing on the network can reach this computer through Rising any more."""
    global _server, _finder
    if _finder:
        _finder.close()
        _finder = None
    if _server:
        _server.shutdown()
        _server.server_close()
        _server = None
    Link.wrong = 0


if __name__ == "__main__":
    t = time.time()
    d = json.dumps(payload(), separators=(",", ":"), ensure_ascii=False, default=str, allow_nan=False)
    print(f"{len(d) / 1e6:.2f} MB, {len(gzip.compress(d.encode())) / 1e6:.2f} MB sent, built in {time.time() - t:.0f}s")

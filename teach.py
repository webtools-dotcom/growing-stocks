"""The teacher: reads one stock's real numbers and says in plain words what each part of its page means.

The computer app and the phone app both show what this file writes, so they never explain the same thing differently.
  GUIDES   how to read each section, the same for every stock: (what it is, how to read it, rule of thumb)
  SAY      the sentences; {0}, {1}… are filled with the stock's own numbers. **bold** is the only markup
  lesson() -> {section: [[sentence, sign, numbers…], …]} for one stock. sign: 1 good, -1 a worry, 0 just a fact
Sentences travel to the phone as a name and its numbers, not as text: 2,300 stocks fit in its storage that way.

    python teach.py RELIANCE      # read one stock's lesson in the terminal
"""
import math
import sys

import pandas as pd

from rising import RULES

# ------------------------------------------------------------------ how to read each section
GUIDES = {
    "good": ("Nine questions people ask before trusting a company, answered from this one's own numbers.",
             "Look at what fails before you look at what passes. One bad answer can matter more than five good ones: a company that sells well but can't pay its debt is still in trouble.",
             "A good stock is three things at once: a good business, a price that isn't too high, and a market that has started to agree."),
    "price": ("The solid line is the price over time. The dotted line is the average of the last 200 trading days: it hides the daily noise and shows the real direction.",
              "First look at where the line is: above the dotted line, most people who bought this year are winning. Then look at the dotted line itself: is it rising or falling?",
              "The chart shows what people did with the price. It can't tell you why. The results below tell you why."),
    "why": ("The rule's tests, said in words.",
            "Green passed, red failed. Growth tests come first, then price tests.",
            "Good results with a falling price, or a rising price without good results: both are half a story. Wait until they agree."),
    "gates": ("The exact tests that decide the label. Every stock on NSE takes the same ones.",
              "Each test shows this stock's number next to what the rule needs. One failed growth or trend test is enough to stay off the list.",
              "A label describes today. It isn't an order to buy."),
    "next": ("What would move this stock to a different label.",
             "These are prices and results to watch for. They are not forecasts.",
             "Knowing beforehand what would change your mind is what stops you from deciding in a panic."),
    "steady": ("A score that puts the list in order: bigger, calmer, really being bought to keep, and earning more on each sale.",
               "Each bar is this stock's place among the others on the list. A full bar means it is among the best on that point.",
               "In the tests, the steadiest growers hit the −20% stop far less often than the fastest ones. Boring is often better."),
    "quarters": ("Companies publish their results every three months. Sales are what customers paid. Profit is what was left after all costs.",
                 "Compare the newest bar with the one four bars before it: the same three months, a year apart. Don't compare with the bar right before: many businesses have busy and quiet seasons.",
                 "Look for steps going up, sales and profit together. One tall bar alone is often a one-time thing, like selling land."),
    "numbers": ("How much you pay for the company, and how well it uses its money.",
                "A low P/E isn't automatically good: sometimes it is low because people expect trouble. A high one isn't automatically bad, but it leaves no room for a disappointment.",
                "Compare the P/E with the company's own past and with similar companies, never with a completely different business."),
    "pattern": ("A price shape many people watch, and how that shape ended in 20 years of history.",
                "The trigger is the price it must close above before the shape counts. The stop is where the idea is proven wrong.",
                "On their own, these shapes did worse than an average stock. Use them to learn, not as a reason to buy."),
    "long": ("The same stock, seen by someone who won't touch it for 4–5 years. Different time, different questions.",
             "The group comes from tests on the past: what share of stocks like this doubled, and what share lost money.",
             "Even in the best group, about 1 stock in 6 lost money after 5 years. Owning five of them mattered more than finding the best one."),
    "mine": ("Your own trade in this stock, checked against the two exit rules.",
             "Only two things ask for action: a close 20% below what you paid, or six months passing.",
             "The price you paid means nothing to the market. Ask: would I buy it today, at this price?"),
    # ---- screens that show many stocks
    "month": ("One stock, chosen by a fixed rule and never changed during the month.",
              "Read its reasons, open its page, and see if you agree. If you can't say in one sentence why you want it, the index fund is the answer.",
              "Few decisions, small amounts, written down before you buy."),
    "works": ("The same rule tried on the past, against simply buying everything.",
              "Longer bar = more money made per year in the test. The blue one is the index fund: anything below it wasn't worth the effort.",
              "One good period proves little. That's why the real picks are also recorded here, good or bad."),
    "picks": ("Every past monthly pick and what happened to it, next to the Nifty 500 over the same days.",
              "Compare the two numbers, not just the colour. +5% while the index made +8% is a bad pick.",
              "Judge a rule after 20 picks or more. Before that it is mostly luck."),
    "positions": ("What you own, what you paid, and the price now.",
                  "The percentage is against your own buying price. The label says what the scan thinks today, which may have changed since you bought.",
                  "Losses need bigger gains to repair: −20% needs +25%, −50% needs +100%."),
    "news": ("Official filings and headlines about your stocks from the last two weeks.",
             "Most filings are routine. Read these carefully: auditor leaving, SEBI order, default, promoter shares pledged, results delayed.",
             "Bad news about honesty is worse than bad news about one quarter."),
    "results": ("Dates when companies you follow publish their next results.",
                "The price can jump either way that day, whatever you expected.",
                "Don't buy just before a result. Wait a day and see how the price reacts."),
    "board": ("Every company that passed the growth tests today. Leaders first, then the steadiest.",
              "Read one row like this: name, label, how much more it sold and earned than a year ago, and the price. Steadiness only sets the order.",
              "This list is where research starts. Open a stock and read its page before anything else."),
    "breakouts": ("Stocks near or just above a price they couldn't pass before.",
                  "'To go' is how far the price still has to rise. Far above means you are late. The letter says how such shapes did in the past.",
                  "Exciting charts are the easiest way to lose money. Check the company first."),
    "longterm": ("Stocks grouped by what helped over five years: a low price for the sales, and a healthy business.",
                 "Pick a group, then compare its two numbers: how many doubled, and how many lost money.",
                 "Patience and spreading did more than picking."),
    "themes": ("Which industries hold many growing companies at the same time.",
               "Many names growing together often means real demand behind them, not one lucky company. The percentage is the middle stock's move over three months.",
               "Don't put all your money in one industry: they also fall together."),
    "backtest": ("The labels tried on past results seasons: bought at the results, held for six months.",
                 "The middle result is what a typical stock did. The worst 1 in 10 is what a bad pick feels like.",
                 "A past test is a hint, never a promise."),
    "live": ("Every stock since the day it first appeared here, with nothing removed afterwards.",
             "This is the honest one: the app didn't know the future when it listed them.",
             "Look at the middle result, not at the best one."),
    # ---- sections only the computer has room for
    "snapshot": ("What the company does, and a quick opinion on each side of it from public numbers.",
                 "Each side gets a mark between best and critical. Read the reason beside it, not only the mark.",
                 "If you can't explain to a friend how the company makes money, you don't know what you are buying."),
    "crowd": ("Every dot is another company. The bright mark is this one, the dotted line is what the rule asks for.",
              "Further right is stronger. See if it is really special, or in the middle of the crowd.",
              "A number means little alone. It means something next to the others."),
    "check": ("Up to ten checks on the company's own accounts.",
              "✓ passes, ! is borderline, ✗ fails. The evidence beside each one shows the real figures.",
              "Cash and debt deserve the most trust: profit can be dressed up for a while, cash much less."),
    "cagr": ("Average growth per year over 10, 5 and 3 years, and lately.",
             "Read each row from left to right. Rising numbers mean the company is getting faster. Then compare the profit row with the share price row.",
             "Over many years a price tends to follow profit. If the price grew much faster than profit, you are paying for hope."),
    "safety": ("The usual ways a stock hurts its owners, drawn as one shape.",
               "A full, round shape is safe. Every dent is one named risk; the table beside it gives the reason.",
               "Avoiding one disaster is worth more than finding one winner."),
    "future": ("Growth that hasn't reached the sales figures yet: factories being built, orders already won.",
               "The bars show today's sales and what new plants could add if they run full. Orders are shown as years of sales already booked.",
               "Plans slip. Count it as a possibility, not as money earned."),
    "quality": ("Three questions about the growth: does it keep more of each sale, is the profit real cash, and does it use money well?",
                "Left: the line above the shaded band means better margins than usual. Middle: cash bars should be about as tall as profit bars. Right: above the 15% line is good.",
                "Growth that eats more cash than it brings in has to be paid by loans or by new shares."),
    "pe": ("How much people paid for each ₹1 of yearly profit, through time.",
           "Below its own usual level: cheaper than normal. Far above: a lot of good news is already in the price.",
           "A great company bought too expensive can still be a bad stock for years."),
    "owners": ("What the company owns and owes, and who holds its shares.",
               "Left: is it building? Middle: debt should stay well under the shareholders' money. Right: bars above zero are buyers, below zero are sellers.",
               "Promoters are the founders. When they keep selling, or pledge their shares for loans, find out why."),
    "filings": ("What the company officially told the exchange.",
                "Look for orders, new plants and results. Skip the routine ones.",
                "The company chooses its words. Check the claim against the next results."),
    "compare": ("The same questions asked about two or three companies.",
                "A bigger shape is stronger overall. Look for the side where one is clearly weaker.",
                "Compare companies in the same business: a bank and a factory can't be measured the same way."),
    "race": ("Sales of each company, all starting from 100.",
             "The steeper line grows faster. The right chart shows how much each keeps from ₹100 of sales.",
             "A faster line with falling margins may be buying its growth with discounts."),
}

# ------------------------------------------------------------------ the nine questions: (question, why it matters)
GOOD = {
    "sells": ("Does it sell more every year?", "Everything starts with customers. Profit can rise for a while by cutting costs, but nobody can cut costs forever."),
    "earns": ("Does it make money every year?", "Of the loss-making companies in our 5-year test, 34% lost their buyers money. Among healthy, cheap ones it was 17%."),
    "cash": ("Is the profit real cash?", "Profit is written down when something is sold, even if the customer hasn't paid. Cash is money that really arrived. Over a few years the two should be close."),
    "uses": ("Does it use money well?", "This is ROCE: yearly profit on every ₹100 used in the business. If it is low, growing bigger doesn't make the owners richer."),
    "debt": ("Is its debt small?", "Loans must be paid in bad years too. That is how companies die. Under half of the owners' own money is comfortable."),
    "health": ("Is it healthier than last year?", "This is the F-score: nine yes/no checks on profit, cash, debt and margins. In one study of Indian shares it was the only quality measure of four that separated good from bad."),
    "fair": ("Is the price fair?", "A good company isn't always a good stock. In our 5-year test, strong but expensive companies doubled 5 points less often than others bought the same day. Healthy and cheap ones: 7 to 11 points more often."),
    "agree": ("Does the market agree?", "A price above its 200-day average means buyers have been winning. If it is below, others may know something you don't, or it may just need time."),
    "clean": ("Is it free of warning signs?", "Things like very weak accounts, a crashed price or many new shares raised the chance of losing money in the 5-year test. A few such stocks still became big winners, so read the reason, don't just run."),
}

SAY = {
    # ---- the nine answers
    "sells3": "Sales rose in each of the last 3 years, about **{0}% a year**.",
    "sellsup": "Sales grew about {0}% a year over 3 years, but only {1} of those years were up.",
    "sellsslow": "Sales rise only about {0}% a year. Rising prices in the country alone explain a part of that.",
    "sellsdown": "Sales are smaller than 3 years ago: about **−{0}% a year**.",
    "sellsq": "Only the latest quarter is known: sales {0} against a year ago.",
    "earns": "No loss in the last 4 years.",
    "earnsnew": "Profitable last year, after a loss in {0} of the last 4 years.",
    "loss": "It **lost money** in its latest year.",
    "cash": "For every ₹100 of profit, about **₹{0}** arrived as cash (last 3 years).",
    "cashneg": "It showed a profit, but more cash went out than came in over 3 years. That needs an explanation.",
    "uses": "It earned about **₹{0} a year on every ₹100** it used (average of 3 years). 15 or more is good.",
    "usesneg": "It loses money on what it uses.",
    "debt0": "It has almost no debt.",
    "debt": "For every ₹100 of the owners' money it borrowed **₹{0}**.",
    "health": "**{0} of {1}** health checks passed. 6 or more is healthy.",
    "cheap": "Cheap for its sales: only {0} in 100 stocks cost less. P/E {1}.",
    "fairpe": "Not cheap, not extreme: P/E {0}, and {1} in 100 stocks cost less for their sales.",
    "fairpeonly": "P/E {0}. Under 40 counts as not stretched here.",
    "dear": "Expensive: you pay **₹{0} for each ₹1** of yearly profit. Growth must stay strong to earn that.",
    "nope": "It makes no profit, so there's no P/E to judge. You pay for hope.",
    "agree": "Yes: above its 200-day average and close to its yearly high.",
    "agreehalf": "Partly: above its 200-day average, but {0}% under its yearly high.",
    "agreenot": "No: the price is {0}% below its 200-day average.",
    "clean": "None of the warning signs this app looks for.",
    "warn": "**{0}**.",
    "lender": "Not judged: for a bank, insurer or lender, debt is the raw material, so this check doesn't fit.",
    "unknown": "Not enough data.",
    # ---- the short version
    "bizgood": "**The business looks strong**: {0} of {1} business checks pass.",
    "bizmid": "**The business is mixed**: {0} of {1} business checks pass. Look at the red ones first.",
    "bizweak": "**The business looks weak**: only {0} of {1} business checks pass.",
    "bizlender": "**A lender**: only {0} of the 6 business checks fit banks, insurers and lenders. Judge it by its results below.",
    "pricecheap": "**The price is low** for what it sells.",
    "pricefair": "**The price is normal**, neither cheap nor extreme.",
    "pricedear": "**The price is high.** Even a good company can be a poor stock from here.",
    "pricenone": "**There is no profit to judge the price by.** Whoever buys it is paying for a recovery that hasn't happened yet.",
    "mktyes": "**The market agrees**: the price is above its long-term average and near its yearly high.",
    "mktno": "**The market doesn't agree**: the price is below its long-term average. Find out why before anything else.",
    "mktmid": "**The market is undecided**: the price is above its average but well under its high.",
    # ---- the chart
    "up": "It is in an **uptrend**: the price is {0}% above its 200-day average and the average itself is rising. Buyers have been stronger for months.",
    "upflat": "The price is {0}% above its 200-day average, but the average isn't rising yet. It may be turning up. Too early to be sure.",
    "dip": "The price fell {0}% below its 200-day average while the average still rises. Either a pause, or the start of a real fall. Nobody knows which on that day.",
    "down": "It is in a **downtrend**: {0}% below its 200-day average, and the average is falling. Most people who bought this year are losing money.",
    "noavg": "It is too new, or traded too little, for a 200-day average.",
    "yearup": "₹100 put in a year ago would be **₹{0}** now.",
    "yearflat": "₹100 put in a year ago would be about ₹{0} now: it went almost nowhere.",
    "top": "It is at or very near its highest price in a year. That sounds scary, but strong stocks spend much time there.",
    "under": "It is {0}% under its highest weekly price of the year. To get back there it must rise **{1}%**: falls are harder to repair than they look.",
    "undersmall": "It is {0}% under its highest weekly price of the year. That is a normal pause.",
    "fall": "On the way it once fell **{0}%** from a peak. Ask yourself if you would have kept it that week.",
    "calmrise": "Even its worst fall this year was only {0}%. That is calm.",
    "jump": "One single week made {0}% of its rise from the year's low. Something happened then. Find out what, and whether it can happen again.",
    "slowing": "The last 3 months: {0}, after a strong year. The rise has stopped for now.",
    "faster": "The last 3 months alone: {0}. Most of the move is recent.",
    "turning": "The last 3 months: {0}, after a weak year. It may be recovering.",
    # ---- the quarters
    "salesup": "In {0} it sold **{1}% more** than in the same months a year before.",
    "salesdown": "In {0} it sold **{1}% less** than in the same months a year before.",
    "salesflat": "In {0} it sold about as much as a year before.",
    "profup": "Profit was **{0}% higher** than a year before.",
    "profdown": "Profit was **{0}% lower** than a year before.",
    "proflat": "Profit was about the same as a year before.",
    "profx": "Profit is more than {0} times last year's. That usually means last year was unusually weak, so don't read too much into it.",
    "toprofit": "It turned from a loss a year ago into a **profit**. Good, but one quarter doesn't make a habit.",
    "toloss": "It went from a profit a year ago to a **loss**. Find out why before anything else.",
    "lossless": "It still loses money, but less than a year ago.",
    "lossmore": "It loses more money than a year ago.",
    "keepup": "From ₹100 of sales it now keeps **₹{0}**. A year ago it kept ₹{1}. It is getting better at making money.",
    "keepdown": "From ₹100 of sales it now keeps **₹{0}**. A year ago it kept ₹{1}. More sales, but less left from each.",
    "keepdown2": "From ₹100 of sales it now keeps **₹{0}**. A year ago it kept ₹{1}.",
    "keepsame": "From ₹100 of sales it keeps about ₹{0}, the same as a year ago.",
    "beats": "Sales beat the same months of the year before in **{0} of the last {1}** quarters.",
    "spike": "The latest profit is far above its usual quarter. Check if it came from the business or from something one-time.",
    "other": "The profit is bigger than the sales. That can't come from normal business: probably a sale of something, or income from investments.",
    # ---- numbers
    "pe": "P/E {0}: if profit never grew, it would take **{0} years** of profit to earn back the price.",
    "peown": "That is {0}% {1} its own usual P/E.",
    "nopeq": "No P/E: it made no profit over the last year.",
    "roce": "In its latest year it earned ₹{0} on every ₹100 it uses. {1}",
    "small": "Worth ₹{0} crore: a **small** company. Small ones can grow faster and fall harder, and can be difficult to sell on a bad day.",
    "mid": "Worth ₹{0} crore: a middle-sized company.",
    "big": "Worth ₹{0} crore: a **big** company. Usually calmer, and harder to double.",
    # ---- the rule's tests
    "w_sales": "It sold **{0}% {1}** than in the same three months last year. The rule wants more than {2}%.",
    "w_prof": "Profit is **{0}% {1}** than a year ago. The rule wants more than {2}%.",
    "w_proffast": "Profit is **{0}% higher** than a year ago. It grew faster than sales, so it keeps more of each rupee.",
    "w_strong3": "All 3 of its last 3 quarters were strong. That is steady.",
    "w_strong": "{0} of its last 3 quarters were strong. Enough for the rule.",
    "w_strong1": "Only 1 of its last 3 quarters was strong. One good quarter can be luck.",
    "w_strong0": "None of its last 3 quarters were strong. The rule needs at least {0}.",
    "w_fast": "Sales are growing faster now than two quarters ago.",
    "w_slow": "Growth is slower now than two quarters ago.",
    "w_above": "The price is {0}% above its 200-day average, so the long-term trend is up.",
    "w_below": "The price is {0}% below its 200-day average, so the long-term trend is down.",
    "w_high": "It is at its highest price of the year.",
    "w_near": "It is {0}% below its highest price of the year.",
    "w_far": "It is {0}% below its highest price of the year, further than the rule allows.",
    "w_ran": "It already rose {0}% in a year, so part of the move is behind it.",
    "w_hot": "It already rose {0}% in a year. Stocks this hot hit the −20% stop most often.",
}
# plain words for the warnings of longterm.WARNINGS
WARN = {"weak F-score": "its accounts got weaker on most health checks", "can barely pay interest": "it can barely pay the interest on its loans",
        "falling knife": "the price and the profit are both falling hard", "price crashed 50%+ in a year": "the price halved within a year",
        "already up 150%+ in a year": "it already rose more than 150% in a year", "many new shares": "it issued many new shares, to raise money or buy another company, so each old share owns a smaller part",
        "tiny or penny": "it is tiny or a penny stock, easy to push up and hard to sell", "loss-making": "it makes a loss",
        "on NSE watch list": "NSE has put it on its watch list for unusual price moves"}
FILING = {"nclt": "a case at NCLT, the company court (often a routine merger, sometimes bankruptcy)", "show cause": "a show-cause notice: an authority asks it to explain itself",
          "insolvency": "insolvency: someone may not get paid", "penalt": "a penalty", "resignation of statutory auditor": "its auditor leaving, which always deserves a closer look",
          "default": "a default: a payment it missed, or one it is owed", "winding": "a company being closed down", "adjudicat": "an official ruling", "raid": "a raid"}
# ponytail: insurers and lenders with no sector in screener_meta.csv; drop the list once the update fills their sector
LENDERS = {"HDFCLIFE", "ICICIGI", "JIOFIN", "MFSL", "NIVABUPA", "PIRAMALFIN", "SBILIFE", "STARHEALTH", "TATACAP", "TMB"}


def _warning(x):
    kind, _, what = x.partition("serious filing: ")
    return WARN.get(x, x) if not what else "a recent filing mentions " + FILING.get(what, what)


# ------------------------------------------------------------------ reading one stock
def _ok(*x):
    return all(v is not None and not pd.isna(v) and abs(float(v)) != math.inf for v in x)


def _n(x, d=0):
    """1234.5 -> 1,234 (Indian commas from a lakh up)."""
    s = f"{abs(float(x)):.{d}f}"
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while head:
            parts.insert(0, head[-2:])
            head = head[:-2]
        whole = ",".join(parts + [tail])
    return ("−" if x < 0 and float(s) else "") + whole + ("." + frac if frac else "")


def _p(x):
    return _n(abs(x) * 100)


def _signed(x):
    return ("+" if x > 0 else "−" if x < 0 else "") + _p(x) + "%"


def good(lt, row):
    """-> ([[question, answer 1 yes / 0 partly / -1 no / None unknown, sentence, numbers…], …], short version)"""
    lt, row = lt or {}, row or {}
    g, o = lt.get, []
    add = lambda k, v, s, *a: o.append([k, v, s, *a])
    fin = bool(g("fin")) if g("fin") is not None else False

    if _ok(g("sales_g3"), g("sales_up")):
        x, up = g("sales_g3"), int(g("sales_up"))
        if x < 0:
            add("sells", -1, "sellsdown", _p(x))
        elif x < .07:
            add("sells", 0, "sellsslow", _p(x))
        else:
            add("sells", 1 if up == 3 and x >= .1 else 0, "sells3" if up == 3 else "sellsup", _p(x), *([] if up == 3 else [str(up)]))
    elif _ok(row.get("sales_yoy")):
        add("sells", 0, "sellsq", _signed(row["sales_yoy"]))
    else:
        add("sells", None, "unknown")

    if not _ok(g("profit")):
        add("earns", None, "unknown")
    elif g("profit") <= 0:
        add("earns", -1, "loss")
    else:
        n = int(g("loss_years") or 0)
        add("earns", 0 if n else 1, "earnsnew" if n else "earns", *([str(n)] if n else []))

    for k, key, yes, half, s, bad in (("cash", "cash_conv", .7, .4, "cash", "cashneg"), ("uses", "roce_avg3", 15, 10, "uses", "usesneg")):
        x = g(key)
        if fin:
            add(k, None, "lender")
        elif not _ok(x):
            add(k, None, "unknown")
        else:
            add(k, 1 if x >= yes else 0 if x >= half else -1, bad if x < 0 else s, *([] if x < 0 else [_n(x * 100 if key == "cash_conv" else x)]))
    if fin:
        add("debt", None, "lender")
    elif not _ok(g("de")):
        add("debt", None, "unknown")
    else:
        add("debt", 1 if g("de") < .5 else 0 if g("de") < 1 else -1, "debt0" if g("de") < .02 else "debt", *([] if g("de") < .02 else [_n(g("de") * 100)]))
    if fin:
        add("health", None, "lender")
    elif not _ok(g("fscore"), g("fscore_n")):
        add("health", None, "unknown")
    else:
        add("health", 1 if g("fscore") >= 6 else 0 if g("fscore") >= 4 else -1, "health", _n(g("fscore")), _n(g("fscore_n")))

    pe, ps = g("pe"), g("ps_rank")
    if _ok(g("profit")) and g("profit") <= 0:
        add("fair", -1, "nope")
    elif not _ok(pe):
        add("fair", None, "unknown")
    elif pe >= 40 and not (_ok(ps) and ps <= .4):
        add("fair", -1, "dear", _n(pe))
    elif _ok(ps) and not fin:
        add("fair", 1 if ps <= .4 else 0, *(("cheap", _n(max(1, ps * 100)), _n(pe)) if ps <= .4 else ("fairpe", _n(pe), _n(ps * 100))))
    else:
        add("fair", 0, "fairpeonly", _n(pe))

    av, hi = row.get("vs_avg"), row.get("off_high")
    if not _ok(av):
        add("agree", None, "unknown")
    elif av <= 0:
        add("agree", -1, "agreenot", _p(av))
    else:
        near = not _ok(hi) or hi > RULES["near_high"] - 1
        add("agree", 1 if near else 0, "agree" if near else "agreehalf", *([] if near else [_p(hi)]))

    if not lt:
        add("clean", None, "unknown")
    else:
        w = [x for x in str(g("warnings") or "").split("; ") if x and x != "nan"]
        text = "; ".join(map(_warning, w))
        add("clean", -1 if w else 1, "warn" if w else "clean", *([text[0].upper() + text[1:]] if w else []))

    a = {x[0]: x[1] for x in o}
    biz = [a[k] for k in ("sells", "earns", "cash", "uses", "debt", "health") if a[k] is not None]
    short = []
    if fin:
        short.append(["bizlender", 0, str(len(biz))])
    elif len(biz) >= 3:
        n = sum(x == 1 for x in biz)
        k = 1 if n / len(biz) >= .66 and -1 not in biz[:2] else -1 if n / len(biz) < .34 else 0
        short.append([{1: "bizgood", 0: "bizmid", -1: "bizweak"}[k], k, str(n), str(len(biz))])
    if a["fair"] is not None:
        short.append(["pricenone" if any(x[2] == "nope" for x in o) else {1: "pricecheap", 0: "pricefair", -1: "pricedear"}[a["fair"]], a["fair"]])
    if a["agree"] is not None:
        short.append([{1: "mktyes", 0: "mktmid", -1: "mktno"}[a["agree"]], a["agree"]])
    return o, short


def chart(p, avg):
    """p, avg: weekly closes and 200-day averages for a year, oldest first (None = missing)."""
    v = [float(x) for x in p if _ok(x)]
    if len(v) < 14:
        return []
    o, last = [], v[-1]
    a = [float(x) for x in avg if _ok(x)]
    if len(a) >= 10 and _ok(avg[-1]):
        d, rising = last / a[-1] - 1, a[-1] > a[max(0, len(a) - 10)] * 1.002
        o.append([("up" if rising else "upflat") if d >= 0 else ("dip" if rising else "down"), (1 if rising else 0) if d >= 0 else (0 if rising else -1), _p(d)])
    else:
        o.append(["noavg", 0])
    year = last / v[0] - 1
    if len(v) >= 48:  # a full year of prices, else "a year ago" would be wrong
        o.append(["yearflat" if abs(year) < .05 else "yearup", 0 if abs(year) < .05 else 1 if year > 0 else -1, _n(100 * (1 + year))])
    off = last / max(v) - 1
    o.append(["top", 1] if off > -.03 else ["undersmall", 0, _p(off)] if off > -.1 else ["under", 0 if off > -.15 else -1, _p(off), _n((1 / (1 + off) - 1) * 100)])
    peak, worst = v[0], 0
    for x in v:
        peak = max(peak, x)
        worst = min(worst, x / peak - 1)
    if worst < off - .03 and worst <= -.15:  # not the fall it is in right now: that is said above
        o.append(["fall", 0, _p(worst)])
    elif worst > -.12 and year > .05:
        o.append(["calmrise", 1, _p(worst)])
    low = v.index(min(v))
    rise = last - v[low]
    if len(v) - low > 8 and rise / v[low] > .3:
        big = max(b - c for b, c in zip(v[low + 1:], v[low:]))
        if big > rise * .5:
            o.append(["jump", 0, _n(min(100, big / rise * 100))])
    m3 = last / v[-14] - 1
    if year > .3 and m3 < .02:
        o.append(["slowing", 0, _signed(m3)])
    elif year > .2 and m3 > .1 and m3 > year * .6:
        o.append(["faster", 0, _signed(m3)])
    elif year < -.05 and m3 > .1:
        o.append(["turning", 0, _signed(m3)])
    return o


def quarters(q):
    """q: [["Sep 26", sales, profit], …] in ₹ crore, oldest first."""
    if not q:
        return []
    at = {pd.Timestamp(f"1 {x[0][:3]} 20{x[0][-2:]}"): x for x in q}  # by date: a missing quarter must not shift the comparison
    before = lambda d: at.get(d - pd.DateOffset(years=1))
    d0 = max(at)
    now, old = at[d0], before(d0)
    if not old or not _ok(now[1], old[1]) or old[1] <= 0:
        return []
    o, s = [], now[1] / old[1] - 1
    o.append(["salesflat", 0, now[0]] if abs(s) < .02 else ["salesup" if s > 0 else "salesdown", 1 if s > 0 else -1, now[0], _p(s)])
    pair = [(x, before(d)) for d, x in at.items() if before(d) and _ok(x[1], before(d)[1]) and before(d)[1] > 0]
    if _ok(now[2], old[2]):
        a, b = now[2], old[2]
        if b <= 0 < a:
            o.append(["toprofit", 1])
        elif a <= 0 < b:
            o.append(["toloss", -1])
        elif a <= 0:
            o.append(["lossless" if a > b else "lossmore", 0 if a > b else -1])
        elif a / b > 5:
            o.append(["profx", 0, _n(int(a / b))])
        else:
            o.append(["proflat", 0] if abs(a / b - 1) < .02 else ["profup" if a > b else "profdown", 1 if a > b else -1, _p(a / b - 1)])
        if a > now[1] > 0:
            o.append(["other", -1])
        elif a > 0 and b > 0 and b <= old[1] and now[1] > 0:
            m, k = a / now[1] * 100, b / old[1] * 100
            f = lambda x: _n(x, 1 if x < 10 else 0)
            if abs(m - k) < .5 or f(m) == f(k):
                o.append(["keepsame", 0, f(m)])
            else:
                o.append(["keepup" if m > k else "keepdown" if s > .02 else "keepdown2", 1 if m > k else -1, f(m), f(k)])
        rest = sorted(x[2] for d, x in at.items() if d != d0 and _ok(x[2]))
        if len(rest) >= 5 and rest[len(rest) // 2] > 0 and a > 2.5 * rest[len(rest) // 2] and a <= now[1]:
            o.append(["spike", 0])
    if len(pair) >= 3:
        n = sum(x[1] > y[1] for x, y in pair)
        o.append(["beats", 1 if n >= len(pair) * .75 else -1 if n < len(pair) * .5 else 0, str(n), str(len(pair))])
    return o


def numbers(pe, roce, mc, lt=None):
    o, own = [], (lt or {}).get("pe_own")
    if _ok(pe) and pe > 0:
        o.append(["pe", -1 if pe >= 40 else 0, _n(pe)])
        if _ok(own) and abs(own - 1) >= .1:
            o.append(["peown", 1 if own < 1 else -1 if own > 1.3 else 0, _p(own - 1), "below" if own < 1 else "above"])
    elif _ok((lt or {}).get("profit")) and lt["profit"] <= 0:
        o.append(["nopeq", -1])
    if _ok(roce) and roce > 0:
        o.append(["roce", 1 if roce >= 15 else 0 if roce >= 10 else -1, _n(roce), "That is good." if roce >= 15 else "15 or more would be good." if roce >= 10 else "That is low."])
    if _ok(mc):
        o.append(["small" if mc < 5000 else "mid" if mc < 100000 else "big", 0, _n(mc)])
    return o


def why(t, R=RULES):
    """The rule's tests in words. t: a stock's features as in data/universe.csv."""
    g, o = t.get, []
    add = lambda ok, s, *a: o.append([s, 1 if ok else -1, *a])
    s, p = g("sales_yoy"), g("pat_yoy")
    if _ok(s):
        add(s > R["sales_yoy"], "w_sales", _p(s), "more" if s >= 0 else "less", _p(R["sales_yoy"]))
    if _ok(p):
        if p > 5:
            add(True, "profx", _n(int(p + 1)))
        elif _ok(s) and p > s > 0 and p > R["pat_yoy"]:
            add(True, "w_proffast", _p(p))
        else:
            add(p > R["pat_yoy"], "w_prof", _p(p), "higher" if p >= 0 else "lower", _p(R["pat_yoy"]))
    if _ok(g("streak")):
        n = int(g("streak"))
        add(n >= R["streak"], "w_strong3" if n >= 3 else "w_strong" if n >= R["streak"] else "w_strong1" if n else "w_strong0", *([str(n)] if n == 2 else [str(R["streak"])] if not n else []))
    if _ok(s, g("sales_yoy_2")):
        add(s > g("sales_yoy_2"), "w_fast" if s > g("sales_yoy_2") else "w_slow")
    if _ok(g("vs_avg")):
        add(g("vs_avg") > 0, "w_above" if g("vs_avg") > 0 else "w_below", _p(g("vs_avg")))
    if _ok(g("off_high")):
        x, ok = g("off_high"), g("off_high") > R["near_high"] - 1
        add(ok, "w_high" if x > -.005 else "w_near" if ok else "w_far", *([] if x > -.005 else [_p(x)]))
    if _ok(g("ret1y")) and g("ret1y") >= R["run_up"]:
        hot = g("ret1y") >= R["too_hot"]
        o.append(["w_hot" if hot else "w_ran", -1 if hot else 0, _p(g("ret1y"))])
    return o


def lesson(lt=None, scan=None, p=(), avg=(), q=(), pe=None, roce=None, mc=None):
    """Everything there is to say about one stock.
    lt: its row of data/longterm.csv · scan: its row of data/universe.csv · p, avg: weekly prices and averages ·
    q: its quarters · pe, roce, mc: the figures its page shows. All optional: what is missing is simply not said."""
    row = dict(scan or {})
    if lt and _ok(pe):  # one P/E on the whole page: the one it shows
        lt = {**lt, "pe": pe}
    v = [x for x in p if _ok(x)]
    if row:  # the file has the raw levels; every sentence needs the distance
        row["vs_avg"] = row["close"] / row["dma200"] - 1 if _ok(row.get("dma200")) and row["dma200"] else None
        row["off_high"] = row["off_high"] - 1 if _ok(row.get("off_high")) else None
    elif v and len(avg) and _ok(avg[-1]):
        row = dict(vs_avg=v[-1] / avg[-1] - 1, off_high=v[-1] / max(v) - 1)
    g, short = good(lt, row)
    out = dict(good=g, short=short, price=chart(p, avg), quarters=quarters(q), numbers=numbers(pe, roce, mc, lt), why=why(row) if scan else [])
    return {k: x for k, x in out.items() if x}


def text(item):
    """[sentence, sign, numbers…] -> the plain sentence, still with its **bold**."""
    return SAY[item[0]].format(*item[2:])


# ------------------------------------------------------------------ check + terminal use
def demo():
    import string
    need = {k: 1 + max([int(f) for _, f, *_ in string.Formatter().parse(t) if f] or [-1]) for k, t in SAY.items()}
    ql = [["Sep 25", 100, 10], ["Dec 25", 100, 10], ["Mar 26", 100, 10], ["Jun 26", 100, 10], ["Sep 26", 150, 30]]
    assert [x[0] for x in quarters(ql)] == ["salesup", "profup", "keepup"], quarters(ql)
    assert quarters(ql[1:]) == []                                # the same quarter a year before is missing: say nothing
    assert quarters([["Sep 25", 100, 5], ["Sep 26", 90, -3]])[1][0] == "toloss"
    up = [100 + i for i in range(53)]
    assert [x[0] for x in chart(up, [x - 20 for x in up])][:3] == ["up", "yearup", "top"]
    assert chart(up[::-1], [x + 20 for x in up[::-1]])[0][:2] == ["down", -1]
    half = chart([100] * 40 + [50] * 13, [None] * 53)
    assert ["under", -1, "50", "100"] in half and "fall" not in [x[0] for x in half]   # -50% needs +100%, said once
    g, short = good(dict(fin=False, sales_g3=.2, sales_up=3, profit=10, loss_years=0, cash_conv=1, roce_avg3=22, de=.1, fscore=8, fscore_n=9, pe=60, ps_rank=.9, warnings=float("nan")),
                    dict(vs_avg=.1, off_high=-.02))
    assert [x[1] for x in g] == [1, 1, 1, 1, 1, 1, -1, 1, 1] and [x[0] for x in short] == ["bizgood", "pricedear", "mktyes"], (g, short)
    assert all(x[1] is None for x in good(None, None)[0]) and lesson()["good"]          # nothing known: says so, never guesses
    assert _n(1234567.8) == "12,34,568" and _n(-.2) == "0"
    return need


if __name__ == "__main__":
    if len(sys.argv) < 2:
        demo()
        print("teacher ok")
    else:
        import phone
        s = phone.payload()["stocks"].get(sys.argv[1].upper())
        for k, items in (s or {}).get("say", {}).items():
            print(f"\n{k}: {GUIDES[k][2] if k in GUIDES else ''}")
            for x in items:
                sign, body = (x[1], text(x[2:3] + [0] + x[3:])) if k == "good" else (x[1], text(x))
                print({1: "  + ", 0: "  . ", -1: "  - "}.get(sign, "  ? ") + (GOOD[x[0]][0] + " " if k == "good" else "") + body)

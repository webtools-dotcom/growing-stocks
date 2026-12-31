<div align="center">

# Rising Stocks Terminal

**Find the NSE companies that are really growing, and check any stock tip before you act on it.**

Free, open source, and it runs on your own computer. No account, no subscription, no ads.

**[⬇ Download for Windows](https://github.com/webtools-dotcom/growing-stocks/releases/latest)** ·
[Install on Mac or Linux](#with-python-windows-mac-linux) ·
[Watch the 50-second demo](docs/demo.mp4) ·
[See the test results](#does-it-actually-work-the-proof)

[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![DuckDB](https://img.shields.io/badge/storage-DuckDB-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Data](https://img.shields.io/badge/market%20data-public%20%C2%B7%20no%20keys-2ea44f)](#your-data-and-privacy)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[![Demo: a stock tip is pasted in and checked, then a stock is opened and explained](docs/demo.gif)](docs/demo.mp4)

</div>

### What you can do with it

| | |
|---|---|
| **Check a tip** | Paste a message from a Telegram or WhatsApp group. See how often setups like it reached the target, and how often they hit the stop, over 20 years. |
| **Find growing companies** | About 2,750 NSE companies go in every evening. Around 100 come out: sales and profit up, price agreeing. |
| **Understand any stock** | Type a symbol. Nine questions, answered from the company's own numbers, in words a beginner can follow. |
| **Get one idea a month** | A fixed rule picks one stock, shows its risk, and puts an index fund next to it. |
| **Learn from your own trades** | Import your Zerodha or Groww file. See if you sell winners too early, or hold losers too long. |
| **Take it with you** | An Android app, and a browser page for iPhone, copied over your own Wi-Fi. |

**Why trust it?** You don't have to. Every rule was tested on past data, the results are in the app and
[on this page](#does-it-actually-work-the-proof), including the ideas that failed, and you can run the tests yourself.

> [!IMPORTANT]
> **This is a research tool, not investment advice.** It is not a SEBI-registered advisor and it does not tell
> you to buy or sell anything. Every number here describes the past, and the past does not promise the future.
> You can lose money in the stock market.

---

## Contents

1. [What is this, in one minute](#what-is-this-in-one-minute)
2. [Install and first run](#install-and-first-run)
3. [Your daily routine (10 minutes)](#your-daily-routine-10-minutes)
4. [A tour of the app, screen by screen](#a-tour-of-the-app-screen-by-screen)
5. [On your phone](#on-your-phone)
6. [Updating the app](#updating-the-app)
7. [How a stock gets picked](#how-a-stock-gets-picked)
8. [Does it actually work? The proof](#does-it-actually-work-the-proof)
9. [When to sell: the exit rule](#when-to-sell-the-exit-rule)
10. [Words used in the app](#words-used-in-the-app)
11. [Your data and privacy](#your-data-and-privacy)
12. [Optional extras](#optional-extras)
13. [Common questions and problems](#common-questions-and-problems)
14. [Honest limits](#honest-limits)
15. [For developers](#for-developers)

---

## What is this, in one minute

Most people in India buy shares because of a tip: a Telegram group, a YouTube video, a friend. Then they hold
and hope. The facts you need to do better are all public (daily share prices, quarterly results, company
announcements, what the owners are buying or selling) but they are spread across many websites and hidden in
long tables.

This app collects those public facts every evening and answers one question:

> **Which companies are really growing right now, and is the market starting to notice?**

Three promises it keeps:

| Promise | What it means for you |
|---|---|
| **Proof, not opinion** | Every rule is tested on about three years of past data, and the test comes with the app so you can run it yourself. Rules that failed the test were thrown out. |
| **Nothing hidden** | For every stock you can see which checks it passed, its real numbers next to each limit, and what would change its label. |
| **Runs on your computer** | No account, no subscription, no key needed for market data. Your data stays on your machine. |

---

## Install and first run

### Windows: the installer (easiest)

1. Open the [latest release](https://github.com/webtools-dotcom/growing-stocks/releases/latest) and download
   **Rising-Stocks-Setup.exe** (under "Assets").
2. Double-click it and click **Install**. You don't need Python, git or admin rights. It needs Windows 10 or 11 (64-bit)
   and about 2 GB of free space.
3. Open **Rising Stocks** from the desktop, then click **Update data** at the top right. The first time takes a little over
   an hour, once (see [step 5 below](#with-python-windows-mac-linux)).

**"Windows protected your PC"?** Windows shows this for new apps that haven't paid for a signing certificate. Click
**More info → Run anyway**, but only if you downloaded the file from this GitHub page. The installer is
[built on GitHub from this code](.github/workflows/installer.yml), in the open. If you'd rather not, use the Python way below.

New versions install with the app's own [Update button](#updating-the-app). To remove the app, use Windows **Settings → Apps**. Your trades,
notes and prices stay in `%LocalAppData%\Programs\Rising Stocks\app\data` until you delete that folder.

**Already using a Python copy?** You don't need to switch. If you want to, install, close the app, then copy your old `data` folder
over the one at that path. The installer also replaces an existing "Rising Stocks" desktop shortcut.

### With Python (Windows, Mac, Linux)

You need **Python 3.11 or newer**, about **1 GB of free disk space** and an internet connection.
If you don't have Python, install it from [python.org](https://www.python.org/downloads/) and tick
"Add Python to PATH" during setup.

**Step 1.** Download the app:

```bash
git clone https://github.com/webtools-dotcom/growing-stocks.git
```

(No git? On the GitHub page click **Code → Download ZIP** and unzip it.)

**Step 2.** Go into the folder:

```bash
cd growing-stocks
```

**Step 3.** Install what it needs (one time):

```bash
pip install -r requirements.txt
```

**Step 4.** Make a desktop shortcut (one time, Windows):

```bash
python make_shortcut.py
```

Now double-click **Rising Stocks** on your desktop. The app opens in its own window. Closing the window stops it.
On Mac or Linux, or if you prefer the terminal, run `streamlit run app.py` instead.

**Step 5.** Click **Update data** (top right). The first time, the app builds its own database from public
sources: about 1.5 years of daily prices for every NSE stock and the results of every company that trades enough
(about 1,500). **This takes a little over an hour, once.** Most of that is polite waiting: it reads one company page at a
time. Keep the computer awake and use it as usual. If you quit, the next update continues from where it stopped. After
that, a daily update takes a few minutes, and Rising starts it by itself when you open it.

**Optional, for the full 3-year tests** (a little over an hour, once):

```bash
python data_sync.py backfill 1650
python data_sync.py older-results
```

(Used the Windows installer? Open PowerShell in `%LocalAppData%\Programs\Rising Stocks\app` and write `..\python\python.exe`
instead of `python`.)

The first line fetches older prices. The second (about 45 minutes, and it continues if you stop it) fetches quarterly
results that Screener no longer shows, straight from the companies' NSE filings. Growth compares a quarter with the
same quarter a year earlier, so without them the growth rules can only be tested from December 2024.

---

## Your daily routine (10 minutes)

**In a hurry?** Open **This month** once a month and skip the rest. It's made for exactly that.

If you like to follow along:

1. **After 8 pm India time** (NSE publishes the day's prices around 7), just open Rising: it starts the update by itself
   and you can keep using the app meanwhile. You can also click **Update data**, or switch the automatic start off in
   **Settings**. An update downloads only what is new, so most take a few minutes; the busy weeks when companies publish
   results take longer. Or let Windows do it for you every weekday evening: schedule `daily_update.bat` in Task Scheduler at 7 pm and tick "run task as soon
   as possible after a scheduled start is missed", so a laptop that was off or asleep catches up when it wakes.
2. Open **My stocks**: your open positions, anything that hit the exit rule, red-flag news, what changed on the
   list, and results coming up.
3. Open **Find stocks → Board**: the growing companies, best first.
4. See a name you like? Go to **Check a stock** and type its symbol. Read the snapshot, check *How it was ranked*,
   and look at the growth charts.
5. If you buy, add the trade in **Portfolio** and write down **why** you bought. Each quarter the app checks if
   that reason still holds.

---

## A tour of the app, screen by screen

The app has five places, in a row at the top:

| Place | The question it answers | What's inside |
|---|---|---|
| **This month** | I have some money to invest. What did the rule pick? | One stock, an index fund, and why |
| **My stocks** | Do I need to do anything about what I own? | Today · Watchlist |
| **Find stocks** | Which companies are growing? | Board · Strong growers · Breakouts · Long-term · Themes |
| **Check a stock** | Is this one any good? | Stock · Compare · Filings |
| **Track record** | Does any of this work? | The tests, and a sandbox to try your own rules |

At the top right are **Portfolio** (your trades), **Settings** and **Update data**. Under the logo is the date of the
prices you're looking at. It works on a phone-sized window too: wide tables slide sideways.

*In every screenshot below, the trades and holdings are made-up examples.*

### The labels (you'll see these everywhere)

| Label | In simple words | What to do with it |
|---|---|---|
| **Leader** | Business growing strongly, price near its highs, already up 80–150% in a year | The strongest group in the tests |
| **Emerging** | Growth is speeding up or profit margins are getting wider, and the price has started to agree. Up less than 80% in a year | Earlier stage, similar results in the tests |
| **Wait** | Business is growing but the price hasn't agreed yet | Watch only. The **trigger** is the price it has to close above first |
| **Hot** | Passes everything, but already up more than 150% in a year | The bumpiest group: about half hit the −20% stop in the tests. As a group the strongest, calmest risers still did best in 2024–26 |
| **Broke** | Was on the list yesterday, isn't today | Check why, especially if you own it |

### This month: one stock, once a month

![This month: the stock, the index share, the reasons and the track record](docs/screenshots/month.png)

For people who don't want to follow the market every day. Open it once a month:

- **The stock**: the fast grower with the [strongest calm rise](#strong-growers-the-monthly-picks-list) that you don't
  already own and whose share price fits your money. It shows how many shares, the cost, the price to sell at, the review date, three plain reasons and the main
  risk. It is chosen on the first scan of the month and doesn't change after that.
- **The index fund**: the rest of your money. One stock can halve; an index fund holds hundreds. Choose the split under
  **Change my plan** (it starts at half and half).
- **No stock this month**: if nothing passes at your price, everything goes to the index fund.
- **What you own**: only the stocks that hit the exit rule or are due for the six-month review.
- **How the picks are doing**: every pick is saved and compared with the Nifty 500 over the same days, good or bad.

Stocks where NSE limits trading, or with a serious recent filing, are skipped, and you can see which ones. NSE's first-stage
watch list isn't a reason to skip: a stock can land there just for rising a lot.
It shows what a tested rule picked. It isn't advice, and it never places an order: you decide.

### My stocks

#### Today: what needs your attention

![Today: open positions, their labels and what changed on the list](docs/screenshots/today.png)

- **Open positions**: each stock you still hold, your profit or loss, how far it is from the −20% stop, the
  6-month review date, and a clear signal: *hold*, *review* or *exit*.
- **Thesis health**: the growth check on the day you bought next to the same check today, so you can see if the
  reason you bought is still true.
- **News and red flags**: worrying company announcements and negative headlines for what you hold and watch, from
  the last 14 days. No AI is used for this.
- **Changes since the last scan**, **results coming up** this week, and **watchlist names near their trigger**.

#### Watchlist

Type the symbols you want to follow. It shows each one's label, price, trigger, how far it has to go, and flags like
*triggered*, *dropped off* or *ran too far*.

### Find stocks

#### Board: the whole market, narrowed down

![The board: how many stocks carry each label, then the list, best first](docs/screenshots/board.png)

Every company is checked after the market closes and given a label. A funnel shows how about 2,700 companies
shrink to a list of around 100. Within each label, stocks are sorted by a **steadiness score** (explained
[below](#step-2-sort-by-steadiness)), so the calmest, best-supported names come first.

Filters: label, industries to hide, a **Max price** box (handy for small accounts: about ₹2,500 suits a ₹10,000
account) and **Hide lumpy**, which hides companies whose latest result jumped because of a one-off.

#### Strong growers: the monthly pick's list

![Strong growers: fast-growing companies in order of calm strength](docs/screenshots/strong.png)

Leader, emerging and hot stocks that trade at least ₹2 crore a day, in order of **calm strength**: the past year's price
rise, leaving out the latest month, divided by how much the price moves on a normal day. A steady climb beats the same
rise made in wild jumps. The monthly pick is the first one you can afford that has no warning.

#### Breakouts: chart patterns, checked against 20 years of history

![Breakouts tab: a box setup with its plan and grade](docs/screenshots/breakouts.png)

Many traders buy when the price "breaks out" of a pattern on the chart. This tab finds those patterns on every
stock that trades at least ₹1 crore a day, and then tells you something most chart tips never do: **how this
kind of breakout actually worked out in the past.**

The four patterns it looks for:

| Pattern | What it looks like | How it did in 20 years (109,730 past breakouts, 2006–2026) |
|---|---|---|
| **box** | The price moves sideways in a narrow range for 6+ months, then closes above the top of that range | 57% made money, 17% hit the stop. The steadiest pattern |
| **long base** | A price level the stock touched 3+ times over 3+ years and couldn't close above, then finally does | Half did little (middle result +1%), a few went up a lot, so the average was +23%. Like a lottery |
| **trendline** (weekly) | A falling line joining lower and lower peaks, then a close above it | Lost to the average stock in every test |
| **swing line** (daily) | The same idea on a short daily chart, for quick trades | Lost to the average stock in every test |

**The honest result:** on their own, breakouts did *worse* than simply holding an average stock. The best
group was **grade A**: a box breakout by a company this app already marks as *leader* or *emerging*. 70% made money
and 14% hit the stop, about level with the average stock. That is only 64 cases since 2023, so treat it as a hint,
not a promise. (An earlier version of this page said 86%, from 22 cases. More data brought it down.)

Every setup gets:
- **Grade A, B or C.** A = box + growing company. B = any box, or a long base touched 4+ times (held up better
  than most, but still trailed the average stock). C = everything else.
  Boxes in a stock already up 20%+ over the past 12 months are listed first: they made money 60% of the time
  against 55% for other boxes, and hit the stop less (14% against 18%). It held both before 2018 and after.
- **Trigger**: the closing price that counts as a breakout. **Gap** shows how far away it is ("2% to go") or how
  far above it the price already is ("3% above").
- **Stop**: the closing price where the idea is wrong. It uses the *closing* price on purpose, because brief dips
  during the day trigger too many false exits.
- **Targets 1 and 2**: the typical and the good result of past breakouts of the same kind, not a guess.
- **Reward ÷ risk**: how much you could make compared with how much you could lose.
- **Warnings** (⚠), for two signs that made breakouts do worse. **Weak year**: the stock did worse than half of
  all liquid stocks over 12 months. **Low delivery**: under 25% of the shares traded were really delivered, so it
  is mostly day traders. In a separate test on 55-day breakouts, both kinds trailed the average stock by more than
  2% over the next 40 trading days in recent years (weak year 2018–2026, low delivery since June 2023).

Pick any stock from **Chart a setup** to see the chart with the pattern, trigger, stop and targets drawn on it.
Long bases use a monthly chart and can go back up to 16 years:

![A long base on a monthly chart: the ceiling, the stop and the targets](docs/screenshots/longbase.png)

#### Check a tip

Got a tip in a group? Paste the message as it is. The app reads the stock name, the price (CMP), the buy range,
the stop loss (SL) and the targets, then shows:
- how far each one is from today's price,
- whether there is a real chart pattern on that stock right now, and its grade,
- **how often similar setups reached each target before hitting the stop**, from the 20-year history,
- the tip's lines and the app's own lines on one chart.

![Check a tip: a pasted tip compared with 20 years of similar setups](docs/screenshots/tip.png)

If there is no chart pattern near the price, it says so: the tip may be based on results, news or the sector
instead.

#### Long-term: for money you'll leave alone for 4–5 years

![Long-term: the tested groups and today's stocks in each](docs/screenshots/longterm.png)

The rest of Rising looks about six months ahead. This tab is for long-term money, like a small amount put in every
month and left for years. It answers one question honestly: **what, known on the day you buy, came before a stock
doubling over the next 5 years?**

It was tested on 1,075 NSE companies. Each was judged only on what was public on 30 September of 2017, 2018, 2019,
2020 and 2021, then followed for 5 years: 3,808 cases in all. Every result is compared with stocks bought **on the
same day**, because the year you buy matters enormously (29% of stocks doubled from 2017, 74% from 2019).

| What you did | Doubled in 5 years | Lost money |
|---|---:|---:|
| Bought one stock | 48% | 23% |
| **Split the money equally over 5 stocks** | **68%** | **4%** |
| Split it over 5 stocks that were cheap for their sales | 75% | 3% |

What it found, in plain words:

1. **Spreading your money mattered more than picking.** One stock lost money about 1 time in 5; five stocks, about
   1 time in 25.
2. **The price you pay mattered most.** Stocks that were cheap for their sales (price-to-sales) doubled more often
   than the other stocks bought the same day, in every one of the 5 years.
3. **"Good company" checks on their own did not raise the chance of doubling.** Steady sales, a high return on
   capital and low debt were usually already priced in. They did make a 50% fall a little less likely.
4. **Loss-making companies** lost money most often (34%).
5. **Nothing is a sure thing.** The best odds of a single stock doubling were just under 6 in 10.

The tab has four views. It opens on the list:

- **List**: like the board, but for long-term money. Every stock is placed in the best tested group it belongs to,
  in order of past odds (± = compared with stocks bought the same day):

  | Group | What it means | Doubled in 5 yrs | Lost money | 5 such stocks: lost money |
  |---|---|---:|---:|---:|
  | 1. cheap + healthy + improving | cheap for its sales, F-score 6+ of 9, profitable, pays its interest, 3+ of 5 improving signs | 56% (+11) | 17% (−7) | under 1% |
  | 2. cheap + healthy | the same, with 2 improving signs | 54% (+7) | 17% (−6) | under 1% |
  | 3. cheap | cheap for its sales and profitable | 56% (+8) | 18% (−5) | 2% |
  | 4. fair price | P/E under 40, not already up 100%+ in a year | 54% (+3) | 16% (−4) | 2% |
  | 5. strong but pricey | 4+ good-company checks, but not cheap | 47% (−5) | 19% (0) | 4% |
  | 6. loss-making | made a loss in its latest year | 43% (−1) | 34% (+10) | 10% |

  - **F-score** (Piotroski): 9 yes/no checks that the business got healthier over the last year (profit, cash, return
    on assets, debt, margins, sales per rupee of assets, no new shares). Indian studies report it separating winning
    cheap stocks from value traps.
  - **Improving signs** (5): growth speeding up, profit up 15%+, price above its 200-day average, a strong 12-month
    trend, and a P/E below its own usual level.
  - **Warnings**, shown beside each stock and hidden by default: weak F-score, can barely pay interest, falling knife,
    price crashed 50%+ in a year, already up 150%+ in a year, many new shares, tiny or penny, loss-making. In the
    test, each raised the chance of losing money. Two more are live only (there's no history to test them on):
    NSE's ASM/GSM watch lists, and serious filings (insolvency, forensic audit, SEBI orders, an auditor resigning).

  How this was tested: the rules were chosen on buy years 2017–2020 only, then checked once on hidden years 2021 and
  2022. "Cheap + healthy + improving" beat stocks bought the same day in every training year and in both hidden years,
  mostly by losing less: fewer losses and fewer 50% crashes. In a simulation of ₹1,000 a month from Oct 2017 to Sep 2022,
  spread over 5 stocks a month, every tested group beat random picks (₹60,000 became about ₹2.6 lakh vs ₹2.1 lakh),
  though plain "cheap" ended slightly ahead in that rally. It's a list of groups with better past odds, not a buy list.
- **What the test found**: the chart and tables above, with every check's result.
- **Check a stock**: six yes/no questions anyone can read (Is it selling more every year? Is the profit real cash?)
  with the actual numbers, whether it made a profit in its latest year, where its price sits among today's stocks
  (cheap, middle or expensive), and how past stocks in the same group did.
- **My long-term stocks**: your open positions through the same lens, and how spread out your money is.

Be careful with these numbers: only companies still listed today are in the data (ones that went bust are missing,
which flatters the "cheap" result), and 2017–2026 was a period that favoured cheap and smaller companies.

There is nothing to set up: the scores come with **Update data**, for every company that trades enough to be on the list.
To add the smallest, rarely traded companies too, run this once with the Python version (it continues if you stop it):

```bash
python longterm.py fetch
```

#### Themes: which industries are hot

A map of industries sized by how many growing companies they have, coloured by how their prices moved in the last
3 months. Click a box to zoom in. Many growing companies in one industry usually means real demand behind it.

### Check a stock

**The page teaches while it shows.** At the top, three lines sum up the business, the price and the market. Then nine
questions a good stock should pass (does it sell more every year, is the profit real cash, is the price fair…), each
answered from that company's own numbers. Click one to see why it matters.

Under every chart and table come the same two things: **what it says** about this stock, and **how to read it**, with one
line worth remembering. Once you know them, fold them all with **Settings** → *explain every section in plain words*.
The number of good answers is for learning. It was never tested as a way to pick stocks.

![A price chart, and under it what it says and how to read it](docs/screenshots/price.png)

#### Stock: one company, fully explained

Type any NSE symbol, on the list or not.

![A stock page: the short summary, the nine questions and the company snapshot](docs/screenshots/stock.png)

- **Company snapshot**: what the company actually does, in plain words, and five meters from *Best* to
  *Critical*: business, sector outlook, war and oil risk, things to check before buying, and overall. Each one
  has a short measured reason, for example *"fell 1.1× as much as the market on its 12 worst days"*. These come
  from rules and are always free. If you add an AI key, the AI's view appears next to them and a **≠** marks any
  disagreement.
- **Price chart** with range buttons, and **insider buys and sells marked on the chart** (when owners or
  directors bought or sold shares).

#### How it was ranked: no black box

![The four checks, each shown as a bar against its limit, and what would change the label](docs/screenshots/ranked.png)

The four checks (**growth → speeding up → price trend → how far it already ran**) appear as connected cards.
Each test is drawn as a bar against its limit, so you can see at a glance if it passed easily or only just.
Below them:

- **What would change it**: the exact price that would break the trend, the price that would move it up or down a
  label, and the sales and profit the next quarter must beat.
- **Steadiness score**: how its score was built, piece by piece.
- **Crowd strips**: where this stock sits among all checked stocks on each measure.
- **Label history**: when it carried which label, and at what price.
- **Not on the list?** If a stock wasn't checked at all, it shows which entry condition it failed, with its numbers.

#### The growth story, in pictures

![Growth check, safety radar and fundamentals charts](docs/screenshots/growth.png)

- **10-point growth check** in plain English: are sales growing every quarter, is profit growing faster than
  sales, are margins healthy, is real cash coming in (not just paper profit), return on capital, debt, new
  factories being built, promoter holding, and money owed by customers.
- **Safety radar**: seven common traps drawn as one shape. Every dent is a named risk: the NSE watch list, profit
  not backed by cash, customers paying late, new shares diluting you, insiders selling, one-off profits, and
  shares that are hard to sell.
- **Future growth**: a chart from today's sales to what new factories under construction could add, and the
  **order book** (how many years of work the company has already won).
- **Priced in?** The P/E today against its own usual range over the years, plus PEG.
- **Owners**: how promoter, foreign investor and mutual fund holdings changed each quarter.
- Sales and profit with growth printed on every bar, margins against their 3-year range, cash flow and debt.
- **AI brief** (optional): a plain-English explanation of these charts. See [Optional extras](#optional-extras).

#### Compare: two or three stocks side by side

![Compare up to three stocks on one chart](docs/screenshots/compare.png)

One growth and quality chart, a side-by-side table, and a race of their quarterly sales and margins.

#### Filings: what companies just announced

Important company announcements from the last few days (new capacity, big orders, results, investor presentations),
for names on the board only or for every company.

### Track record: does it work?

![Track record: how each label did, and the rules sandbox](docs/screenshots/scoreboard.png)

How each label did in the past compared with every other stock, season by season, and a live record of every name since
the day it first appeared on the board, good or bad.

The **rules sandbox** on this page has a slider for every limit. Move one, and both today's list and the
3-year test re-run straight away: which stocks join or leave, how each label would have done, and a warning when
too few stocks are left to trust the result. Nothing is saved, so play freely.

A new install starts with 1.5 years of prices, which is too few to test on. Until you load the older data
([two commands](#with-python-windows-mac-linux)), this page shows the test published with the app, and the sliders change
today's list only.

### Portfolio: your own trading record, measured

![Portfolio: positions and what your trades say (example data)](docs/screenshots/portfolio.png)

Click **Portfolio** (top right). Add buys and sells by hand, or import your broker's file: Zerodha's
**tradebook** (xlsx or csv), Groww's **order history**, or any csv with symbol, date, side, quantity and price. Importing the same file twice never creates
duplicates. Your positions are worked out from this list of trades, so a stock you sold disappears from your
positions by itself. Bonus shares and splits are applied automatically from NSE's records, so a 3:2 bonus does
not show up as a fake 60% loss.

Instead of copying your broker's profit-and-loss screen, it answers the questions a broker statement doesn't:

- **Did you follow the system?** For each trade, the label the app would have given the stock *on the day you
  bought it* (same rules, that day's data), and how those picks did compared with your own picks.
- **Discipline**: trades that fell past the −20% stop, and how much holding on cost you. How long you keep
  winners compared with losers. What each stock did *after* you sold it (big gains after selling winners means
  you sell too early).
- **Hidden costs**: estimated taxes and charges as a share of your profit, and how much a typical trade of yours
  must rise just to cover them. Small trades lose a lot to fixed charges.
- **Risk right now**: how much you would lose if every stop were hit, and how big your largest position is.

Want a stock kept out of the portfolio (for example shares you got in an IPO quota)? Add it to the
"Keep out of the portfolio" box. Your trades stay in the `data/` folder on your computer and are never uploaded.

### Settings

Turn the explanations under each section on or off, and connect your phone. Choose an AI provider and paste your own key (optional, see below). Market data never needs a key. It also shows which
version of the app you have.

---

## On your phone

![The phone app: this month, a stock in plain words, its price chart, and the lessons](docs/screenshots/phone.png)

The same app, made for a small screen: the same five places, the same labels, the same numbers and the same explanations
under every section. Any word with a dotted line under it can be tapped to learn what it means. **learn** has short
lessons, every word the app uses, and a button that opens a random stock to practise on.

Your computer still does the work. The phone copies the result over your own Wi-Fi and keeps it, so the Android app works
anywhere afterwards. Trades and settings stay on the computer.

1. On the computer: **Settings** → switch on **let my phone copy the data over Wi-Fi**. If it says Windows is blocking
   the phone, click the button next to it and say yes to Windows.
2. **Android:** install **rising.apk** from the [latest release](https://github.com/webtools-dotcom/growing-stocks/releases/latest),
   or open the address shown in Settings in the phone's browser, tap **sync**, then **Download the app**. Android warns
   about apps from outside the Play Store.
   **iPhone:** open the address in the browser. Your computer has to be on each time you open it.
3. In **sync**, type the code from Settings and tap **get the data**. The Android app finds your computer by itself; you can
   leave the address empty. Sync again whenever you want newer prices.

**"Couldn't reach the computer"?** Go through these in order:

- Rising is open on the computer, and the phone link is switched on in Settings.
- Both are on the **same Wi-Fi**. Mobile data on the phone, or a VPN on either one, can get in the way.
- Settings doesn't say that Windows is blocking the phone. If it does, click the button there.
- College, office and guest Wi-Fi often stop devices from talking to each other. Switch on the phone's **hotspot**,
  connect the computer to it, and sync again. This uses almost no mobile data.

---

## Updating the app

When a new version is published, an **Update to …** button appears at the top right (**Update data** is something else: it
refreshes prices and results). Click it to read what's new, then click **Update now**. The app closes, updates and opens
again by itself. It takes a few minutes, mostly for checking the new version starts on your computer.

- **Your data stays as it is.** Updates only replace the app's own files, never the `data/` folder or `.env`. A copy of your
  trades, notes, watchlist, plan and track record is saved in `data/backups/` first, just in case.
- **If anything goes wrong, the version you had is put back**, and the app tells you why.
- It works whether you used the installer, `git clone` or the ZIP. If you changed the app's own files in a git copy, it stops
  and tells you instead of overwriting them. In a ZIP copy, the replaced files are kept in `data/backups/`.
- Close other Rising windows first.

**Coming from version 1.1.0 or older?** Those don't have the button, so update by hand once. Close the app, then in its folder run
`git pull` and `python -m pip install -r requirements.txt`. If you used the ZIP: download the new one, unzip it to a new
folder, copy your old `data` folder into it (and `.env`, if you have one), run the second command there, then
`python make_shortcut.py` so the desktop shortcut opens the new folder.

---

## How a stock gets picked

### Step 1: four checks

A company has to pass each check in order. It only uses results that were already public and prices up to
that day, so there's no peeking into the future.

```mermaid
flowchart TD
    A["<b>~2,700 listed companies</b>"] --> B["<b>Checked</b><br/>recent results · making a profit<br/>sales ≥ ₹25 Cr a quarter · ₹1 Cr+ traded a day"]
    B --> C(["<b>Growth</b><br/>sales & profit +15% vs a year ago in 2 of the last 3 quarters<br/>latest quarter: sales +20%, profit +25%"])
    C --> E(["<b>Price trend</b><br/>above its 200-day average<br/>within 15% of its 52-week high"])
    E -->|"not yet, but<br/>growth speeding up"| J["<b>WAIT</b><br/>watch · trigger price"]
    E -->|yes| F(["<b>How far it already ran</b><br/>price rise over 1 year"])
    F -->|"under 80%"| D(["<b>Speeding up</b><br/>growth getting faster<br/>or margins widening"])
    F -->|"80–150%"| H["<b>LEADER</b>"]
    F -->|"over 150%"| I["<b>HOT</b><br/>bumpiest ride"]
    D --> G["<b>EMERGING</b>"]
```

### Step 2: sort by steadiness

Inside each label, stocks are sorted by a **steadiness score** from 0 to 100. It has four equal parts, and each
part compares the stock with the others on the list:

| Part | Why it matters |
|---|---|
| **Size** | Small companies fell the hardest in the 2024–25 fall |
| **Calm price** | Stocks with smaller daily swings hit the −20% stop much less often |
| **Buying to keep** | Delivery % going up: more shares bought to hold, not just traded within the day |
| **Margins widening** | The company keeps more profit from each rupee of sales than a year ago |

All the limits live in one place in the code (`rising.RULES`). The scan, the tests, the "How it was ranked" panel
and the sandbox all read from it, so what you see can never be different from what actually decides a label.

---

## Does it actually work? The proof

The rules were tested like this: go back to each month from **June 2023 to June 2026** (37 months),
use only the results and prices public on that date, pick the stocks, and see what happened over the next six
months. That period had a strong rise (the average stock +15% in six months), the 2024–25 small-cap fall, and
the recovery. Prices are adjusted for splits and bonuses, and one-day bad prices are removed.

> [!NOTE]
> **A correction.** Until December 2026 this page claimed the same 3 years, but most companies had no results in the
> database before mid-2023, and growth needs a year-earlier quarter to compare with. So the labels were really tested
> on about 18 months. The missing results have now been added from the companies' own NSE filings and every number
> below re-run. That made June 2023 to November 2024 a fair exam, on months the rules had never seen: leaders and
> emerging stocks still beat the average stock, by 4 points over six months on average, in 15 of 18 months. The
> middle stock among them only roughly matched it: a few big winners made the difference.

**How each label did over the next six months** (bought at every results season):

| Label | Middle result | How many went up |
|---|---:|---:|
| leader | **+11.1%** | 61% |
| emerging | **+10.3%** | 62% |
| hot | +9.8% | 63% (but about half hit the −20% stop along the way, see below) |
| wait | +3.8% | 58% |
| every other profitable, liquid stock | +1.5% | 52% |

*"Middle result" (the median) means half did better and half did worse, so one lucky stock can't pull it up. Each number
is the average of 12 results seasons; single seasons ranged from strong gains to losses (see **Track record**).*

**Does the sorting help? The top 15 growing companies each month, compared with the average stock:**

| How the 15 were chosen | Extra return | How many went up | Hit the −20% stop | Months it beat the market |
|---|---:|---:|---:|---:|
| **Steadiness score** (used now) | **+9.5%** | **66%** | **24%** | **86%** |
| Fastest growth numbers (used before) | +6.8% | 57% | 39% | 81% |
| 15 random growing companies (average of 50 tries) | +4.8% | 55% | 36% | 66% |

Two surprises that changed the app:

1. **Picking the biggest growth numbers was a rough ride.** Huge jumps are often one-offs, or growth from a very small
   starting point. They hit the stop more often than growing companies picked at random. Sorting by steadiness
   doubled the extra return of a random pick and cut the stopped-out trades from more than one in three to one in
   four. It worked in the rise, the fall and the recovery.
2. **Leaders that had already risen more than 150% were a bumpier ride for the same return.** They hit the −20% stop
   48% of the time, compared with 32% for leaders up 80–150%. They get their own **hot** label.

Ideas that were tested and **not used** because they didn't clearly hold up: removing growth jumps above 100%, a strict
"calm price only" filter, stricter or looser growth limits, a cheap P/E or P/S test, switching rules depending on the
overall market, and adding price momentum to the steadiness score (it helped in some periods and hurt in others).
What did work was using a *calm* price rise on its own, for the monthly pick below.

**And one stock a month?** The *This month* rule was replayed with ₹500 a month from January 2024 to December 2026. The
test used each result only after NSE published it, included companies that later disappeared, and counted costs but not
tax. "Middle" and "unlucky" come from 120 imaginary investors who each took one of the top five, over five buying days:

| What they bought | Middle investor, a year | Unlucky 1 in 10 |
|---|---:|---:|
| **Strongest calm rise among growers (used now)** | **+38%** | +19% |
| Steadiest leader or emerging stock (used before) | +26% | +8% |
| Any random stock | −10% | −24% |
| Nifty 500 | +4% | +4% |

Always taking the very first pick made +35%.

Read that with care. This was the best of many rules tried on the same three years, so expect less. About 1 pick in 5 fell
20% or more within six months, 2025 was a losing year for a group of ten, and in 2017–19 the same rule lost about 11% a
year. That is why the tab puts an index fund beside it.

What did **not** work: buying companies whose results look most like past winners did at first. That idea was tested on
160,000 company-months since 2012, and in 2024–26 it lost money.

You can re-run every number yourself. See [For developers](#for-developers).

---

## When to sell: the exit rule

The app suggests one simple rule for what you hold:

> **Sell if the price closes 20% below what you paid. At six months, keep it only if it is still a leader,
> emerging or hot.**

Is that the best rule? Here is the honest test (578 finished trades, every results season since mid-2023; every
rule sells within six months, so they are compared fairly):

| Exit rule | Average | Middle result | How many went up | Worst trade | Worst 10% |
|---|---:|---:|---:|---:|---:|
| Hold six months, no stop | +12.6% | +7.7% | 58% | −56% | −26% |
| **−20% stop, review at six months** (used now) | +11.6% | +5.0% | 54% | **−35%** | **−22%** |
| Sell when quarterly growth breaks | +11.5% | +7.1% | 58% | −56% | −24% |
| Growth break or −20% stop | +10.7% | +4.0% | 54% | −35% | −22% |

**What this means:** the stop is like insurance, and insurance costs something. It gives up about 1 point of
average return, and in exchange your worst trade is −35% instead of −56%. For a small account that can't afford
one big disaster, that's usually worth it. A bigger, well-spread portfolio might prefer to just hold. Selling
when growth breaks is shown as a **warning** on your positions, not an exit, because it made almost no difference
at the same six-month horizon.

---

## Words used in the app

| Word | Meaning |
|---|---|
| **CMP** | Current market price |
| **YoY** | Compared with the same quarter a year ago |
| **QoQ** | Compared with the previous quarter |
| **200-day average** | The average closing price over the last 200 trading days. Above it usually means the trend is up |
| **52-week high** | The highest price in the last year |
| **Trigger** | The closing price a stock must go above before the setup counts |
| **Stop / SL** | The price where you accept you were wrong and sell, to keep the loss small |
| **Margin** | How much of each ₹100 of sales the company keeps as profit |
| **Delivery %** | The share of traded shares that buyers actually took home, rather than buying and selling the same day |
| **P/E** | Share price divided by yearly profit per share. Higher means the market is paying more for each rupee of profit |
| **PEG** | P/E divided by the growth rate. Around 1 or below is often seen as reasonable for a fast grower |
| **Order book** | Work the company has already won but not yet delivered |
| **Promoter** | The founders or main owners of the company |
| **Insider trade** | When promoters, directors or senior staff buy or sell their own company's shares |
| **Split / bonus** | The company gives you more shares. The price drops to match, so your total value stays the same |
| **Median ("middle result")** | Half the results were better and half worse |
| **Backtest** | Testing a rule on past data to see how it would have done |
| **Breakout** | The price closing above a level it couldn't get past before |
| **Lumpy** | A result boosted by a one-off, like selling land, rather than normal business |

---

## Your data and privacy

| Data | Where it comes from | Key needed? |
|---|---|---|
| Prices, volume, delivery % | NSE daily price files (public) | No |
| List of companies, ISIN changes | NSE equity list | No |
| Quarterly and yearly results, balance sheet, cash flow, shareholding | Screener.in company pages | No |
| Announcements, results calendar, insider trades, watch lists, industries | NSE public pages | No |
| News headlines for red flags | Google News RSS | No |
| Older prices for long chart bases (optional) | Upstox historical data | Your free Upstox token |
| AI brief (optional) | The AI provider you choose | Your own key |

- **Everything is saved on your computer** in the `data/` folder. No market data is stored in this repository or
  sent anywhere.
- Public websites are read politely: one request at a time, with pauses. Please respect each site's terms; this
  is for personal research.
- About once an hour while it's open, the app asks GitHub for the number of the newest version. Nothing about you is sent.
- The app itself only opens on your own computer (`localhost`). The one exception is the phone link, if you use it:
- The phone link is **off** until you switch it on. While it's on and Rising is open, a phone on your Wi-Fi that has the
  code can copy the market data and your open positions, never your keys. It isn't encrypted, so use it on your home
  Wi-Fi, not on a public one.
- Files are saved safely (written to a temporary file first, then swapped in), so a power cut in the middle of an
  update can't corrupt them.

---

## Optional extras

### AI brief

Market data never needs a key. If you'd like plain-English explanations, open **Settings**, pick a provider
(**Gemini, Anthropic, OpenAI, Groq or OpenRouter**), paste your own key and press **Test**. The model can be typed
with or without the provider in front (`gemini-3.5-flash` or `gemini/gemini-3.5-flash`); the app adds it.

- The brief reads the company's NSE filings, red-flag announcements, recent news and the app's own numbers, then
  explains the charts, why the company is growing, and what could go wrong, with sources.
- It's cheap: about 5,000 tokens per brief (free tiers work), and it's saved until something changes.
- **It explains; it never picks stocks.**
- Your key is stored in your computer's password store (Windows Credential Manager, macOS Keychain or Linux
  Secret Service). It is never written to a file, never put in the repository, and never shown again after you
  save it. A `.env` file also works (see `.env.example`).

### Longer price history for long bases

The app's own price history starts in 2022, so without extra data a "long base" can be at most about 4.5 years
long. If you have an Upstox account, you can add daily prices back to 2006, and bases of up to 16 years will show
up.

1. Create a free **analytics token** in your Upstox developer account.
2. Put it in a file called `.env` in the app folder: `UPSTOX_ACCESS_TOKEN=your-token`
3. Run this once (about 1.5 hours; if it stops, run it again and it continues):

```bash
python long_history.py
```

The old prices are matched to the app's own prices over the weeks where both exist. If the two sources disagree
for a stock, that stock simply keeps the app's own prices, so bad data can't sneak in.

---

## Common questions and problems

**The update says there's no new data.**
NSE publishes the day's prices in the evening, usually after 7 pm India time. On holidays and weekends there's
nothing new.

**My computer crashed (or I closed the app) during an update.**
Nothing is lost. Click **Update data** again and it continues from where it stopped.

**The first update is slow.**
It reads about 1,500 company pages one at a time, to be polite to the websites. It takes a little over an hour, once. If
it stops because the computer slept, click **Update data** and it continues.

**My phone can't reach the computer.**
See the checklist under [On your phone](#on-your-phone).

**Will it tell me what to buy?**
No. It shows what a tested rule picked and why, with the risks. You decide, and you place your own orders.

**Does it cover BSE or US stocks?**
Only companies listed on NSE.

**Something looks wrong, or I have an idea.**
[Open an issue](https://github.com/webtools-dotcom/growing-stocks/issues). For a wrong number, add the stock's symbol.

**A stock I know is missing from the board.**
Type it under **Check a stock**. If it wasn't checked, the page shows which entry condition it failed (for example
too little trading, or a loss last quarter). If it was checked, *How it was ranked* shows which check it failed.

**A stock fell 50% overnight on my chart.**
That's usually a split or bonus. The app adjusts for these automatically. If you still see one, run the update
again; it re-checks prices against NSE's official files and fixes bad days.

**Do I need to pay for anything?**
No. The AI brief is optional and uses your own key.

---

## Honest limits

So you can judge the evidence fairly:

- **Companies that disappeared are mostly included.** 140 companies left NSE's main list since mid-2022 (mergers,
  buyouts, delistings). The tests include the 124 whose results Screener still has; if one stopped trading during a
  hold, it counts at its last traded price. Companies that left before mid-2022 are still missing. Adding them
  changed the results by only about 0.1 point.
- **Some older results are missing.** The 2021–2023 results come from NSE filings. Companies whose figures there don't
  match Screener's within 5%, and banks, are left out of the early months.
- **Three years is one market cycle.** It includes a rise, a fall and a recovery, but not a long bear market.
- **Old market values are estimated** from today's, scaled by price. New shares issued in between are ignored.
- **Results count from the day NSE shows they were filed** (after 3:30 pm counts as the next day). The tests buy 60
  days after each quarter ends; the 2–5% of companies that hadn't filed by then are left out of that season.
- **Small samples.** Some results (like grade A breakouts, 64 cases) rest on few examples. The app says so where it
  matters.
- The desktop shortcut is Windows-only. The app itself runs anywhere Python does.

---

## For developers

### How it fits together

```mermaid
flowchart TD
    subgraph sources["Public sources"]
        NSE["NSE archives & APIs<br/>prices · filings · insider trades · calendar"]
        SCR["Screener.in<br/>results · balance sheet · shareholding"]
        NEWS["Google News RSS"]
        UP["Upstox (optional)<br/>older daily prices"]
    end
    subgraph local["Your machine"]
        SYNC["data_sync.py<br/>prices, ISIN changes, filings"] --> DB[("data/market.duckdb")]
        SREF["screener_refresh.py<br/>new results"] --> DB
        LH["long_history.py<br/>2006–2022 prices"] --> DB
        DB --> GS["growth_screen.py<br/>point-in-time features"]
        GS --> SCAN["rising.py<br/>RULES · classify · steadiness · scan · backtest"]
        DB --> BO["breakouts.py<br/>box · base · trendline · grades"]
        SCAN --> FILES["data/*.csv · *.json<br/>board · history · breakouts · scoreboard"]
        BO --> FILES
        FILES --> APP["app.py (Streamlit)"]
        FUND["fundamentals.py / insights.py<br/>growth check · safety radar · order book · P/E"] --> APP
        PF["portfolio.py<br/>ledger · positions · trade insights"] --> APP
        BRIEF["brief.py<br/>optional AI brief · red-flag alerts"] --> APP
        VIZ["viz.py<br/>every chart"] --> APP
    end
    NSE --> SYNC
    SCR --> SREF
    SCR --> FUND
    UP --> LH
    NEWS --> BRIEF
```

| File | What it does |
|---|---|
| `app.py` | The Streamlit screens |
| `rising.py` | Rules, labels, the "How it was ranked" explainer, daily update and scan, scoreboard backtest, exit rule |
| `monthly.py` | The one-stock-a-month pick, your plan, and the record against the Nifty 500 |
| `growth_screen.py` | Loads the database; point-in-time growth, trend, volatility and accumulation measures |
| `data_sync.py` | Builds and updates the database from NSE; split adjustment, ISIN-change merging, price checks against NSE, history backfill, actual result filing dates, delisted companies for the tests |
| `screener_refresh.py` | Latest quarters, capex and industry for checked companies (saves every 25 companies, so it can resume) |
| `fundamentals.py` | Full financials per stock and the 10-point growth check |
| `insights.py` | Safety radar, capacity chart, order book, margin range, P/E history, insider trades, rule-based verdicts |
| `brief.py` | Optional AI brief and daily red-flag alerts |
| `portfolio.py` | Trade ledger, tradebook import, bonuses and splits, positions and round trips (FIFO), cost estimates, entry-day labels |
| `breakouts.py` | Box, long base, trendline and swing-line detectors, live scan, grades and plans; results in `breakout_evidence.json` |
| `long_history.py` | Optional one-time download of 2006–2022 daily prices from Upstox, joined onto the app's own prices |
| `longterm.py` | The long-term lens: the long-term lab's checks and groups applied to today's stocks; results in `longterm_evidence.json` |
| `tips.py` | Reads a pasted stock tip (symbol, CMP, buy range, stop, targets) |
| `viz.py` | Every chart and the colour palette |
| `research.py` | The 3-year study behind the labels and the steadiness score |
| `exit_backtest.py` | The exit-rule test |
| `test_rules.py` | Self-checks for the rules, the explainer, price adjustment, the freshness banner, update tracking and the long-history join |
| `installer/` | The Windows installer: [Inno Setup](https://jrsoftware.org/isinfo.php) script and its tests, built by `.github/workflows/installer.yml` |
| `teach.py` | The explanations: how to read each section, and the sentences built from a stock's own numbers. Both apps show these |
| `backtest_evidence.json` | The published 3-year test of the labels: totals per season, shown until your own copy has enough history |
| `phone.py` | What the phone shows, and the link that sends it over your Wi-Fi |
| `android/` | The phone app: one page (`index.html`), a small Android wrapper, and `build.py`, which makes `rising.apk` |
| `updater.py` | One-click app updates: finds a newer release, backs up, installs, checks it starts, or puts the old version back |
| `config.py` / `safeio.py` / `settings.py` | Paths and database access, crash-safe file writing, AI provider and key storage |
| `launch.pyw` / `make_shortcut.py` / `daily_update.bat` | App window, desktop shortcut, scheduled update |

### Re-run the research

Every number in this README can be regenerated on your own machine:

```bash
python research.py
```

```bash
python rising.py backtest
```

```bash
python exit_backtest.py
```

The first time, load the actual result filing dates and the delisted companies (about 30 minutes, once):

```bash
python data_sync.py result-dates 2022-07-01
```

```bash
python data_sync.py delisted
```

```bash
python test_rules.py
```

`research.py` builds the month-by-month data (37 entry dates, about 30 possible signals, the next six months'
return and worst fall for every stock), then compares rule sets and sorting methods across three separate
periods. The breakout grades come from a separate 20-year study of 109,730 breakouts; its results are saved in
`breakout_evidence.json`.

### Releasing a new version

1. Set `VERSION` in `updater.py` to the new number and commit it.
2. Run `python android/build.py` if you have Android Studio (same signing key every time, or phones refuse the update), and
   commit `android/rising.apk`. Then run `python test_rules.py` and `python test_updater.py`.
3. Copy `data/backtest.json` over `backtest_evidence.json` if the test has a new season.
4. Push, then create a **draft** GitHub release tagged `v` + that number, for example `v1.5.0`.
5. Run `gh workflow run installer.yml` (or use the Actions page). It builds the Windows installer, installs and tests it on a clean
   computer, and adds it to the draft.
6. Publish the draft.

The button shows up in everyone's app within about an hour of publishing. Drafts and pre-releases never show it.

### Contributing

Issues and pull requests are welcome. Good contributions:

- New signals, with a point-in-time test in `research.py` showing they work in more than one kind of market.
- Clearer charts for data the app already has.
- Making the data downloads sturdier (NSE changes its pages from time to time).

Please run `python test_rules.py` before opening a pull request, and never commit anything from `data/` or any key.

---

## License

MIT, see [LICENSE](LICENSE). Not connected to NSE, Screener.in, Upstox or any broker.

"""The teacher: reads one stock's real numbers and says in plain words what each part of its page means.

The computer app and the phone app both show what this file writes, so they never explain the same thing differently.
  GUIDES   how to read each section, the same for every stock: (what it is, how to read it, rule of thumb)
  MORE     the same sections explained in full, with an example, for someone who has never seen these words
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
              "Each test shows this stock's number next to what the rule needs. One failed growth test keeps a stock off the list. A failed trend test can leave it as wait: watch only.",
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
    "month": ("One stock, chosen by a fixed rule once a month. It stays the same unless you change your plan.",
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
             "The list picks out worrying words, so some of it is harmless. Read these carefully: auditor leaving, SEBI order, default, promoter shares pledged, results delayed.",
             "Bad news about honesty is worse than bad news about one quarter."),
    "results": ("Dates when companies you follow publish their next results.",
                "The price can jump either way that day, whatever you expected.",
                "Don't buy just before a result. Wait a day and see how the price reacts."),
    "board": ("Every company that passed the growth tests today. Leaders first, then the steadiest.",
              "Read one row like this: name, label, how much more it sold and earned than a year ago, and the price. Steadiness only sets the order.",
              "This list is where research starts. Open a stock and read its page before anything else."),
    "strong": ("Fast-growing companies whose price has climbed strongly and calmly over the past year.",
               "Read from the top. Calm strength is the year's rise divided by the normal daily shaking, so a steady climb beats wild jumps.",
               "This was the best order in the 2024 to 2026 test. It still had losing years, so spread your money and use the stop."),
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
                 "The middle result is what a typical stock did. Compare each label with 'everything else', and look at the bad seasons too.",
                 "A past test is a hint, never a promise."),
    "live": ("Every stock since the day it first appeared here, with nothing removed afterwards.",
             "This is the honest one: the app didn't know the future when it listed them.",
             "Look at the whole list, not at the best one."),
    # ---- sections only the computer has room for
    "snapshot": ("What the company does, and a quick opinion on each side of it from public numbers.",
                 "Each side gets a mark between best and critical. Read the reason beside it, not only the mark.",
                 "If you can't explain to a friend how the company makes money, you don't know what you are buying."),
    "crowd": ("Every dot is another company. The bright mark is this one, the dotted line is what the rule asks for.",
              "Further right is stronger, except in the 1-year run: past +150% a stock is called hot, and those fell more often. See if it is really special, or in the middle of the crowd.",
              "A number means little alone. It means something next to the others."),
    "check": ("Up to ten checks on the company's own accounts.",
              "✓ passes, ~ is borderline, ✗ fails. The evidence beside each one shows the real figures.",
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

# ------------------------------------------------------------------ the long version of each: [(heading, text), …]. **bold** only
MORE = {
    "good": [
        ("what the marks mean", "**✓** means yes. **~** means partly. **✗** means no. **?** means there is not enough data, or the question does not fit. For a bank or an insurer, most business questions do not fit, because borrowed money is a normal part of their work. The count, such as 5 of 8, uses only the questions that got an answer. A ~ does not count as a yes."),
        ("the three groups", "The first six questions are about the **business**: sales, losses, cash, use of money, debt and health. The seventh is about the **price** you pay. The eighth is about the **market**. Is the price above its average of the last 200 trading days? Is it within 15% of its highest price of the year? The ninth lists warning signs."),
        ("an example", "Suppose a company made ₹100 of profit over three years, but only ₹30 arrived as cash. The cash question needs 70 or more for ✓ and 40 or more for ~. So this one gets ✗. The missing ₹70 may be bills that customers have not paid yet."),
        ("a common mistake", "Do not use the count as a score for choosing stocks. A stock with 8 is not proven to be better than one with 6. The app never tested that."),
        ("what to do next in this app", "Open every ✗ and read why it matters. Then look further down the page for the section that shows the same numbers over several years."),
    ],
    "price": [
        ("what each part means", "The **solid line** joins the closing prices. A closing price is the last price of the day. The **dotted line** is the 200-day average: add the last 200 closing prices and divide by 200. That is about ten months of trading. The solid line is green if the price rose over the time shown, and red if it fell. On the computer you can choose from 1 month to 3 years."),
        ("extra marks on the computer", "The small bars at the bottom are **volume**, the number of shares traded that day. A triangle pointing up means an insider bought. A triangle pointing down means an insider sold. An insider is a founder, director or employee of the company. A bigger triangle means more money. If you own the stock, your buying price and your 20% stop are drawn too."),
        ("an example", "Suppose the price is ₹120 and the 200-day average is ₹100. The price is 20% above its average. If the highest price of the year was ₹150, it is also 20% below that high. Both facts are true at the same time."),
        ("a good sign", "The price is above the dotted line, and the dotted line itself is rising. That means buyers have been stronger for months, not only this week."),
        ("a warning sign", "The price is below a falling dotted line. A lower price does not make it cheap, because profit may be falling too."),
        ("a common mistake", "Do not judge by one day."),
    ],
    "why": [
        ("what the sentences cover", "The first lines are about **growth**. Each number compares the latest quarter with the same quarter a year earlier. A quarter is three months. The rule wants sales up more than 20% and profit up more than 25%. A **strong quarter** has both sales and profit up more than 15%. The rule needs at least 2 strong quarters in the last 3."),
        ("the price lines", "The rule wants the price above its **200-day average**, which is the average closing price of about ten months. It also wants the price less than 15% below its highest price of the year. If the stock already rose 80% or more in a year, a line tells you that too."),
        ("an example", "Suppose a company sold ₹100 crore a year ago and ₹130 crore now. Sales are up 30%, so that test passes. Profit went from ₹10 crore to ₹12 crore. That is up 20%, so the profit test fails. One failed growth test is enough to keep the stock off the list."),
        ("a common mistake", "A small miss and a big miss both show as failed. Profit up 24% and profit down 24% are very different companies. Always read the number, not only the mark."),
        ("what to do next in this app", "Look at **the four gates** just below. They show the same tests with the exact number that was needed."),
    ],
    "gates": [
        ("gate 1: growth", "A **quarter** is three months of business. A strong quarter has sales and profit both up more than 15% from the same quarter a year before. The gate needs 2 strong quarters of the last 3, latest sales up more than 20%, and latest profit up more than 25%. Sales must also have risen from the quarter just before in at least 2 of the last 3."),
        ("gate 2: acceleration", "One of two things is enough. Sales are growing faster than two quarters ago, or the **operating margin** is higher than a year ago. That margin is what is left from ₹100 of sales after running costs. A leader does not need this gate."),
        ("gate 3: trend", "The price must be above its 200-day average, which is the average closing price of about ten months. It must also be less than 15% below its highest price of the year."),
        ("gate 4: run-up", "This gate only chooses the name. A rise of 80% to 150% in a year gives **leader**. Less than 80% gives **emerging**. 150% or more gives **hot**."),
        ("when the price test fails", "A stock can pass growth and acceleration but fail the trend. If it rose less than 80% in a year and is still above 60% of its yearly high, it is called **wait**. Wait means watch only."),
        ("reading the bars on the computer", "The filled part is this stock's number. The small upright mark is what the rule needs. If the fill ends just past the mark, a small change could undo the pass."),
    ],
    "next": [
        ("what each line means", "Each line has a price or a result, and the label that would follow. A line about falling below a price shows where the **trend test** would fail. A line about rising shows where a stock would become a leader, or where a wait stock would become emerging. A line about the next results shows the sales and profit needed to keep passing the growth tests."),
        ("where the price comes from", "The app takes two prices. One is the 200-day average, the average closing price of about ten months. The other is 85% of the highest price of the year. The higher of the two is the line the stock must stay above."),
        ("an example", "Suppose the yearly high is ₹200 and the 200-day average is ₹150. 85% of ₹200 is ₹170. ₹170 is higher than ₹150, so ₹170 is the line. A close at ₹165 would fail the test. A leader would then leave the list. An emerging stock could become wait."),
        ("a common mistake", "This price is not your selling price. The app's exit rule for a stock you own uses **your** buying price. It says to sell after a close 20% below it."),
        ("what to do next in this app", "Write down the sales and profit it needs. When the next results come, compare them yourself. The price in the line also moves a little each day, because the average moves."),
    ],
    "steady": [
        ("what each part means", "There are four parts of 25 points each. **Bigger company** uses market value, which is the share price multiplied by all shares. **Calmer price** looks at the size of daily moves over 60 trading days. **Shares taken home** uses delivery: the part of traded shares that buyers kept, not sold the same day. It compares the last month with the last six months. **Margin rising** compares the operating margin with a year ago. That margin is what is left from ₹100 of sales after running costs."),
        ("an example", "Suppose a stock gets 20 for size, 22 for calm, 10 for delivery and 18 for margin. The total is 70 of 100. The 22 means it is calmer than most stocks on the list. The 10 means delivery rose less than for most of the others."),
        ("why it matters", "The app looked back at June 2023 to June 2026. It took the 15 steadiest growing companies each month. 24% of them fell to the 20% stop. For the 15 with the fastest growth numbers it was 39%. This is one period of about three years, so it is useful evidence but not proof."),
        ("a common mistake", "A high score does not mean the price will rise. It also does not decide the label. A score of 40 can still be a leader. The score only sets the order within a label, and it changes when the other stocks on the list change."),
    ],
    "quarters": [
        ("what each part means", "**Sales** is all the money customers were charged. **Net profit** is what is left after every cost, loan interest and tax. Both are in ₹ crore. 1 crore is 1,00,00,000. A percentage beside or above sales compares it with the same period a year earlier. On the computer you can also switch to yearly bars. There, TTM means the last twelve months."),
        ("when results come out", "The quarters end in June, September, December and March. Companies have up to 45 days to publish. After the March quarter they have up to 60 days. So September results can arrive as late as mid November."),
        ("an example", "Suppose sales were ₹100 crore in Sep 2025 and ₹125 crore in Sep 2026. Sales grew 25%. Profit went from ₹10 crore to ₹15 crore, which is up 50%. The company used to keep ₹10 from each ₹100 of sales. Now it keeps ₹12."),
        ("a good sign", "Sales beat the same quarter of the year before again and again, and profit does too. The sentences in this section count how often that happened."),
        ("a warning sign", "Profit jumps while sales stay flat. Costs may have been cut, or something was sold once. Another warning is profit bigger than sales. Normal business cannot do that."),
        ("a common mistake", "A huge percentage can come from a tiny start. Profit going from ₹1 crore to ₹5 crore is up 400%, but it is only ₹4 crore more."),
    ],
    "numbers": [
        ("what each part means", "**P/E** is the share price divided by the yearly profit that belongs to one share. **ROCE** means return on capital employed. It is the yearly profit, before interest and tax, on every ₹100 used in the business. In this app, 15 or more is good and under 10 is low. **Company size** is the share price multiplied by all shares, in ₹ crore. 1 crore is 1,00,00,000."),
        ("the size words", "The app says small under ₹5,000 crore, middle-sized up to ₹1,00,000 crore, and big above that."),
        ("an example", "Suppose a share costs ₹200 and the company earns ₹10 a year for each share. The P/E is 20. If the profit per share grows to ₹20 and the price stays at ₹200, the P/E falls to 10. If the profit falls to ₹5, the P/E becomes 40, although the price never moved."),
        ("a good sign", "ROCE is 15 or more, and the P/E is near or below the stock's own usual level. The sentences here say how far it is from usual, when enough history is known."),
        ("a warning sign", "The P/E is 40 or more and growth is slowing. Buyers paid for fast growth. If it does not come, the price can fall even while the company still makes a profit."),
        ("a common mistake", "No P/E does not mean cheap. It usually means the company made a loss, so there is no profit to divide by."),
    ],
    "pattern": [
        ("the shapes", "A **box** means the price moved sideways for at least 26 weeks, with the top no more than 35% above the bottom. A **long base** is a price it reached 3 or more times over 3 or more years without closing clearly above it. A trendline and a swing line are falling lines drawn across lower and lower peaks."),
        ("what each row means", "**Trigger** is the level it must close above. **To go** is the distance left. **Stop** is the closing price where the idea has failed. **Risk** is the fall from the trigger to the stop. If the price is already above the trigger, risk is counted from the price. **Typical target** is the middle best gain that past shapes of this kind reached. It is not a forecast."),
        ("the grade", "**A** is a box in a company that is also a leader or emerging. **B** is any other box, or a long base touched 4 or more times. **C** is everything else."),
        ("an example", "Suppose the trigger is ₹100 and the stop is ₹85. The risk is 15%. On ₹1,000 that is about ₹150. If you buy at ₹110, the distance to the same stop is ₹25, or about 23%."),
        ("how strong the evidence is", "Of 3,421 past box breakouts, 57% made money. Still, they did about 4 points worse than an average stock over the same time. Grade A was about level with the average stock, but it rests on only 64 cases."),
    ],
    "long": [
        ("what each part means", "The **group** is the best tested group this stock fits. **Price for its sales** compares the value of the whole company with its yearly sales, then ranks it against other stocks. 10 of 100 means only about 10 in 100 are cheaper. Up to 40 counts as cheap. **F-score** is nine yes or no checks. They ask if profit, cash, debt and margins got better over the last year. 6 or more is healthy. 3 or less is a warning."),
        ("an example", "Suppose the group says 56% doubled and 17% lost money. Picture 100 such stocks from the past. About 56 at least doubled in five years. About 17 ended below the buying price. The other 27 ended somewhere between. Nobody can say which kind this stock will be."),
        ("what doubling means", "₹1,000 becoming ₹2,000 in five years is about 15% a year. The path is not smooth. Many stocks that doubled also fell a lot on the way."),
        ("how strong the evidence is", "The test followed 1,075 companies from 2017 to 2021, for five years each. Only companies still listed today are in it. Some that failed are missing, so the results look a little better than real life."),
        ("a common mistake", "Do not mix the two plans. The leader and emerging labels look about six months ahead. This section looks four to five years ahead. A stock can look good in one and poor in the other."),
    ],
    "mine": [
        ("what each part means", "You see how many shares you own, the price you paid, and your gain or loss in percent. The **stop** is 20% below your buying price. The **review** date is 182 days after you bought, which is about six months. If a rule was reached, its message is shown here."),
        ("an example", "Suppose you bought 3 shares at ₹300. You spent ₹900. Your stop is ₹240. If the stock closes at ₹238, the rule says sell. You would lose about ₹186 before charges. If it only touches ₹238 during the day and closes at ₹250, the stop is not reached."),
        ("what happens at six months", "If the stock is still a leader, emerging or hot, the rule says it is fine to keep. If it is not, the rule says exit. These labels describe growing companies whose price is also strong."),
        ("a warning sign", "A message that growth slowed means sales or profit rose less than 15% in the latest quarter. This is only a note, not an exit. In the app's test, selling for this reason alone did not improve results."),
        ("why it matters", "The stop limits most losses, but not all. A price can open far below the stop after bad news. In 578 past trades the worst loss with the stop was still 35%. Without the stop it was 56%. The stop also lowered the average result by about 1 point."),
    ],
    "month": [
        ("how the stock is chosen", "The app starts with fast growers in an uptrend: the **leader**, **emerging** and **hot** labels. It puts them in order of **calm strength**, which means the price rose a lot in a year without wild jumps. It takes the first one, and skips a stock you own, one you cannot afford, one where NSE limits trading, one with a serious recent filing, and one that trades under ₹2 crore a day."),
        ("why a stock that already rose", "It feels late, but in the test these did best. Big buyers build a position over many months, and good results often come several quarters in a row. So a steady climb in a growing company often went on for a while. It does not go on forever: that is what the stop is for."),
        ("your money", "The plan starts at ₹1,000 a month, half for the stock. The rest goes to an **index fund**. That is a fund that owns all the companies of a list, such as the Nifty 500. You can change the amount and the split on the computer. Doing that chooses this month's stock again."),
        ("an example", "Suppose the stock part is ₹500 and one share costs ₹180. You can buy 2 shares for ₹360. The other ₹640 goes to the index fund. The rule says sell if the stock closes below ₹144, which is 20% under ₹180. It also says look again after about six months."),
        ("a warning sign", "The screen says the stock has **changed** since it was picked. It stopped growing or its uptrend broke. If you have not bought it yet, the rule says to use the index fund this month."),
        ("a common mistake", "Do not add more money because the reasons sound good. In the test about 1 pick in 5 fell 20% or more within six months, and one stock a month depends a lot on luck."),
    ],
    "works": [
        ("what was tested", "The app went back to January 2024 and imagined putting in ₹500 every month until December 2026. On each day it used only facts that were public then. Companies that later failed or disappeared were included. Trading costs and slightly worse prices than planned are included. Tax is not. Stocks were sold by the app's own exit rule."),
        ("what each bar means", "The test used many imaginary investors who each took one of the top five stocks every month, on five different days of the month. The **middle investor** did better than half of them: about 38% a year. The **unlucky 1 in 10** made under 19%. Always taking the first pick made 35%. The app's rule before, the steadiest stock, made 26%. The **Nifty 500**, a list of 500 large Indian companies, made about 4%, and random stocks lost money."),
        ("an example", "Suppose ₹10,000 stays invested for one full year. At 38% it becomes ₹13,800. At 19% it becomes ₹11,900. At 4% it becomes ₹10,400."),
        ("when it does not work", "The same test in 2017 to 2019 lost about 11% a year. That was a long bad time for small companies, and random stocks lost money too. In 2025 a group of ten such stocks also ended lower. A bad year or two is normal for this rule, not a sign that it broke."),
        ("a common mistake", "Do not expect 38% a year from now on. This was the best of many rules tried on the same three years, and the best one always looks a little better than it is. Plan for much less."),
    ],
    "picks": [
        ("what each part means", "Each pick shows its month, its name and how much its price changed since it was picked. Beside it is the change of the **Nifty 500** over the same days. The Nifty 500 is a list of 500 large Indian companies, and an index fund can follow it. On the computer you also see the price then, the price now and the **difference** between the two results."),
        ("an example", "Suppose the pick rose 12% and the Nifty 500 rose 5%. The difference is +7 points. Now suppose the pick fell 4% and the Nifty 500 fell 9%. You lost money, but the pick still did 5 points better than the index."),
        ("what this record leaves out", "It shows the price change from the pick date until today. It does not stop at the 20% stop or at the six-month review. Your own result will be different if you bought on another day, sold, or paid charges. Dividends, the cash a company pays to its owners, are not counted either."),
        ("a good sign", "Over many months, more picks beat the index than lose to it, and the average difference is above zero."),
        ("a common mistake", "Do not trust the rule because of one great pick, or drop it because of one bad pick. New picks have also had very little time. Two weeks of price moves say almost nothing."),
    ],
    "positions": [
        ("what each part means", "For each stock you see the number of shares, your buying price, the last price and your gain or loss. The **stop** is 20% below your buying price. The **review** date is 182 days after you bought, about six months. The **label** is what the scan says today. Off board means it is not on the list now."),
        ("the signals", "**Hold** or no alert means no rule was reached. **Exit** means the stock closed 20% or more below your price, or six months passed and it is no longer a leader, emerging or hot. **Review** means six months passed and it still is one. **Warn** means sales or profit grew less than 15% in the latest quarter."),
        ("an example", "Suppose you own 5 shares bought at ₹200. You spent ₹1,000. The last price is ₹230, so the value is ₹1,150. Your gain is ₹150, or 15%. Your stop stays at ₹160. It does not move up when the price rises."),
        ("a common mistake", "Many people sell a stock with a small gain quickly and keep one with a big loss, hoping to get back to zero. The market does not know what you paid. Read the signal, then ask if the reason you bought is still true."),
        ("what to do next in this app", "On the computer, open **portfolio** and write why you bought each stock. The app then compares the growth check on that day with the check today. The gain shown here is before charges and tax."),
    ],
    "news": [
        ("what you see here", "Each line has the stock, the date and the headline. You can open most lines to read the source. On the computer, a **filing** is a notice the company sent to the stock exchange. **News** is a headline from the internet. The list covers stocks you own and stocks on your watchlist."),
        ("how the app chooses", "It searches for worrying words, such as penalty, default, fraud, resignation or pledge. It does not understand the story. So harmless items can appear, and a real problem written in other words can be missed. An empty list does not prove that all is well."),
        ("the words to know", "An **auditor** checks the company's accounts. **SEBI** is the regulator of India's stock market. A **default** is a payment that was not made on time. **Pledged** shares are given as security for a loan. If the loan goes wrong, the lender can sell those shares."),
        ("an example", "Suppose a line says a penalty of ₹20,000 for a late form. For a company earning ₹50 crore a year, that is tiny. Suppose another says the auditor left in the middle of the year. There is no amount in it, but it deserves much more attention."),
        ("what to do next in this app", "Read the original notice, not only the headline. Then open the stock and look at its **safety check** on the computer."),
    ],
    "results": [
        ("what each part means", "Each line has a date and a stock. On that date the company's board meets to approve its results. The list looks about 12 days ahead. It covers stocks you own, your watchlist, and current leaders and emerging stocks. On the computer, **why** shows which of these it is."),
        ("when results come", "The quarters end in June, September, December and March. A quarter is three months. A company has up to 45 days after the end to publish, and up to 60 days after March. So most dates fall before 14 August, 14 November, 14 February and 30 May."),
        ("why it matters", "Results can change a stock's label. They can also move the price a lot in one day. A stop at 20% may not protect you if the price opens much lower the next morning."),
        ("an example", "Suppose people expected profit to rise 40%, and it rises 25%. That is still good growth. But the price can fall, because buyers had already paid for 40%."),
        ("what to do next in this app", "After the date, update the data. Then open the stock and read the sales and profit bars. Check if the label is still the same. A date can also be moved by the company, so confirm it on the NSE website if it matters to you."),
    ],
    "board": [
        ("the labels", "**Leader**: growing fast, and already up 80% to 150% in a year. **Emerging**: growing fast, up less than 80%. **Wait**: growing, but the price is still weak. **Hot**: up 150% or more. **Broke**: it was on the list and has dropped off."),
        ("the main numbers", "**Sales** and **profit** compare the latest quarter with the same three months a year ago. **Steadiness** goes from 0 to 100. It is higher for bigger companies, calmer prices, shares being kept by buyers, and rising margins."),
        ("more columns on the computer", "**1 day** is the last day's price move. **Results** is the quarter the numbers come from. **Capex** says yes if it is spending on new plants or machines. **P/E** is the price divided by yearly profit per share. **1 year** is the price change over a year. **Trigger** is the price a wait stock must close above. **Size** is the value of the whole company in crore. 1 crore is 1,00,00,000."),
        ("an example", "Suppose a row says emerging, sales +35%, profit +60%, steadiness 78. The company sold ₹135 for every ₹100 a year ago, and earned ₹160 for every ₹100."),
        ("what is hidden", "At first you see only leaders and emerging stocks. The list also leaves out oil and gas, energy and IT, companies under ₹300 crore, and those with very uneven quarterly sales. You can change this."),
        ("a common mistake", "A profit rise of 500% is not five times better than 100%. It often means last year was very weak."),
    ],
    "strong": [
        ("who is on this list", "Every company here passed the growth gate: sales up over 20%, profit up over 25%, and at least 2 strong quarters in the last 3. Its price is also above its 200-day average and within 15% of its yearly high. It trades at least ₹2 crore a day, so you can sell when you want to."),
        ("what calm strength means", "The app takes the price rise of the past year and leaves out the latest month, because a very recent jump often falls back. It divides that by how much the price moves on a normal day. More rise with less shaking gives a higher number."),
        ("an example", "Stocks A and B both rose 100%. A moves about 2% on a normal day, so its number is 50. B moves about 4%, so its number is 25. A is higher on the list. The number is only for comparing stocks. It is not a forecast."),
        ("how strong the evidence is", "From 2024 to 2026, holding the ten fast growers with the strongest calm rise made about 26% to 36% a year after costs. The average stock made 5% to 10%. The worst fall on the way was about 29%, and 2025 was a losing year."),
        ("a warning sign", "A stock near the top has often doubled or tripled already, so a fall can be fast. ⚠ means NSE limits trading in it, or a serious filing came recently. NSE also has a first-stage watch list that a stock can join just for rising a lot. Those are not marked here. The monthly pick skips those."),
        ("a common mistake", "Do not buy only the first name because it is number 1. The test worked for the group. A single stock on this list fell 20% or more about 1 time in 5."),
    ],
    "breakouts": [
        ("what each part means", "**Setup** is the shape. A box is at least 26 weeks of sideways prices. A long base is a price it could not pass for 3 or more years. **Trigger** is the price it must close above. **Gap** is the distance still to go, or how far above it already is."),
        ("the grades", "**A** is a box in a company with a leader or emerging label. These labels mean fast growth and a strong price. **B** is another box, or a long base touched 4 or more times. **C** is everything else, and is shown only on the computer."),
        ("more columns on the computer", "**Stop** is the closing price where the idea has failed. **Risk** is the fall down to the stop. **Target 1** is the middle best gain of past cases. **R÷r** is that gain divided by the risk. **Vol ×** compares recent trading with the usual amount. 2 means twice as many shares."),
        ("an example", "Suppose the trigger is ₹100, the stop is ₹88 and target 1 is ₹118. The risk is 12% and the possible gain is 18%. 18 divided by 12 is 1.5."),
        ("a warning sign", "**Weak year** means the stock did worse than half of all actively traded stocks over 12 months. **Low delivery** means buyers kept fewer than 25% of the traded shares. Most were sold again the same day."),
        ("how strong the evidence is", "The app studied 109,730 past breakouts. On their own they did worse than an average stock. Even grade A was only about level, from 64 cases."),
    ],
    "longterm": [
        ("the groups", "Groups 1 to 3 are **cheap for their sales**: the company's total value is low compared with its yearly sales. Group 1 is also healthy, with 3 or more improving signs. Group 2 has 2 signs. Group 3 is cheap and profitable. Group 4 has a fair price. Group 5 is strong but not cheap. Group 6 made a loss."),
        ("what each number means", "**Doubled** is the share of past stocks in the group that at least doubled in five years. **Lost money** is the share that ended lower. The number with + or − compares them with all stocks bought the same day. **F-score** counts nine health checks, and 6 or more is healthy. **P/E** is the price divided by yearly profit per share."),
        ("the improving signs", "There are five. Sales growth is getting faster. Profit rose 15% or more last year. The price is above its 200-day average, the average of about ten months. The 12-month price trend is strong. The P/E is well below its own usual level."),
        ("an example", "In the test, one stock alone lost money in about 23 of 100 cases. Five stocks with equal money lost in about 4 of 100. Suppose you have ₹5,000. The second case is ₹1,000 in each of five."),
        ("how strong the evidence is", "1,075 companies were followed for five years. Some failed companies are missing. Those years were also kind to cheap stocks. So real odds may be lower."),
        ("a common mistake", "Cheap is not enough. Read the **warnings** too. A stock can be cheap because the business is in trouble."),
    ],
    "themes": [
        ("what each part means", "An **industry** is a group of companies in the same kind of business. The number beside it counts its companies on the list today. The **3-month** percentage is the middle one: half of those stocks did better and half did worse."),
        ("the map on the computer", "Each small box is a stock, inside the box of its industry. A bigger industry box means more growing companies. A wait stock gets a smaller box, because its price is still weak. Green means the price rose over three months. Red means it fell. The table below counts the labels and shows **sales yoy**, the middle sales growth against a year ago."),
        ("an example", "Suppose an industry has 5 stocks on the list. Their three-month moves are −4%, +2%, +6%, +9% and +60%. The middle one is +6%. The average would be about +15%, only because of one stock. That is why the app shows the middle."),
        ("a good sign", "Many companies in one industry report growing sales in the same season. The reason may be shared, such as new orders or higher demand. Try to find that reason in their filings."),
        ("a warning sign", "Only one or two names appear, or the price moves are already very large. A big industry will also show more names just because it has more companies."),
        ("a common mistake", "Owning five stocks from one industry is not real spreading. One change in rules, raw material price or demand can hurt all five."),
    ],
    "backtest": [
        ("what was tested", "The app went back to each **results season** since June 2023. That is the time after a quarter ends, when companies publish. It gave out labels using only facts public by then. It pretended to buy all the stocks 60 days after the quarter ended and hold them for about six months."),
        ("what each number means", "The main number is the **middle result**: half of the stocks did better and half did worse. **Everything else** is every other profitable, traded stock without a label. Compare each label with it. On the phone you also see how many stocks went up and the worst 1 in 10. On the computer the bars show each season, and the table under the sliders has the other numbers."),
        ("an example", "Suppose five stocks returned −20%, −5%, +8%, +12% and +90%. The middle result is +8%. The average is +17%, but only one stock did better than that."),
        ("how strong the evidence is", "In the December 2026 test, leaders and emerging stocks had a middle result of about 10% to 11% in six months. Everything else had about 1.5%. That is the average of 12 seasons. Some single seasons were losses. Three years is also only one market period."),
        ("a common mistake", "Most of these stocks did not follow the middle. Around 4 in 10 leaders and emerging stocks still fell. If you try your own rules on the computer, a rule that fits the past perfectly often fails later."),
    ],
    "live": [
        ("what each part means", "Each line is a stock that was on the list at least once. You see the day it was **first seen**, the label it had then and the label it has now. Off board or off the list means it has no label today. The percentage is the price change since the first day. On the computer you also see both prices, and **scans**, the number of days it was on the list."),
        ("an example", "Suppose a stock was first seen at ₹250 and is now ₹220. It shows −12%. It stays in this record even after it leaves the list."),
        ("how to judge it", "The phone shows the middle result and how many stocks are up. On the computer the newest stocks come first, so look through the older ones too. A stock first seen last week has had no time to prove anything. Six months or more says much more."),
        ("a common mistake", "A gain here does not prove the list is good. If the whole market rose 15% in that time, a stock that rose 10% did worse than the market."),
        ("one thing to check", "These prices are not corrected for a **split**. In a split, the company divides each share into smaller ones. One share of ₹500 can become five of ₹100. It looks like a fall of 80%, but owners lost nothing. If you see a sudden huge loss, open the stock's own chart, which is corrected."),
    ],
    "snapshot": [
        ("what each part means", "The description says what the company makes or sells. **Oil-price link** says how much oil prices can change its costs or demand. The app guesses this mainly from the industry. The two bars compare this stock with the market on the market's 12 worst days since 2023."),
        ("the five marks", "**Business** uses the growth check. **Sector outlook** looks at sales growth and prices of other companies in the industry. **War and oil risk** uses the oil link, exports, defence work and those 12 bad days. Here, best means little exposure. **Before buying** uses the safety check. **Overall** is the average of the others."),
        ("the scale", "The six steps are best, good, average, bad, worse and critical. If you added an AI key, the marks come from the AI, with the app's own rules beside them. **≠** means the two do not agree."),
        ("an example", "Suppose the market fell 3% on average on its 12 worst days, and this stock fell 4.5%. That is 1.5 times the market. A holding of ₹1,000 lost about ₹45 on such a day, against ₹30 for the market."),
        ("a common mistake", "An overall mark of good can hide one bad part. Read the weakest mark first. The app names it. These marks are quick opinions from fixed rules. They were not tested as a way to pick stocks."),
    ],
    "crowd": [
        ("what each strip means", "There are six strips. **Sales growth** and **profit growth** compare the latest quarter with a year ago. **Margin change** is how many more or fewer rupees it keeps from ₹100 of sales after running costs. **Price vs 200-day average** compares the price with its average of about ten months. **From 52-week high** is the distance below the highest price of the year. **1-year run** is the price change in a year."),
        ("how to read a dot", "Only the place from side to side matters. The height of a dot has no meaning. Dots are spread up and down so they do not cover each other. **Beats 80%** means this stock's number is higher than that of 80% of the scanned stocks. An arrow means the real number is beyond the edge of the strip."),
        ("an example", "Suppose the sales strip says +45%, beats 88%. The dotted line stands at +20%. The stock passes the rule, and only about 12 in 100 scanned companies grew sales faster."),
        ("a warning sign", "The last strip is different. Far to the right is not always better. A stock up 150% or more in a year gets the label hot. In the tests, 48% of such stocks fell to the 20% stop. For those up 80% to 150% it was 32%."),
        ("a common mistake", "The dots are not all listed companies. They are the ones that passed the first checks: a profit, enough sales and enough trading."),
    ],
    "check": [
        ("sales and profit", "**Sales growing** needs all of the last 4 quarters up more than 10% from a year before. **Profit faster than sales** asks if profit grew more than sales in the last 12 months. **Margins expanding** asks if it keeps more from ₹100 of sales after running costs. **Core business** wants other income, such as interest, under 20% of profit before tax."),
        ("cash, return and debt", "**Cash backs the profit** wants at least ₹80 of cash for every ₹100 of profit over 3 years. **Return on capital** wants ROCE of 15% or more, and not lower than before. ROCE is the yearly profit on every ₹100 used. **Debt under control** wants loans below half of the shareholders' own money."),
        ("the other three", "**Building capacity** looks for new plants and machines. **Promoters holding on** checks that the founders' share did not fall by more than half a point in a year. **Customers paying on time** uses debtor days, the average wait for payment. A rise of up to 10 days passes."),
        ("the marks", "**✓** is a pass. **~** is borderline. **✗** is a fail. A dot means the check has nothing to judge, so it is left out of the count."),
        ("an example", "Suppose cash is ₹45 crore and profit is ₹100 crore over 3 years. That is 45%. A pass needs 80%, and borderline needs 50%. So it is a fail."),
        ("a common mistake", "For a bank or lender, some checks do not fit, because lending and borrowing are its business."),
    ],
    "cagr": [
        ("what each part means", "**Compounded growth** is the steady yearly rate that would lead from the first number to the last. The real years were not so even. **10y**, **5y** and **3y** are the last ten, five and three years. **Latest** is the last twelve months for sales and profit, and the last year for the other two rows. A dash means there is no figure."),
        ("the last row", "**Return on equity** is the yearly profit on every ₹100 that belongs to the shareholders. It is a level, not a growth rate. So 18% in each column means it stayed equally good."),
        ("an example", "Suppose sales were ₹100 crore and grew 10% a year for three years. They become ₹110, then ₹121, then about ₹133 crore. That is 33% in total, not 30%, because each year grows on top of the last."),
        ("a good sign", "Profit grows a little faster than sales over 10, 5 and 3 years. Return on equity stays around 15% or more."),
        ("a warning sign", "Sales grew 20% a year but profit only 5%. The company sells more but earns little from it. Also be careful if the latest figure is far above all the others. It may be one unusual year."),
        ("a common mistake", "A very bad first year makes later growth look wonderful. If profit was ₹1 crore five years ago and ₹10 crore now, that is about 58% a year. Look at the yearly bars to see where it started."),
    ],
    "safety": [
        ("the first four risks", "**Exchange watch** asks if NSE has put the stock under extra supervision for unusual moves. **Cash backs profit** compares cash received with profit over three years. **Customers pay** checks if the wait for payment is getting longer. **No dilution** checks for new shares. New shares mean each old share owns a smaller part of the company."),
        ("the other three", "**Promoters not selling** looks at trades by the founders in the last 12 months. **Profit from core** checks that profit comes from the real business, not from interest or one-time income. **Easy to trade** looks at how much money changes hands on a normal day. ₹5 crore or more gets the full score."),
        ("the scores", "Each risk gets 0 to 100, and 100 is safe. 70 or more is green. 40 to 69 is amber. Under 40 is red and is named as a **weak spot**. One weak spot turns the whole shape red. If data is missing, the score is usually 60. That means unknown, not safe."),
        ("an example", "Suppose a stock trades ₹20 lakh a day. That scores only 15. On a bad day there may be few buyers, so you may have to accept a much lower price or wait."),
        ("a common mistake", "A full shape does not mean the price cannot fall. It means these seven known problems were not found. It says nothing about a high price or a weak market."),
    ],
    "future": [
        ("the plant chart", "The first bar is sales of the last 12 months. The second is what new plants could add. The third is both together. The app takes the money spent on plants that are not ready yet. It multiplies this by the sales that each ₹1 of finished plant brings today."),
        ("an example", "Suppose finished plants are worth ₹100 crore and bring ₹300 crore of sales. That is ₹3 for each ₹1. If ₹50 crore of new plant is being built, it could add ₹150 crore. Sales could then reach ₹450 crore. This needs full plants and enough customers."),
        ("the order book", "An **order book** is work already won but not yet delivered. If orders are ₹600 crore and yearly sales are ₹300 crore, the dial shows 2.0 years. One year or more is shown in green. **Order wins** are single new orders the company announced, by date and value."),
        ("how sure the numbers are", "The app finds the order book by searching the company's documents. It can miss one, or find an old one. Open the link and check the date. If a chart is missing, it may only mean that nothing was found."),
        ("a warning sign", "Plants stay under construction for years while debt rises. Or the order book grows but sales do not. The work may be late."),
        ("a common mistake", "Orders are not profit. A company can win a big order at a price so low that it earns almost nothing."),
    ],
    "quality": [
        ("operating margin", "This is what is left from ₹100 of sales after running costs, before interest and tax. The shaded band runs from the lowest to the highest margin of the 12 quarters before. **Breakout** means the newest margin is above that band. **Breakdown** means it is below. **Inside range** means nothing unusual."),
        ("cash against profit", "**Operating cash** is money that really came in from the business in the year. **Net profit** is the figure in the accounts after all costs. A sale is counted as profit even if the customer has not paid yet. So the two can differ."),
        ("return on capital", "**ROCE** is the yearly profit, before interest and tax, on every ₹100 used in the business. The dotted line stands at 15%."),
        ("an example", "Suppose profit over three years is ₹100 crore and operating cash is ₹40 crore. ₹60 crore is still missing. Customers may owe it, or it may be tied up in unsold goods. Now suppose cash is ₹110 crore. Then the profit is well supported."),
        ("a good sign", "All three agree. The margin is rising, cash is close to profit in most years, and ROCE stays above 15%."),
        ("a common mistake", "Do not panic over one weak cash year. A fast growing company often buys more stock and gives customers time to pay. Three weak years together need an explanation."),
    ],
    "pe": [
        ("what each part means", "**P/E** is the share price divided by the profit per share of the last four quarters. The solid line shows it over time. The dotted line is **its usual P/E**, the middle value of the period shown. **Vs usual** says how far today is from that. **Profit growth** is the yearly rate over three years. **PEG** is the P/E divided by that growth."),
        ("an example", "Suppose the share price is ₹200 and the profit per share is ₹10. The P/E is 20. If the usual P/E is 25, today is 20% below usual. If profit grew 25% a year, the PEG is 20 divided by 25, which is 0.8. Under 1 means you pay less than the growth rate."),
        ("why the line can jump", "The P/E can fall without any fall in price. New results may simply show more profit. It can also shoot up when profit almost disappears. In a loss there is no P/E, so that time is left out."),
        ("a good sign", "The P/E is below its usual level while sales and profit are still growing."),
        ("a warning sign", "The P/E is far above usual and the PEG is over 2. Suppose the P/E goes from 40 back to 20 while profit stays the same. The price would halve."),
        ("a common mistake", "PEG uses past growth. If the next years are slower, the stock was more expensive than the PEG said. The usual P/E is also only a few years of history."),
    ],
    "owners": [
        ("plants and machines", "**Running plants** are buildings, machines and other things the company uses for years. **Under construction** is money already spent on things that are not ready. All amounts are in ₹ crore. 1 crore is 1,00,00,000. A growing second part means it is preparing to make more."),
        ("debt and own money", "**Debt** is what the company borrowed. **Shareholders' money** is what the owners put in, plus the profits kept in the company. Suppose debt is ₹40 crore and shareholders' money is ₹100 crore. Debt is 0.4 of its own money. The app calls under 0.5 comfortable and 1 or more too high."),
        ("the owners", "**Promoters** are the founders or main owners. **FIIs** are foreign investment funds. **DIIs** are Indian funds and insurers. **Public** is mostly everyone else. The line above the bars shows how much the first three own now. The bars show the change each quarter in points. If promoters go from 55% to 53%, the bar shows −2 points."),
        ("a good sign", "New plants are paid for mostly from profits, so debt stays low. Promoters keep their share, and funds slowly add."),
        ("a warning sign", "Debt rises faster than sales, or promoters sell for several quarters."),
        ("a common mistake", "A smaller promoter share does not always mean selling. If the company creates new shares for others, their part shrinks too. For a bank or lender, high debt is normal."),
    ],
    "filings": [
        ("what each part means", "A **filing** is a notice that a listed company must send to the stock exchange. Each line shows the date, the stock, its label, the type and the headline. You can choose the last 3, 7, 14 or 30 days. At first only stocks on the board are shown. Untick the box to see all companies."),
        ("the types", "**Capacity addition** is a new or bigger plant. **Commencement** means it has started working. **Bagging of orders** means it won new work. **Outcome of board meeting** often carries the results. **Investor presentation** explains the business with charts. **Acquisition** means it is buying another company or a part of one."),
        ("an example", "Suppose a company announces an order of ₹50 crore. If its yearly sales are ₹100 crore, that is half a year of work. If its yearly sales are ₹10,000 crore, it is only 0.5%. The same headline can be big or tiny. Always compare it with yearly sales."),
        ("a good sign", "The notice gives an amount, a customer and a delivery time. Later results then show the higher sales."),
        ("a common mistake", "Do not buy only because of a headline. Others can read it at the same moment, and the price often moves within minutes. Open the stock page first and see if the numbers support the story."),
    ],
    "compare": [
        ("what each side means", "**Sales growth** and **profit growth** compare the last 12 months with the 12 before. **Margin** is what is left from ₹100 of sales after running costs. **Return on capital** is the yearly profit on every ₹100 used. **Cash backs profit** compares cash received with profit over 3 years. **Low debt** is better when it is bigger. **Capacity coming** is what plants being built could add to sales."),
        ("how the shape is made", "Each side goes from 0 to 100 points. Full points need 60% sales growth, 80% profit growth, a 30% margin, or a 35% return on capital. No debt also gets full points. Debt as large as the shareholders' own money gets zero. The table beside the shape has the real numbers."),
        ("an example", "Suppose company A has a debt/equity of 0.20 and company B has 0.90. A borrowed ₹20 for every ₹100 of the owners' money. B borrowed ₹90. If sales fall for a year, B has much more interest to pay."),
        ("what is missing", "The shape does not include the **price**. The company with the bigger shape can be the more expensive stock. Open each one and look at its P/E, the price divided by yearly profit per share."),
        ("a common mistake", "Two good companies can have very different margins. A shop chain may keep ₹6 from ₹100 and a software company ₹25. That comes from the kind of business. A side with no data gets 0, or 50 for debt, so check the table for a dash."),
    ],
    "race": [
        ("what each part means", "The first chart uses **quarterly sales**. A quarter is three months. Each company's oldest quarter shown is set to 100, so a small and a big company can be compared. The second chart shows the **operating margin**. That is what is left from ₹100 of sales after running costs, before interest and tax. Both charts show up to 12 quarters, which is three years."),
        ("an example", "Suppose company A went from ₹50 crore to ₹100 crore a quarter. Its line ends at 200. Company B went from ₹1,000 crore to ₹1,500 crore. Its line ends at 150. A grew faster. But B added ₹500 crore, and A added only ₹50 crore."),
        ("a good sign", "The sales line rises over many quarters, and the margin stays level or rises too. The company is growing without giving up profit on each sale."),
        ("a warning sign", "Sales rise while the margin falls quarter after quarter. Costs may be growing faster, or it may be selling at lower prices to win customers."),
        ("a common mistake", "The starting quarter matters a lot. If one company had a very weak first quarter, its line looks great for years. Small ups and downs can also be seasons. A cooler maker sells more before summer. Compare each point with the one four quarters earlier."),
    ],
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
    "peown": "That is {0}% {1} its own P/E at the last few year-ends.",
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
    assert set(MORE) == set(GUIDES) and all(len(g) > 2 and all(h and x and "<" not in h + x and x.count("**") % 2 == 0 for h, x in g) for g in MORE.values())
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

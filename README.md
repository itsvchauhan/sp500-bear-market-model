<p align="center">
  <img src="docs/animations/banner.svg" alt="S&P 500 closing prices in 12 bear markets from 1929 to 2022, each with its lowest price marked" width="100%">
</p>

An end-to-end quantitative research project:

**Time-Series Analysis (50- and 200-day SMAs) → Model Historical Bear Markets → Predictive Signal → Rule-Based Trading Strategy → Measure and Backtest**

**Can you sell the S&P 500 at the start of a downturn and buy it back at the bottom?** I tested this on 99 years of prices, or 24,865 market days. I sliced the history with moving averages, built four models that predict the bottom, and found the best one. I turned it into a trading strategy, then backtested it over 79 years, with costs and no look-ahead.

A **bear market** is usually defined as a fall of at least 20% from a recent high. In this project, it is a death cross followed by a fall that large, and it must also meet [three other conditions](#1-slice-the-price-history-with-moving-averages). Of the 50 death crosses I studied, 12 became bear markets.

I compared it with three simpler strategies. The first two are widely used, and the third is a basic version of my own idea:

- **Buy-and-hold:** buy the index once and never sell. This is the traditional choice for long-term, passive investors.
- **Cross-only:** sell at a death cross, when the 50-day average falls below the 200-day, and buy back at the golden cross, when it rises above it again. Traders widely follow these two signals.
- **Median guess:** sell at a death cross, and always buy back after the median number of days that past falls took to reach the bottom. It tests if my models add anything.

**The answer: my strategy beat the simpler ways of timing the market, but not buy-and-hold.** The traditional strategy is still the best, which shows how hard it is to time the market.

| | Annualized return, 1947 to 2026 | After inflation | Worst fall | Average fall | Annualized return, 1988 to 2026, with dividends and interest |
|---|---|---|---|---|---|
| **My strategy, learning from all 50 death crosses** | **7.7%** | 4.1% | 53.0% | 8.6% | **10.4%** |
| My strategy, learning from only the 12 bear markets | 6.6% | 3.0% | 52.6% | 8.0% | 8.7% |
| Median guess: always guess the median bottom | 7.4% | 3.8% | 52.6% | 8.3% | 10.5% |
| Cross-only: trade only at the crosses | 6.9% | 3.3% | 33.9% | 6.4% | 10.0% |
| Buy-and-hold | 8.0% | 4.4% | 56.8% | 9.4% | 11.3% |

The first four columns use prices only, with cash earning nothing. The average fall is how far the portfolio was below its previous high on an average day. Annualized return is the steady yearly growth rate that gives the same final value.

**Jump to:** [The research process](#the-research-process) · [How the strategy works](#how-the-strategy-works) · [Results](#results) · [What I learned](#what-i-learned) · [Trial 1](#trial-1-the-quintic-models) · [Run it](#run-it) · [Next steps](#next-steps)

---

## The research process

The same process as five steps:

**Slice with SMAs → Create a dataset → Build 4 models → Find the best predictor → Backtest**

### 1. Slice the price history with moving averages

<img src="docs/animations/crosses.svg" alt="In the 2007 bear market the 50-day average fell below the 200-day average on December 21, 2007 and rose back above it on June 23, 2009, 377 market days later" width="100%">

Each slice runs from a **death cross**, when the 50-day average falls below the 200-day, to the next **golden cross**, when it rises back above. That gives 50 completed slices since 1929. The averages are only used for this, and everything else uses real closing prices.

<img src="charts/slices.png" alt="The S&P 500 from 1927 to 2026 on a log scale, with the 12 bear markets and the 38 other death crosses shaded" width="100%">

**What counts as a bear market.** The usual definition is a fall of at least 20% from a recent high. To apply it the same way every time, I call a slice a bear market only if it meets all four conditions:

1. The index falls at least 20% from its peak before the golden cross.
2. The peak is within the past 250 market days (about a year) and is the highest close in 3 years.
3. At least two calendar months separate the death and golden crosses.
4. The lowest close comes on or after the day of the death cross.

Only 12 of the 50 became bear markets. The models still learn from all 50, because on the day of a death cross nobody knows which kind it is.

### 2. Create a dataset

Each slice becomes one row, with three facts an investor knows on the day of the death cross:

- the average slope from the peak to the death cross
- the number of days since the peak
- the date

It also has three facts that are only known once the slice is over: the day of the steepest fall, the day of the bottom (the lowest close) and the length.

<img src="charts/bear_markets.png" alt="Closing prices around the 12 bear markets, with the peak and the bottom of each one marked" width="100%">

The bear markets took a median of 224 market days to reach the bottom, and the other slices took about 10. On the day of the cross, their slopes look almost the same. That is what makes this hard.

### 3. Build four models

Each model uses one fact to predict the day of the bottom. I kept all four in the report as tests of my ideas, even the ones that turned out not to help:

| Model | Idea | Form |
|---|---|---|
| **1. Steepest fall** | The faster the fall so far, the sooner the worst of it comes. Buy then | days = k / slope |
| **2. Slope to bottom** | The faster the fall so far, the sooner the bottom comes | days = k / slope |
| **3. Days since peak** | The longer since the peak, the longer until the bottom | straight line |
| **4. Half the cycle** | The length of a slice follows a cycle over time, and the bottom is halfway | sine wave |

<img src="charts/four_models.png" alt="The four models fitted to all 50 death crosses. All four have an r squared close to 0" width="100%">

None of them fits closely, with r² between -0.05 and 0.06. One fact explains very little about when the bottom comes.

**The same models on only the 12 bear markets.** This was my original sample. The sine wave looks much better here, with r² of 0.62 against 0.06. But 12 points are easy to fit, since the curve has four numbers to adjust.

<img src="charts/four_models_12_bear_markets.png" alt="The four models fitted to only the 12 bear markets. The sine wave has an r squared of 0.62, and the others are close to 0 or below" width="100%">

### 4. Find the best predictor

I predicted each bottom using only the slices that had already ended. The first 10 are only for learning, which leaves 40 predictions.

| | Average miss, all 40 | In the 9 bear markets | In the 31 others |
|---|---|---|---|
| **1. Steepest fall** | **75 market days** | 180 | 44 |
| 2. Slope to bottom | 82 | 152 | 62 |
| 3. Days since peak | 108 | 161 | 92 |
| 4. Half the cycle | 109 | 169 | 92 |
| Median guess | 78 | 189 | 46 |
| Always guess day 0 | 77 | 221 | 36 |

**The steepest fall, or velocity, model was the best,** but only by a few days. Every model struggles in the bear markets, where the bottom comes much later.

**Learning from 12 or from 50.** Learning from only the 12 bear markets makes model 4 the best at predicting bear markets. But over all 40 death crosses, every model missed by less when it learned from all 50:

| | Miss in bear markets, from 12 | From 50 | Miss in all 40, from 12 | From 50 | Return since 1947, from 12 | From 50 |
|---|---|---|---|---|---|---|
| 1. Steepest fall | 154 | 180 | 121 | **75** | 7.2% | **7.7%** |
| 2. Slope to bottom | 182 | 152 | 243 | 82 | 6.6% | 7.4% |
| 3. Days since peak | 170 | 161 | 201 | 108 | 6.8% | 6.4% |
| 4. Half the cycle | **112** | 169 | 151 | 109 | 6.6% | 6.5% |

### 5. Backtest it

I turned the predictions into a trading strategy, and tested it in two versions: learning from all 50 death crosses, and from only the 12 bear markets. I compared both with three simpler strategies: guessing the median, trading only at the crosses, and buy-and-hold.

---

## How the strategy works

At every death cross:

1. **Sell** the index and hold cash.
2. **Predict the bottom** with the steepest fall model, the best of the four. It is fitted again to every slice that is already over.
3. **Buy back** on the predicted day, or at the golden cross if it comes first.

**How it learns without look-ahead.** The first 10 death crosses, from 1929 to 1946, are only used to learn from, with no predictions and no trades. The first prediction, in January 1948, learns from those 10. Each time a slice ends, it is added to the data and every model is fitted again, so the last prediction, in April 2025, learns from 49. This is called walk-forward testing with an expanding window.

This is a long-term, passive strategy that trades about once a year. It is not made for short-term trading, where a single bear market can wipe out most of an investment.

**How I know it is the best model without look-ahead.** Picking a winner after seeing all the results would be cheating. So at each of the 40 death crosses, I scored all four models using only the slices that were already over. The steepest fall, the blue line, had the smallest average miss every time. An investor at the time would have picked it at every cross, so it is the one model used through the whole backtest. The other three were tested but not used. (When learning from only the 12 bear markets, half the cycle was the best every time.)

<img src="charts/model_scores.png" alt="The average miss of each model over time. The steepest fall is the lowest at every death cross" width="100%">

**An example, from December 21, 2007:** the steepest fall model had the smallest average miss (76 days, against 91, 113 and 111), and it predicted day 46. The strategy sold on December 24 and bought back on March 3, 2008. The real bottom was on day 303, so it bought far too early.

**Keeping it fair:**

- **Only the past.** The models are fitted and scored again before every prediction, using only slices that had ended.
- **No look-ahead.** A signal uses prices up to that day's close, and the trade happens at the next day's close.
- **Every death cross.** The strategy trades all 40 since 1947, including the ones that reversed within days.
- **Costs.** Every buy and sell costs 0.10% of the portfolio, which is my assumption.

---

## Results

<img src="charts/backtest.png" alt="Value of $1 from 1947 to 2026, for buy-and-hold at 8.0% a year, my strategy at 7.7%, the median guess at 7.4%, cross-only at 6.9% and the 12 bear market version at 6.6%" width="100%">

The flat parts of a line are the times that the strategy was out of the market. They are easy to see for the cross-only strategy, which stayed out for up to 634 market days. My strategy also sold 40 times, but it was out for a median of only 28 market days, so its flat parts are hard to see on a chart of 79 years.

- **Learning from all 50 death crosses beat learning from the 12 bear markets,** by 1.1 points a year since 1947. The rest of this list is about that version.
- **It beat trading only at the crosses,** by 0.8 points a year since 1947 and 0.4 since 1988. Buying back early beat waiting for the golden cross 24 times out of 34. But guessing the bottom also gets some wrong, and the largest losses came in the worst bear markets, like 2000 and 2007.
- **Sometimes the death cross comes too late.** The lowest price came within 10 market days of 19 of the 50 death crosses. At a regular death cross, a median of 73% of the fall was already over.
- **Many death crosses are false alarms.** 38 of the 50 did not become bear markets, and after 20 of them the index fell less than 5%.
- **Trading only at the crosses works better in large falls.** It bought back at a lower price in 7 of the 9 bear markets, while my strategy did in 22 of the 31 regular ones. So one strategy does not fit every death cross.
- **It was about equal to the median guess.** It was 0.3 points ahead since 1947, and 0.1 behind since 1988.
- **It didn't beat buy-and-hold.** It was 0.3 points behind since 1947, and 0.9 behind since 1988.
- **The lead flipped many times.** My strategy beat buy-and-hold in 16 years, lost in 25 and matched it in 39. I believe that switching to the best strategy for each type of market could fix this, but that still has to be tested without hindsight.
- **It gave up protection.** It buys back early and is in the market 93% of the time, so its worst fall was 53%, against 34% for trading only at the crosses.
- **The lower risk was about a fair trade.** Since 1947, it earned 0.89 points of return for each point of average fall, against 0.86 for buy-and-hold. Since 1988, buy-and-hold was slightly ahead. The cross-only strategy had the best trade in both periods, with 1.06 since 1947.
- **Perfect timing would be worth a lot.** Buying at every real bottom would have returned 13.6% a year, so better predictions would matter.

<img src="charts/timing.png" alt="Value of $1 from 2006 to 2012 in three strategies, against the S&P 500. Only the strategy that waits for the golden cross avoids most of the 2008 crash" width="100%">

### What if you could spot a bear market?

The 12 bear markets strangely show a stronger fit than all 50 death crosses. So I tested what would happen if an investor could tell, on the day, which death crosses become bear markets, and only sold at those. This uses hindsight, so nobody could trade it yet:

| | Annualized return since 1947, trading every death cross | Selling only at bear markets |
|---|---|---|
| My strategy, learning from only the 12 bear markets | 6.6% | **9.2%** |
| My strategy, learning from all 50 death crosses | 7.7% | 8.8% |
| Median guess, from all 50 | 7.4% | 8.8% |
| Median guess, from only the 12 bear markets | 6.7% | 9.7% |
| Cross-only | 6.9% | 10.0% |
| Buy-and-hold | 8.0% | 8.0% |

Switching would also work. Trading only at the crosses in bear markets, and using my strategy at the other death crosses, would return 8.8% with a worst fall of 34%.

**This is a theoretical optimum, not a result of my strategy.** Of the strategies I tested, 10.0% a year is the most that telling the two types of death crosses apart perfectly could have earned. A real model would sometimes be wrong, so it would earn less.

**The 12 bear market version would beat buy-and-hold.** So if I can develop a way to tell a regular death cross from an impending bear market, that model could do well.

Two cautions. The stronger fit can also come from the small sample, because a flexible curve can fit 12 points by luck. And two simpler strategies gain even more, guessing the median bottom of past bear markets and trading only at the crosses, so most of the value is in spotting the bear market, not in predicting its bottom.

The full study, with its checks, is in the [notebook](bear_market_analysis.ipynb).

## What I learned

- **Compare with doing nothing.** Beating a simpler strategy looked like a success until I added buy-and-hold.
- **Use the data an investor would have.** Learning from only the 12 bear markets ignored that nobody can identify them on the day. Using all 50 death crosses cut the average miss of every model.
- **Choose models without hindsight.** Picking the winner after seeing all the results is a form of look-ahead, so I checked that the same model was already the best at every death cross, using only the past.
- **Fitting isn't predicting.** In Trial 1, the curves fitted closely and still couldn't predict the next bear market.
- **Removing outliers can create a pattern.** In Trial 1, the link between peak and bottom looked strong (r = -0.91) after I removed two bear markets. With all 50 death crosses, r² is 0.02.

**Limitations.** 50 death crosses is a small sample. I also tried several versions of these models, and the more versions I try, the more likely it is that one looks good by luck. My strategy's lead over trading only at the crosses is small, so I can't rule out that part of it is luck. The backtest leaves out taxes.

---

## Trial 1: the quintic models

This project began as my own research report, *Can Functions Be Used to Model the 50-Day Simple Moving Average of the S&P 500 During Historical Bear Markets?* I did the data work in Excel, the regressions in Desmos and the calculus by hand. I fitted a fifth-degree polynomial to the 50-day average of each of the 12 bear markets, then used derivatives to find its peak, steepest fall and bottom.

The ideas behind the four models came from those curves. I then dropped the quintics, because a curve can only be fitted once a bear market is over, and because the 50-day average reaches its bottom later than the price (25 market days later in 2007).

<details>
<summary>See Trial 1</summary>
<br>

<img src="docs/animations/fit.svg" alt="Curves fitted to the 2007 bear market: a straight line has an r squared of 0.81, a cubic 0.95 and a quintic 0.98" width="100%">

<img src="docs/animations/derivatives.svg" alt="A tangent line slides along the 2007 fitted curve. It is flat at the peak, 86 market days before the death cross, steepest 238 days after it, and flat again at the bottom, 328 days after it" width="100%">

<img src="charts/all_12_models.png" alt="Fitted curves for the 50-day average in all 12 bear markets, with r squared from 0.84 in 1946 to 0.98 in 1966, 1973 and 2007" width="100%">

</details>

The full version is in [`trial_1_quintic_models.ipynb`](trial_1_quintic_models.ipynb).

---

## Run it

| File | What it does |
|---|---|
| [`bear_market_analysis.ipynb`](bear_market_analysis.ipynb) | The full study, with its outputs saved |
| [`models.py`](models.py) | Slices the prices, builds the dataset, and holds the four models and the check that finds the best one |
| [`backtest.py`](backtest.py) | Runs the strategy and measures it |
| [`download_data.py`](download_data.py) | Downloads the prices |
| [`trial_1_quintic_models.ipynb`](trial_1_quintic_models.ipynb) | My first attempt |

You can read the notebooks on GitHub without running anything. To run them yourself (tested with Python 3.13):

```
pip install -r requirements.txt
python download_data.py
python backtest.py
jupyter notebook bear_market_analysis.ipynb
```

<details>
<summary>Data sources</summary>
<br>

The daily S&P 500 closing prices, the S&P 500 total return index (from 1988) and the 13-week Treasury bill rate came from [Yahoo Finance](https://finance.yahoo.com/quote/%5EGSPC/history/). For Trial 1, the prices of the 12 bear markets came from [Henry Han's S&P 500 dataset on Kaggle](https://www.kaggle.com/datasets/henryhan117/sp-500-historical-data) and [Nasdaq](https://www.nasdaq.com/market-activity/index/spx/historical), checked against Yahoo Finance.

These are index levels, so stock splits inside the index are already accounted for, and there is no split adjustment to make. Inflation comes from the [Consumer Price Index](https://www.bls.gov/cpi/) of the Bureau of Labor Statistics: 3.5% a year from July 1947 to November 2026.

The data files are not in this repo, because I found no license that lets me share the Nasdaq or Yahoo Finance prices. `download_data.py` stops at December 28, 2026, so that everyone gets the same results.

</details>

Built with Python, pandas, NumPy, Matplotlib and Jupyter.

---

## Next steps

The strategy uses only the best of the four models, and that model uses one fact. The obvious next step is to **fuse all four into a machine learning model**:

1. **Predict if a death cross will become a bear market,** and only sell when it is likely. The [hindsight test](#what-if-you-could-spot-a-bear-market) shows that this is worth the most.
2. **Then predict the bottom** with a model made for bear markets. It would use my four models as features, and learn how much weight to give each.
3. **Add more features that are known on the day,** such as volatility, trading volume, interest rates, credit spreads, unemployment and how expensive the index is compared to its earnings.
4. **Use market sentiment and news, and not only prices,** to filter out false alarms, and to work out what kind of fall it is and how long it will last.
5. **Switch between strategies.** Wait for the golden cross if the model expects a long fall. If it expects a short one, use my strategy or do not sell.
6. **Get more data** from the indexes of other countries, because a model with many features could memorize 50 death crosses.
7. **Move into safe government bonds instead of cash** while the strategy is out of the market. It finished close to buy-and-hold, so the interest might help it catch up. I have not tested this, because I first need to find interest rates and dividends for every year since 1947.
8. **Test it the same way,** using only the past, against the median guess, trading only at the crosses, and buy-and-hold.

This is a research project, not financial advice. Past results do not guarantee future ones.

Vansh Chauhan

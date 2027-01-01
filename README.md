<p align="center">
  <img src="docs/animations/banner.svg" alt="The 50-day average of the S&P 500 in 12 bear markets from 1929 to 2022, each with its fitted curve" width="100%">
</p>

**An end-to-end quant research project on 99 years of S&P 500 prices.** I used time-series analysis of the 50- and 200-day moving averages to find 12 historical bear markets, modelled their prices, and predicted when each one reaches its bottom. I then turned the predictions into a rule-based trading strategy that sells at a death cross and buys back at the predicted bottom. I backtested it against three benchmarks, with a one-day signal lag to prevent look-ahead bias and a cost on every trade.

## The pipeline

**Time-series analysis → Bear market models → Predictive signal → Trading strategy → Backtest**

| Step | What I did | Result |
|---|---|---|
| **1. Time-series analysis** | Computed 50- and 200-day moving averages over 24,865 market days and found every death cross | 50 completed death crosses, 12 of them bear markets |
| **2. Model historical bear markets** | Fitted a quintic curve to the closing prices of each one, with the second derivative constrained to give one hill and then one valley | Median r² of 0.86. The curves bottom 35 market days from the real low on average |
| **3. Predictive signal** | Built 4 predictive models: 2 for the bottom, 1 for the steepest fall and 1 for the length of a bear market | None beat a simple guess on unseen bear markets. The one based on the peak times the strategy |
| **4. Rule-based trading strategy** | Sell at a death cross, buy back at the predicted bottom, or at the golden cross if it comes first | 40 death crosses traded since 1947, each predicted only from earlier bear markets |
| **5. Measure and backtest** | Compared annualized return and maximum drawdown with a simple crossover, a median guess and buy-and-hold, after costs | 6.8% a year with a 39% maximum drawdown, against 8.0% and 57% for buy-and-hold |

### Backtest results

| | Annualized return, 1947 to 2026 | Maximum drawdown | Annualized return, 1988 to 2026, with dividends and interest | Maximum drawdown |
|---|---|---|---|---|
| **Strategy: buy at the predicted bottom** | 6.8% | -39.5% | 9.6% | -33.8% |
| Simple crossover: buy at the golden cross | 6.9% | -33.9% | 10.0% | -33.8% |
| Median guess of the bottom | 6.7% | -40.0% | 9.9% | -33.8% |
| Buy-and-hold | 8.0% | -56.8% | 11.3% | -55.3% |

**The strategy cut the worst loss, but it did not beat the market's return.** Timing the bottom earned slightly less than the simple crossover in both periods. The first two columns use prices only, with cash earning nothing. Every trade costs 0.10%. Annualized return (also called CAGR) is the steady yearly growth rate that gives the same final value. The [notebook](bear_market_analysis.ipynb) also reports volatility and Sharpe ratio.

**Jump to:** [How it works](#how-it-works) · [Does it predict the bottom?](#does-it-predict-the-bottom) · [Strategy and backtest](#strategy-and-backtest) · [What I learned](#what-i-learned) · [What I'd improve](#what-id-improve) · [Run it](#run-it)

---

## How it works

### 1. Find the bear markets

<img src="docs/animations/crosses.svg" alt="In the 2007 bear market the 50-day average fell below the 200-day average on December 21, 2007 and rose back above it on June 23, 2009, 377 market days later" width="100%">

Each bear market runs from its **death cross**, when the 50-day average falls below the 200-day, to its **golden cross**, when it rises back above. I picked 12 by hand, then wrote four rules that state what they have in common. Of the 50 completed death crosses since 1929, exactly those 12 pass.

<details>
<summary>The four rules</summary>

1. The index falls at least 20% from its peak before the golden cross.
2. The peak is within the past 250 market days (about a year) and is the highest close in 3 years.
3. At least two calendar months separate the death and golden crosses.
4. The lowest close comes on or after the day of the death cross.

</details>

### 2. Fit a curve to each one

<img src="docs/animations/fit.svg" alt="Curves fitted to the 2007 bear market: a straight line has an r squared of 0.81, a cubic 0.95 and a quintic 0.98" width="100%">

Each bear market becomes a percent change since its death cross, so a crash in 1929 can be compared with one in 2022. It then gets a fifth-degree polynomial, fitted by least squares. My first version fitted the 50-day average in Desmos, and Python gives the same 12 equations to five decimal places. The animations here show that version for 2007.

### 3. Use calculus to read the curve

<img src="docs/animations/derivatives.svg" alt="A tangent line slides along the 2007 fitted curve. It is flat at the peak, 86 market days before the death cross, steepest 238 days after it, and flat again at the bottom, 328 days after it" width="100%">

The first derivative finds the peak and the bottom, and the second finds where the fall is steepest. For 2007, the curve bottoms on day 328. The real 50-day average bottomed on day 326.

**Linking the curve to real events.** The steepest fall is where losses stop speeding up, which I read as a shift in investor sentiment. For 2007 it lands on December 2, 2008. Allowing for the 25-day delay of the 50-day average gives October 27, a few weeks after the $700 billion bailout (TARP) was signed. The timing fits, but it doesn't prove a cause.

### 4. Switch to prices and force the shape

The 50-day average turns late, and an investor buys at the price. So the final models are fitted to closing prices, and the averages only mark where each bear market starts and ends. The samples also include days before the death cross, so each curve covers the peak.

Prices are noisier, and a normal quintic can bend to follow the noise. So I required the second derivative to be negative before one inflection point and positive after it. This is constrained least squares: the rule sets the shape, and the data sets the dates.

<img src="charts/price_models.png" alt="Fitted curves for closing prices in all 12 bear markets, with r squared from 0.37 in 1987 to 0.95 in 1973" width="100%">

The fit is looser, with a median r² of 0.86 against 0.96 for the 50-day average. But the price curves bottom 35 market days from the real low on average, against 51. The 1987 crash took only a few days, so no smooth curve follows it well.

### 5. Build predictive models

On the day of a death cross, an investor already knows how steeply the price is falling and how long ago it peaked. I used the 12 price curves to build four models from facts like these:

| Model | Predicts | Fit on past bear markets | Test on unseen ones |
|---|---|---|---|
| Rational, from the slope at the death cross | Days to the steepest fall | r² = 0.48 (all 12) | Not tested alone |
| Rational, from the slope at the death cross | Days to the bottom | r² = 0.29 (all 12) | Missed by 303 days |
| Linear, from the days since the peak | Days to the bottom | r = -0.33 (11 with a peak) | Missed by 276 days |
| Sine wave, from the date | Length of the bear market | r² = 0.62 (all 12) | No better than chance |

My first version, on the 50-day average, looked stronger, with r = -0.91 for the peak pattern. That depended on two bear markets I had removed as outliers. With one forced shape, every curve has one inflection point, so I no longer remove any by hand.

<details>
<summary>The 12 models of the 50-day average</summary>
<br>

<img src="charts/all_12_models.png" alt="Fitted curves for the 50-day average in all 12 bear markets, with r squared from 0.84 in 1946 to 0.98 in 1966, 1973 and 2007" width="100%">

r² runs from 0.84 to 0.98. A 50-day average is smooth, so a high r² is easy to get and doesn't mean the model can predict.

</details>

---

## Does it predict the bottom?

**No.** I predicted each bottom using only the bear markets that came before it, which leaves 9 predictions. My two patterns missed by 276 and 303 market days on average. Guessing the median of the earlier bear markets missed by 133.

**Learning from more data didn't fix it.** I also trained the models on all 50 completed death crosses instead of the 12 bear markets. In the bear markets, the peak pattern's miss went from 170 to 161 market days, still worse than a median guess from the 12 (133), and the other models got worse. (These misses count a bottom predicted in the past as day 0.) In most other death crosses the lowest price comes within days, so they teach the models to expect a quick bottom.

A poor guess of the day can still make a useful trade, so the next step tests what the predictions are worth in returns.

---

## Strategy and backtest

<img src="charts/backtest.png" alt="Value of $1 from 1947 to 2026 and the fall from the previous high. Buy-and-hold ends higher, at 8.0% a year against 6.8%, but its worst fall is 57% against 39% for the strategy" width="100%">

**The rules:**

1. Sell at a death cross and hold cash.
2. Predict the bottom from the number of days since the price peaked, and buy back on that day.
3. If the golden cross comes first, buy back then. If the predicted bottom is already past, don't sell.

**Keeping it fair:**

- **Only the past.** The model is fitted again before every prediction, using only bear markets that had already ended. The backtest starts in July 1947, once there were three to learn from.
- **No look-ahead.** A signal uses prices up to that day's close, and the trade happens at the next day's close. Tests check that later prices never change an earlier decision.
- **Every death cross.** The strategy acts on all 40 since 1947, because nobody can know on the day which will become bear markets.
- **Costs.** Every buy and sell costs 0.10% of the portfolio, which is my assumption.

**What the checks show:**

- **The model rarely sets the day.** The golden cross came first 28 times, and 7 times the predicted bottom was already past. Of the 5 early buys, 3 beat waiting for the golden cross. The worst came in August 2001, when it paid 22% more than the price at the golden cross.
- **Against chance.** From 1947, 39% of randomly timed versions matched the return, but only 1% matched the smaller drawdown.

**A strategy for each model.** I ran the same rules with all four models setting the day to buy back:

| Buy back at | Annualized return, 1947 to 2026 | Maximum drawdown | Annualized return, 1988 to 2026, with dividends and interest |
|---|---|---|---|
| Steepest fall, from the slope | 7.5% | -56.8% | 11.2% |
| Bottom, from the slope | 7.6% | -56.8% | 11.0% |
| **Bottom, from the peak (the strategy)** | 6.8% | -39.5% | 9.6% |
| Halfway through the length from the sine cycle | 6.6% | -52.6% | 8.7% |

The two slope models earned more only because they rarely sold. Prices are often rising for a few days at a death cross, so those models put the bottom in the past and stayed invested at 26 of the 40 crosses. That makes them close to buy-and-hold, with the same drawdown.

The halfway idea assumes that bear markets are symmetric. They aren't: the median bottom came 75% of the way from the death cross to the golden cross.

**What perfect timing would earn.** Selling at every death cross and buying back at the real bottom would have returned 13.6% a year from 1947, against 8.0% for buy-and-hold. This uses hindsight, so nobody could trade it. It shows that the idea is worth a lot if the predictions improve, and that mine are not accurate enough yet.

**Prices or the 50-day average?** With the models measured on the 50-day average instead, the strategy returned 6.9% a year from 1947 and 9.4% from 1988, against 6.8% and 9.6% with prices. Switching to prices described the bottoms better but didn't change the trading result.

The full tests are in the [notebook](bear_market_analysis.ipynb), and the code is in [`backtest.py`](backtest.py).

## What I learned

- **Fitting isn't predicting.** A curve drawn through a finished bear market already knows where the bottom is. An investor on the day of the death cross doesn't.
- **Removing outliers can create a pattern.** The link between peak and bottom looked strong with 7 models (r = -0.91). With all 9 that have both points, it fell to -0.42, and with price curves it is -0.33.
- **More flexible isn't better.** A normal quintic fits prices best, but on hidden stretches at either end it missed by 68.52 percentage points, against 18.94 for a cubic.
- **More data isn't better if it's a different kind.** Adding 38 death crosses that weren't bear markets didn't help predict bear markets.
- **Check patterns against chance.** Bear market lengths seemed to follow a 25-year cycle, but 12% to 26% of random orders fit just as well.
- **Lower risk isn't higher return.** The strategy avoided much of the worst crashes, but it also missed recoveries, and it earned less than buy-and-hold.
- **Compare with the simplest version.** Without the simple crossover as a benchmark, I wouldn't know that my bottom predictions added no return.
- **Always have a baseline.** Without the simple guess to compare against, I wouldn't know the signal was weak.

## What I'd improve

- **More data.** 12 bear markets is a small sample. Running the same rules on other countries' indexes would add more.
- **Better inputs.** Use only what is known on the day, such as volatility, how far the index has already fallen, interest rates and credit spreads.
- **A better question.** First predict if a death cross will become a bear market at all, which has 50 examples instead of 12. Then estimate the chance that the bottom comes within the next few months, instead of naming one day.
- **Combine the models.** Machine learning could weight all of the features together instead of using one at a time. It would need far more than 12 bear markets to learn from.
- **Simpler models.** Start with fewer parameters, and add more only if they help on data the model hasn't seen.

---

## Run it

The full study is in [`bear_market_analysis.ipynb`](bear_market_analysis.ipynb), with its outputs saved, so you can read it on GitHub without running anything.

To run it yourself (tested with Python 3.13):

```
pip install -r requirements.txt
python download_data.py
python backtest.py
jupyter notebook bear_market_analysis.ipynb
```

`download_data.py` downloads the prices and rebuilds the data files, `backtest.py` prints the backtest results, and `pytest` runs the tests.

<details>
<summary>Data sources</summary>
<br>

The closing prices for the 12 bear markets came from [Henry Han's S&P 500 dataset on Kaggle](https://www.kaggle.com/datasets/henryhan117/sp-500-historical-data) and [Nasdaq](https://www.nasdaq.com/market-activity/index/spx/historical), checked against [Yahoo Finance](https://finance.yahoo.com/quote/%5EGSPC/history/). The full price history, used to apply the four rules and run the backtest, came from Yahoo Finance, along with the S&P 500 total return index (from 1988) and the 13-week Treasury bill rate.

The data files are not in this repo. Kaggle lists its dataset under an [open database license](http://opendatacommons.org/licenses/dbcl/1.0/), but that file ends in November 2020. I found no license that lets me share the Nasdaq or Yahoo Finance prices.

`download_data.py` stops at December 28, 2026, so that everyone gets the same results.

</details>

## Built with

Python, pandas, NumPy, SciPy, Matplotlib and Jupyter. This project began as my own research report, *Can Functions Be Used to Model the 50-Day Simple Moving Average of the S&P 500 During Historical Bear Markets?* I did the data work in Excel, the regressions in Desmos and the calculus by hand. The idea behind it was to sell before a downturn and reinvest at the recovery. The Python version reproduces the 12 curves, refits them to closing prices, adds the tests on unseen data, and turns the idea into a strategy with a backtest.

This is a research project, not financial advice. Past results do not guarantee future ones.

Vansh Chauhan

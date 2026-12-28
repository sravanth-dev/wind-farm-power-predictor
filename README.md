# Wind Farm Power Predictor

Wind farms in India are fined when they deliver more or less power than they promised. This project predicts the hourly output of ten wind farms, then finds which farms should team up so that their mistakes cancel out.

**Result:** fines fall from 5.99% of income to 2.30%, which is 62% less lost. For a 100 MW wind farm, that is roughly ₹3.6 crore a year ([how this is worked out](#what-it-could-save-a-100-mw-farm)).

## The problem

A wind farm has to tell the grid in advance how much power it will deliver. The wind rarely agrees. The miss is measured as a share of the farm's full power, and the income lost is:

| Miss | Income lost |
|---|---|
| Up to 10% | None |
| 10% to 15% | A tenth of the part above 10% |
| Above 15% | All of the part above 15%, plus 0.5% for the 10% to 15% band (a tenth of 5%) |

This follows India's central rule for wind farms from 1 April 2026 to 31 March 2027. Extra power is paid at 90% of the farm's price in the middle band and not paid at all above 15%. A shortfall costs 110% of the price in the middle band and 200% above 15%. Either way, the farm loses the amounts in the table.

The score in this project is **income lost**: the total fine as a percentage of the energy produced. Lower is better.

## How pairing works

Two farms join up and are judged as one. If one makes too much while the other makes too little, the misses cancel before the fine is calculated.

Take two 100 MW farms that each promise 50 MW for the same hour:

| | Promised | Made | Miss | Energy lost to fines |
|---|---|---|---|---|
| Farm A alone | 50 MW | 70 MW | 20% over | 5.5 MWh |
| Farm B alone | 50 MW | 38 MW | 12% under | 0.2 MWh |
| **A and B together** | 100 MW | 108 MW | 4% over | **None** |

At ₹3.70 a unit, that is about ₹21,000 saved in one hour.

**In practice**
1. The farms appoint a Qualified Coordinating Agency (QCA).
2. The QCA sends the grid one combined promise and settles one combined fine.
3. The farms split the fine by private agreement. One fair way is in proportion to what each would have paid alone.

**What makes a good partner:** a farm whose misses don't happen at the same time as yours. Among these ten farms, 2 + 7 lose 69% less together, while 1 + 7 lose only 19% less because they tend to miss in the same direction.

## How it works

1. **Predict.** Linear regression and XGBoost each predict a farm's output, and the two are averaged. That is the farm's promise.
2. **Measure the misses.** Actual output minus the promise, for every hour.
3. **Score every pair.** Average the two farms' misses, then apply the fine. There are 45 possible pairs.
4. **Choose partners.** Check all 945 ways to split ten farms into five pairs and keep the one with the lowest total fine.
5. **Test on new months.** Partners are chosen on March to July and scored on August to November, so the choice never sees the answers.

**Features**
- Forecast wind speed at 10 m and 100 m, with squares and cubes
- Wind direction components
- Forecast wind speed for the two hours before and after
- Output 3, 4 and 5 hours ago. India's grid code needs 75 to 105 minutes' notice to change a promise, so anything more recent isn't fully known in time.
- XGBoost also uses the hour of the day and the recent trend in output

**Splits** are by date, so the models never learn from the future:

| Period | Used for |
|---|---|
| January to October 2012 | Training while tuning |
| November 2012 to February 2013 | Validation, then added to training |
| March to July 2013 | Choosing the pairs |
| August to November 2013 | Final score |

## Results

All ten farms, August to November 2013:

| Model | Each farm alone | With partner |
|---|---|---|
| Linear regression | 6.61% | 2.53% |
| Linear regression + XGBoost | 5.99% | **2.30%** |

Chosen pairs: 1+5, 2+3, 4+7, 6+9, 8+10.

How linear regression improved on farm 1 (March to November 2013):

| Model | Income lost |
|---|---|
| Baseline (wind speed bins) | 14.65% |
| Forecast wind only | 14.07% |
| Plus output 3, 4 and 5 hours ago | 8.43% |
| Plus wind direction and nearby forecasts | 7.81% |

## What it could save a 100 MW farm

A 100 MW farm running at 30% of full power on average makes 26.28 crore units a year. At ₹3.70 a unit, close to recent Indian wind auction prices, that earns about ₹97 crore.

| | Income lost | Fines a year |
|---|---|---|
| Alone | 5.99% | ₹5.8 crore |
| With a well-matched partner | 2.30% | ₹2.2 crore |
| **Saved** | | **₹3.6 crore** |

- At 25% average output the saving is about ₹3.0 crore, and at 35% about ₹4.2 crore.
- The partner is assumed to be the same size, and it saves money too.
- The QCA's fee isn't included.

**A pair available today would probably save less.** The central rules currently let farms team up when they share a pooling station, the substation where they connect to the grid. Farms that close get similar wind, so they miss together. In the regulator's own example, two farms at one station cut their fines by about 20%, which would be about ₹1.2 crore a year here. The regulator has asked the grid operator for a method to combine several stations, and that is where the larger saving would come from. Even then, the partners would have to be in the same state.

## Why not pool all ten farms?

Bigger groups lose less:

| Farms in the group | Income lost | Average miss (share of full power) |
|---|---|---|
| 1 | 6.0% | 10.7% |
| 2 | 2.7% | 8.2% |
| 3 | 1.6% | 7.1% |
| 5 | 0.8% | 6.1% |
| 10 | 0.4% | 5.1% |

These are averages over every possible group of that size, from August to November 2013. They come from a separate check, so the scripts here don't print them.

The fine falls by 94%, but the average miss only halves. The first 10% is free, so a large group pays almost nothing while the misses are still there.

The grid still has to deal with each one. If a farm in one place makes 20 MW too much and a farm far away makes 20 MW too little, the total looks perfect, but one area has extra power and the other is short. India's regulator turned down pooling across states for this reason: it can hide local problems and put the grid's security at risk.

Groups of three to five farms in one state would be a sensible next step.

## Limitations

- The ten farms' locations aren't public, so the pairs here can't be checked against the one-state rule.
- This is a rough estimate, not a quote. The farms are in Australia, the test covers four months, and Indian wind is different.
- The data is hourly. India settles in 15-minute blocks.
- Farms are treated as equal in size, because the data gives output only as a share of full power.
- The rules are changing. From April 2027 the miss will be measured partly against the promise instead of full power, which raises fines. Projects bid from January 2027 fall under stricter rules, and the current ones are being challenged in court.
- Some features were compared on farm 1's March to November 2013 data, which overlaps the final scoring period, so the scores may be slightly optimistic.

## Running it

Needs Python 3.12 or newer.

```
git clone https://github.com/sravanth-dev/wind-farm-power-predictor.git
cd wind-farm-power-predictor
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

On macOS or Linux, activate with `source .venv/bin/activate`.

Then add the data files (see [Data](#data)) and run:

```
python farm_pairs.py
```

| File | What it does |
|---|---|
| `farm_pairs.py` | Finds the best pairs and prints the final results |
| `combined_model.py` | Averages the two models |
| `xgboost_model.py` | XGBoost model |
| `linear_regression.py` | Linear regression model |
| `baseline.py` | Wind speed bins, for comparison |
| `data_utils.py` | Data loading, features, splits and the fine |

## Data

The data is from the wind track of the Global Energy Forecasting Competition 2014 (GEFCom2014). It isn't included in this repo.

1. Download [GEFCom2014.zip](https://www.dropbox.com/s/pqenrr2mcvl0hk9/GEFCom2014.zip?dl=0), linked from the [organiser's blog](https://blog.drhongtao.com/2017/03/gefcom2014-load-forecasting-data.html).
2. Inside it, open `GEFCom2014-W_V2.zip` and find the Task 15 folder.
3. Copy `Task15_W_Zone1.csv` to `Task15_W_Zone10.csv` into this project's folder, next to the scripts.

`TARGETVAR` is the output as a share of full power, and `U10`, `V10`, `U100` and `V100` are forecast wind components at 10 m and 100 m.

> Hong, T., Pinson, P., Fan, S., Zareipour, H., Troccoli, A., & Hyndman, R. J. (2016). Probabilistic energy forecasting: Global Energy Forecasting Competition 2014 and beyond. *International Journal of Forecasting*, 32(3), 896-913.

## Sources for the rules

CERC is India's Central Electricity Regulatory Commission.

- [Fine bands, prices and pooling](https://www.cercind.gov.in/Regulations/SOR192.pdf): CERC's reasons for the 2024 deviation settlement regulations
- [How the miss is measured from April 2026](https://cercind.gov.in/2026/Orders/9-SM-2025.pdf): CERC order of 31 March 2026
- [Why pooling stops at state borders](https://www.cercind.gov.in/regulations/180-SOR.pdf): CERC's reasons for the 2023 grid code, paragraph 21.3.2
- [The 20% example for two farms at one station](https://cercind.gov.in/2025/whatsnew/Draft_Order_9SM2025.pdf): CERC proposal of 10 September 2025
- [Notice needed to change a promise](https://www.cercind.gov.in/2023/orders/18-SM-2023.pdf): CERC order quoting Regulation 49(4) of the 2023 grid code
- [Stricter rules for new projects](https://powerpeakdigest.com/cerc-third-dsm-amendment-deviation-charges/) and [the court challenge](https://theprint.in/india/sc-stays-proceedings-before-different-hcs-except-delhi-hc-on-challenge-to-cercs-2024-rules/3128474/)
- [Recent wind auction prices](https://renewablewatch.in/trends/record-run-wind-hits-a-new-high-but-offshore-and-repowering-yet-to-take-off-12912097)

## AI use

This README was written by Claude. AI was also used to write the pairing code and to clean up the code and repo.

## License

The code is under the [MIT License](LICENSE). It doesn't cover the data.

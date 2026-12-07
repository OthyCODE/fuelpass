# Method and limits

## Data

| Source | What | Frequency |
|---|---|---|
| MIMIT open data, quarterly archive | price of every fuel at every station at 8:00; station registry (brand, province, road type) | daily, Jan 2022 – Sep 2026 |
| FRED, series DCOILBRENTEU | Brent crude, USD per barrel | business days |
| European Central Bank | USD per euro reference rate | business days |
| `data/reference/accise.csv` | excise duty on petrol and diesel, built by hand from the legal acts | by period |
| EU Weekly Oil Bulletin | Italian weekly average price with and without taxes | weekly (Mondays) |
| FRED, series DGASNYH and DDFUELNYH (EIA) | New York Harbor spot price of gasoline and ultra-low-sulfur diesel, USD per gallon (robustness) | business days |
| ISTAT | province → region | – |

## Cleaning

- Only plain **"Benzina"** (petrol) and **"Gasolio"** (diesel); premium branded fuels excluded.
- Self service and served prices kept apart.
- Prices outside **1.00–3.00 euro/litre** removed (about 0.4% of rows; counts per quarter in `outputs/qa/clean_log.csv`).
- Averages use prices communicated in the **last 8 days**, the rule MIMIT uses for its official averages.
- Road type: **motorway vs other roads** only, because MIMIT changed the other categories in March 2022.
- Brand: the brand the station had **on that day** (2,224 stations changed brand during the period).

## Key formulas

- Brent in euro per litre = Brent USD per barrel / USD per euro / 158.987
- Net price = pump price / 1.22 − excise duty of the day (euro per litre)
- Refined product in euro per litre = USD per gallon / USD per euro / 3.78541

## Rockets and feathers

An **asymmetric error correction model** (Borenstein, Cameron and Gilbert, 1997) on daily data. The daily change of the net price depends on:

- the increases and the decreases of Brent in the last 14 days, with separate coefficients;
- the price changes of the last 7 days;
- the gap from the long-run relation between net price and Brent.

From the estimates we simulate how the price reacts, day by day, to a permanent +1 cent and −1 cent change of Brent. **Asymmetry** = the reaction to the increase minus the reaction to the decrease. The 95% intervals come from 500 draws of the coefficients, with Newey-West standard errors.

Two robustness checks: (1) the same models on 2023–2025 only; (2) the national model with a different cost, the EIA New York Harbor spot price of the same refined product, which includes the refining margin.

## Excise pass-through

For every change of the excise rate we follow **the same stations** from the day before to up to 14 days after. Pass-through = price change / tax change (VAT included). When only one fuel's tax changed, the other fuel is a control group (**difference-in-differences**). It removes what moved both prices on the same days, such as oil prices. A third version subtracts the change the model predicts from the actual Brent path (**cost-adjusted**).

95% intervals come from a bootstrap that resamples whole stations 500 times. They ignore shocks common to all stations, so they understate the uncertainty. A **pre-trend check** compares prices on days −7..−2 with day −1. An event is flagged when they differ by more than 10% of the tax change.

## Average-price sign (1 August 2023)

We measure the price dispersion inside each province: standard deviation, coefficient of variation and 90th−10th percentile range. We then compare the 6 months (and the 12 months) before and after the date. The model is an interrupted time series with a trend, Brent level and Brent volatility, plus a panel with province fixed effects.

## Limits – read before drawing conclusions

1. **Brent is a proxy for cost.** Pump prices follow wholesale petrol and diesel prices (Platts), which are not free. Refining margins changed a lot in 2022, especially for diesel. The long-run relation can therefore move, and part of what looks like asymmetry may come from these margins: with New York Harbor product prices as cost, the 2022 asymmetry shrinks by about 60%. Those prices are closer to the real cost, but they come from a different market.
2. **An asymmetry does not prove collusion.** Other explanations fit the same data: inventories bought at older prices, search costs of drivers, local competition, menu costs, and retailers smoothing prices.
3. **Excise events overlap** with oil price movements and, in 2026, with each other: some extensions came only days apart. The raw pass-through mixes these effects. The difference-in-differences version exists only when one fuel acted as control.
4. **The 2023 sign** started together with other changes, such as checks on stations and summer demand. Before/after differences describe what happened around that date. They do not isolate the effect of the sign.
5. **Missing days** in the MIMIT archive (for example 15–16 March 2022) are left missing, not filled.
6. Prices are the ones **posted at 8:00**. Changes made later in the day show up the next day.

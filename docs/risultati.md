# Results

Period: January 2022 – September 2026. Self-service prices of about 20,000 stations a day. 118.6 million petrol and diesel price rows after cleaning, out of 160.7 million raw rows for all fuels. All numbers come from the files in `outputs/`. The method is in [`metodo.md`](metodo.md).

The data show patterns; they do not identify their cause. An asymmetry is not proof of collusion, and no result here points to the conduct of a single station or brand.

## 1. Rockets and feathers

Cumulative response of the national average **net** price to a 1 cent change of Brent (euro per litre), 7 days later. Self service; 95% intervals in brackets.

| Sample | Fuel | After an increase | After a decrease | Asymmetry |
|---|---|---|---|---|
| Jan 2022 – Sep 2026 | Diesel | 1.09 | 0.34 | **+0.75** [+0.26, +1.33] |
| Jan 2022 – Sep 2026 | Petrol | 0.72 | 0.34 | +0.38 [−0.06, +0.75] |
| 2023 – 2025 only | Diesel | 0.53 | 0.40 | +0.13 [−0.11, +0.36] |
| 2023 – 2025 only | Petrol | 0.42 | 0.39 | +0.03 [−0.21, +0.22] |

What the data show:

- **Over the whole period, diesel prices followed cost increases faster than decreases.** After 7 days the difference is 0.75 cents per cent of cost, and the 95% interval excludes zero. After 14 days the interval includes zero: decreases arrive, but later. Half of the long-run response comes after about 5 days for increases and about 10 days for decreases.
- **For petrol** the point estimate is positive, but the interval includes zero.
- **Served prices** behave like self-service prices (diesel +0.74, petrol +0.38).
- **The asymmetry comes from the crisis years.** On 2023–2025 alone it is small and not distinguishable from zero, for both fuels and for every brand. In 2022 wholesale diesel prices moved very differently from crude oil (the refining margin exploded), and in 2026 oil prices spiked. Brent does not capture refining margins, so part of the apparent asymmetry may be a cost effect. That is one plausible explanation; others are inventories, search costs and local competition.
- **Brands, road types, provinces** (whole period): every group shows the same direction for diesel. In all 107 provinces the diesel interval lies above zero, and no brand stands out once intervals are considered. Motorway stations look like the others. On 2023–2025 no brand shows an asymmetry distinguishable from zero.
- The error-correction term is small (−0.01 per day). The long-run link between net price and Brent is weak, another sign that Brent is only a partial proxy for the real cost.
- Brands are assigned **day by day**: 2,224 stations (7%) changed brand during the period, for example 120 from Repsol to Tamoil. Results by brand do not change direction with this correction.

### Robustness: refined-product cost instead of Brent

The same national model (self service), with the cost measured by the EIA daily spot price of the same refined product: New York Harbor conventional gasoline and ultra-low-sulfur diesel, from FRED, converted to euro per litre. Unlike Brent, this price includes the refining margin. Asymmetry at 7 days, with 95% intervals:

| Period | Fuel | Cost = Brent | Cost = refined product |
|---|---|---|---|
| 2022 | Diesel | +1.05 [+0.49, +1.57] | **+0.40** [+0.14, +0.88] |
| 2022 | Petrol | +0.71 [+0.43, +1.00] | **+0.30** [+0.03, +0.65] |
| 2022–2026 | Diesel | +0.75 [+0.24, +1.32] | +0.26 [−0.07, +0.66] |
| 2022–2026 | Petrol | +0.38 [−0.04, +0.81] | +0.31 [+0.03, +0.58] |
| 2023–2025 | Diesel | +0.13 [−0.12, +0.34] | +0.10 [−0.02, +0.19] |
| 2023–2025 | Petrol | +0.03 [−0.20, +0.21] | +0.08 [−0.04, +0.21] |
| 2026 | Diesel | +0.91 [+0.11, +1.39] | +0.34 [−0.32, +0.73] |
| 2026 | Petrol | +0.28 [−0.21, +0.59] | +0.33 [−0.12, +0.70] |

What the data show: **with the refined-product cost the 2022 asymmetry shrinks by about 60%, but it does not disappear** (7 days). Over the whole period the diesel asymmetry is no longer distinguishable from zero, while for petrol a small asymmetry remains (+0.31, interval +0.03 to +0.58). A large part of the asymmetry measured with Brent therefore comes from refining margins, which Brent does not see. A smaller part remains even with a cost that includes them: 0.3–0.4 cents per cent of cost in 2022, and for petrol also at 14 days (+0.82, interval +0.32 to +1.85). New York is not the Mediterranean market that supplies Italy, and Platts Mediterranean prices are not free, so this is again an approximation.

## 2. Excise changes: how much reached the pump?

Share of the tax change (VAT included) visible in pump prices, same stations, 7 days after the change. "Adjusted" removes the change that the model predicts from oil prices. "DiD" uses the other fuel as control, when only one fuel's tax changed.

| Date | Fuel | Tax change (cents/l) | Raw | Adjusted | DiD |
|---|---|---|---|---|---|
| 22 Mar 2022 | both | −30.5 | 0.92 / 0.89 | 0.98 / 0.98 | – |
| 1 Dec 2022 | both | +12.2 | 0.61 / 0.53 | 0.77 / 0.79 | – |
| 1 Jan 2023 | both | +18.3 | 0.99 / 0.95 | 1.00 / 1.02 | – |
| 1 Jan 2026 | petrol −4.9, diesel +4.9 | | 0.84 / 0.64 | 0.69 / 0.89 | 0.74 |
| 19 Mar 2026 | both | −24.4 | 0.51 / 0.26 | 0.98 / 0.89 | – |
| 2 May 2026 | petrol | +18.3 | 0.96 | 0.94 | 1.16 |
| 23 May 2026 | diesel | +12.2 | 0.32 | 0.74 | 0.48 |
| 7 Jun 2026 | diesel | +6.1 | 0.28 | 0.80 | 0.77 |
| 4 Jul 2026 | both | +6.1 | 1.20 / 1.66 | 1.57 / 2.07 | – |
| 28 Jul 2026 | diesel | −17.1 | 0.49 | 0.73 | 0.59 |

(petrol / diesel where both changed)

Uncertainty: 95% bootstrap intervals, resampling whole stations, are very narrow (about ±0.5 percentage points; in `outputs/accise/passthrough.csv`). They only measure how much stations differ from each other, not shocks common to all stations on the same days, so they are a lower bound of the real uncertainty. The differences between the three methods are a better guide to how uncertain each number is.

**Pre-trend check** (`outputs/accise/pretrend.csv`): price on days −7..−2 minus price on day −1. An event is flagged when this is larger than 10% of the tax change. Flagged events:

| Date | Fuel | Price before vs day −1 | Reading |
|---|---|---|---|
| 22 Mar 2022 | both | +3.7 / +4.6 cents | prices were already falling before the cut |
| 1 Dec 2022 | both | +2.3 / +2.9 cents | prices were falling (Brent was falling) before the increase |
| 15 May 2025 | petrol | −0.7 cents | prices were rising before a tiny cut (−1.8 cents) |
| 19 Mar 2026 | both | −3.3 / −4.3 cents | prices were rising with crude oil before the cut |
| 7 Jun 2026 | diesel | +1.5 cents | small movement, 25% of a small tax change |
| 4 Jul 2026 | diesel | +0.7 cents | small movement, 12% of a small tax change |
| 28 Jul 2026 | diesel | −3.5 cents | prices rising before the cut |
| 18 Sep 2026 | diesel | −4.9 cents | as large as the tax change itself: **this event is not reliable** |

Where the DiD applies (one fuel's tax changed, or both in opposite directions), its pre-trend (difference between the two fuels) is also flagged on 15 May 2025 (0.3 cents, 16% of a 1.8-cent change), 2 May 2026 (−2.1 cents), 23 May 2026 (+2.0) and 18 September 2026 (−1.4). The two fuels did not always move in parallel before the change, a condition the DiD needs. 1 January 2023 and 1 January 2026 pass the check.

What the data show:

- **Large cuts reached the pump almost in full within a few days once oil costs are accounted for.** The 2022 cut was passed on 92% (raw) to 98% (adjusted) after 7 days. About 3/4 was already visible the day after.
- **The March 2026 cut looks only half passed on in the raw data (51% petrol, 26% diesel).** In the same weeks Brent went from about 0.38 to 0.65 euro per litre, and with that rise taken into account the share is 89–98%. This adjusted figure depends on the model: it is an estimate, not a measurement.
- **Diesel-only changes in 2026** (DiD estimates, which need no model) were passed on 48–77% after 7 days. Increases at the end of the cuts (4 July 2026) were passed on more than in full after 7 days, but other price movements pile up in that window: the 1-day values (61–94%) are more reliable.
- The 18 September 2026 estimate (over 100% passed on) should be ignored: prices moved by as much as the tax change in the days before.
- Changes came very close together in 2026 (for diesel, 18 and 26 September are 8 days apart). Overlapping windows are marked in `outputs/accise/eventi.csv` (`giorni_al_prossimo`).

## 3. Average-price sign (1 August 2023)

Price dispersion inside provinces (self service, off motorway), change on 1 August 2023 after controlling for a trend, Brent level and Brent volatility. Standard deviation in euro cents.

| Fuel | Window | National time series | Province panel |
|---|---|---|---|
| Petrol | ±6 months | −0.26 (p = 0.23) | −0.26 (p < 0.01) |
| Petrol | ±12 months | +0.95 (p < 0.01) | +0.94 (p < 0.01) |
| Diesel | ±6 months | −0.48 (p = 0.02) | −0.41 (p < 0.01) |
| Diesel | ±12 months | −0.01 (p = 0.97) | −0.02 (p = 0.83) |

What the data show: **no robust change.** With a 6-month window dispersion falls slightly, by about half a cent for diesel. With a 12-month window the sign flips for petrol, and the effect disappears for diesel. Average dispersion is lower after August 2023 than before (diesel: 5.0 → 4.1 cents over ±12 months), but the decline is gradual and does not line up with the date. The province panel gives smaller standard errors. Every province is treated on the same day, though, so the national series with Newey-West errors is the more honest test. Other things changed in the same months, such as cost volatility, checks on stations and summer demand.

## Validation summary

- Our regional self-service averages match **MIMIT's published averages on the same day: 42 of 42 within 1 cent** (largest gap 0.37 cents).
- Our national average vs the **EU Weekly Oil Bulletin**, 492 weeks: within 1 cent in **86%** of weeks (90–100% in 2023–2025, 55–57% in 2022), when we average the 7 days ending on the Bulletin's Monday. Our average is higher by 0.47 cents on average. One possible reason, not verified, is that the Ministry weights stations by sales.
- Our net price vs the **weekly industrial price**: within 1 cent in 91% (petrol) and 87% (diesel) of weeks; correlation 0.997–0.999.
- The **excise table** matches the rate implied by the Bulletin on every Monday except two per fuel. Daily prices confirm our dates: they jump on the day the law sets.

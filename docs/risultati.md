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

Share of the tax change (VAT included) visible in pump prices, same stations, 1 and 7 days after the change. Three methods: **raw** (price change / tax change); **adjusted** (removes the change that the model predicts from oil prices); **DiD** (the other fuel as control, when only one fuel's tax changed or the two moved in opposite directions).

**Pre-trend check.** For each event and method we compare prices on days −7..−2 with day −1. For raw and adjusted we compare the prices; for DiD, the difference between the two fuels. A result is flagged when that movement is larger than 10% of the tax change. If prices were already moving before the change, a before/after comparison mixes that movement with the effect of the tax. The adjusted method does not fix this: its forecast starts on day 0. Full table: `outputs/accise/sintesi.csv` (column `supera_controllo`).

### Main results: pass the pre-trend check

| Date | Fuel | Tax change (cents/l) | Method | 1 day | 7 days |
|---|---|---|---|---|---|
| 1 Jan 2023 | petrol | +18.3 | raw / adjusted | 0.66 / 0.67 | 0.99 / 1.00 |
| 1 Jan 2023 | diesel | +18.3 | raw / adjusted | 0.65 / 0.67 | 0.95 / 1.02 |
| 1 Jan 2026 | petrol | −4.9 | raw / adjusted / DiD | 0.36 / 0.30 / 0.34 | 0.84 / 0.69 / 0.74 |
| 1 Jan 2026 | diesel | +4.9 | raw / adjusted / DiD | 0.32 / 0.43 / 0.34 | 0.64 / 0.89 / 0.74 |
| 2 May 2026 | petrol | +18.3 | raw / adjusted | 0.74 / 0.72 | 0.96 / 0.94 |
| 23 May 2026 | diesel | +12.2 | raw / adjusted | 0.52 / 0.62 | 0.32 / 0.74 |
| 7 Jun 2026 | diesel | +6.1 | DiD | 0.45 | 0.77 |
| 4 Jul 2026 | petrol | +6.1 | raw / adjusted | 0.61 / 0.83 | 1.20 / 1.57 |
| 28 Jul 2026 | diesel | −17.1 | DiD | 0.67 | 0.59 |
| 26 Sep 2026 | diesel | +6.1 | raw / adjusted / DiD | 0.64 / 0.76 / 0.55 | – (4 days of data) |

(15 May 2025, diesel +1.8 cents, also passes, but the change is too small to measure a share: raw 0.91, adjusted 0.41.)

### Read with caution: pre-trend check failed

| Date | Fuel | Tax change | Method | 7 days | Movement before | Reading |
|---|---|---|---|---|---|---|
| 22 Mar 2022 | petrol / diesel | −30.5 | raw / adjusted | 0.92 / 0.98 and 0.89 / 0.98 | +3.7 / +4.6 cents | prices were already falling before the cut |
| 1 Dec 2022 | petrol / diesel | +12.2 | raw / adjusted | 0.61 / 0.77 and 0.53 / 0.79 | +2.3 / +2.9 cents | prices were falling with Brent before the increase |
| 15 May 2025 | petrol | −1.8 | all | −0.05 to 0.50 | −0.7 cents | tiny change, prices rising before |
| 19 Mar 2026 | petrol / diesel | −24.4 | raw / adjusted | 0.51 / 0.98 and 0.26 / 0.89 | −3.3 / −4.3 cents | prices rising with crude oil before the cut |
| 2 May 2026 | petrol | +18.3 | DiD | 1.16 | −2.1 cents | the two fuels were not moving in parallel |
| 23 May 2026 | diesel | +12.2 | DiD | 0.48 | +2.0 cents | as above |
| 7 Jun 2026 | diesel | +6.1 | raw / adjusted | 0.28 / 0.80 | +1.5 cents | 25% of a small tax change |
| 4 Jul 2026 | diesel | +6.1 | raw / adjusted | 1.66 / 2.07 | +0.7 cents | 12% of a small tax change |
| 28 Jul 2026 | diesel | −17.1 | raw / adjusted | 0.49 / 0.73 | −3.5 cents | prices rising before the cut |
| 18 Sep 2026 | diesel | +4.9 | all | 1.13 to 1.46 | −4.9 cents | as large as the tax change: **not reliable** |

Uncertainty: 95% bootstrap intervals, resampling whole stations, are very narrow (about ±0.5 percentage points; in `outputs/accise/sintesi.csv` and `passthrough.csv`). They only measure how much stations differ from each other, not shocks common to all stations on the same days, so they are a lower bound of the real uncertainty. The differences between methods are a better guide.

What the data show:

- **Increases** that pass the check reached the pump in full or almost in full within 7 days: end of the 2022 cuts on 1 January 2023 (95–102%), petrol on 2 May 2026 (94–96%). About two thirds was already visible the day after.
- **Cuts**: the two large cuts (22 March 2022 and 19 March 2026) both fail the check, so **the "98% after 7 days" figure for 2022 is no longer a main result**. The cuts that pass are smaller: petrol on 1 January 2026 (−4.9 cents: 69–84% after 7 days) and diesel on 28 July 2026 (−17.1 cents: 59% with DiD). With so few events, this does not show that cuts are passed on less than increases. It shows that the data cannot measure the large cuts cleanly.
- **Diesel-only changes in 2026:** no event passes the check with all three methods over 7 days. 23 May passes with raw and adjusted (32% / 74%), 7 June and 28 July only with DiD (77% and 59%), 26 September with all three, but only 4 days of data exist (55–76% after 1 day). The diesel-only estimates range from about one third to three quarters. The methods disagree, so these numbers are imprecise.
- The 4 July 2026 petrol increase appears passed on more than in full after 7 days (120–157%), but other price movements pile up in that window: the 1-day value (61–83%) is more reliable.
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

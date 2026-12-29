# Avellaneda & Stoikov (2008): Inventory-Based Market Making

**Headline results (1,000 paths, γ = 0.1):** recreated the paper almost exactly — inventory strategy PnL **64.96 / 6.49** (mean/std) vs paper **65.00 / 6.60**; symmetric benchmark 68.86 / 13.12 vs paper 68.40 / 12.70. Inventory-aware quoting roughly halves PnL volatility at a small mean cost.

![Quotes around the reservation price](quotes_path.png)
![PnL histogram](pnl_hist.png)

**Run:**
```bash
pip install -r requirements.txt
python avellaneda_stoikov.py   # gates + asserts, matches results.txt
python plots.py                # regenerates the PNGs
```

---

A numpy recreation of the simulation in Avellaneda & Stoikov, *High-frequency trading in a limit order book*, Quantitative Finance 8(3), 2008. It simulates a dealer who quotes a bid and an ask around a Brownian mid price, and compares the paper's **inventory strategy** (quotes centred on an inventory-adjusted reservation price) with a **symmetric strategy** (quotes centred on the mid). It reproduces the paper's headline result: similar mean PnL, about half the PnL standard deviation and about a third of the final-inventory standard deviation.

All numbers below are pasted from `results.txt`, produced by `python avellaneda_stoikov.py > results.txt` (seed 42). The paper's own numbers, quoted in the comparison, were read from the published paper (Tables 1-3).

## The paper in brief

A dealer wants to maximise expected exponential utility of terminal wealth, `-exp(-gamma * (cash + q*S_T))`, over a finite horizon `T`. The mid price follows a driftless Brownian motion. The dealer cannot trade at the mid. Instead he posts a bid and an ask, and market orders hit them at a rate that decays exponentially with how far each quote sits from the mid. The solution has two steps:

1. **Personal valuation.** Holding `q` shares exposes the dealer to price risk, so his indifference (reservation) price is shifted away from the mid: lower when he is long (he wants to sell), higher when he is short.
2. **Market calibration.** He then sets a spread around that reservation price that balances earning more per trade (wider) against being filled less often (narrower is better for volume). The spread depends on his risk aversion and on how fast order arrivals decay with distance.

The paper obtains simple closed forms from an asymptotic expansion in inventory, then runs 1,000 simulated paths to show that the inventory strategy keeps inventory and PnL much less dispersed than the symmetric benchmark, at a small cost in mean PnL.

## Formulas

- Mid price: `dS = sigma * dW`, simulated as `S += sigma * sqrt(dt) * Z`.
- Order arrival intensity at distance `delta` from the mid: `lambda(delta) = A * exp(-k * delta)`.
- Reservation price: `r(s, q, t) = s - q * gamma * sigma^2 * (T - t)`.
- Optimal total spread: `delta_a + delta_b = gamma * sigma^2 * (T - t) + (2 / gamma) * ln(1 + gamma / k)`.
- Inventory strategy quotes: `bid = r - spread/2`, `ask = r + spread/2`.
- Symmetric strategy quotes (paper's benchmark): around the mid `s`, with a **constant** spread equal to the inventory strategy's time-average spread at the same `gamma`.
- Fills: each step, the bid fills with probability `lambda(s - bid) * dt` and the ask with probability `lambda(ask - s) * dt`, independently, clipped to [0, 1]. A bid fill adds one share and subtracts `bid` from cash; an ask fill does the opposite.
- Final PnL: `cash + q * S_T`. On every path it is checked against an independently accumulated "trade edge + inventory revaluation" total.

## Parameters

| Parameter | Value |
|---|---|
| Initial mid `s0` | 100 |
| Horizon `T` | 1 |
| Volatility `sigma` | 2 |
| Time step `dt` | 0.005 (200 steps) |
| Risk aversion `gamma` | 0.1 (also 0.01, 0.5, 1.0) |
| Arrival decay `k` | 1.5 |
| Arrival scale `A` | 140 |
| Paths | 100 (Gate 1), 1000 (Gate 2 and plots) |
| Seed | 42; every row uses the same mid and fill random draws |

## Results

### Sanity run (100 paths, gamma = 0.1)

```
[Gate 1] s0=100.0, T=1.0, sigma=2.0, dt=0.005, gamma=0.1, k=1.5, A=140.0, 100 paths, seed 42
  strategy  PnL mean  PnL std  q mean  q std  mean|q|  fills
 inventory     64.26     6.13    0.25   2.80     2.19   85.8
 symmetric     68.70    15.80    0.06   8.59     7.06   80.6
Gate 1 asserts passed.
```

### Table 1 recreation (1000 paths) and comparison with the paper

```
[Gate 2] 1000 paths, seed 42, same mid/fill draws for every row
Table 1 (as spec'd)
  strategy  gamma avg spread  PnL mean  PnL std  q mean  q std  mean|q|
 inventory   0.01       1.35     68.68     9.07    0.14   5.40     4.30
 inventory   0.10       1.49     64.96     6.49    0.14   2.96     2.33
 inventory   0.50       2.16     48.62     5.76    0.11   1.97     1.51
 symmetric   0.10       1.49     68.86    13.12    0.25   8.34     6.62

Extra rows for comparison with the paper's Tables 2-3 (not in the spec)
  strategy  gamma avg spread  PnL mean  PnL std  q mean  q std  mean|q|
 inventory   1.00       3.03     31.57     4.79    0.08   1.62     1.24
 symmetric   0.01       1.35     69.30    13.45    0.21   8.65     6.88
 symmetric   1.00       3.03     43.61    10.53   -0.04   4.85     3.83

Paper vs ours (spread, profit, std profit, final q, std final q)
gamma=0.1   inventory  paper    1.49   65.00    6.60    0.08    2.90
                          ours     1.49   64.96    6.49    0.14    2.96
gamma=0.1   symmetric  paper    1.49   68.40   12.70    0.26    8.40
                          ours     1.49   68.86   13.12    0.25    8.34
gamma=0.01  inventory  paper    1.35   68.60    8.70    0.12    5.10
                          ours     1.35   68.68    9.07    0.14    5.40
gamma=0.01  symmetric  paper    1.35   68.80   12.80    0.09    8.70
                          ours     1.35   69.30   13.45    0.21    8.65
gamma=1.0   inventory  paper    3.02   31.40    5.00    0.02    1.70
                          ours     3.03   31.57    4.79    0.08    1.62
gamma=1.0   symmetric  paper    3.02   44.00   11.00    0.00    5.10
                          ours     3.03   43.61   10.53   -0.04    4.85

Gate 2 asserts passed.
```

The spec'd Table 1 is the first block. The paper's own Table 1 is the single `gamma = 0.1` pair; its Tables 2 and 3 use `gamma = 0.01` and `gamma = 1`, so those rows (and the symmetric rows at their spreads) are added as clearly labelled extras. The paper has no `gamma = 0.5` row, so that row has no reference value.

### Plots

![Quotes](quotes_path.png)
![Inventory paths](inventory_paths.png)
![PnL histogram](pnl_hist.png)

`quotes_path.png` shows path 0 of the inventory strategy: the reservation price sits below the mid when the dealer is long and above it when he is short, with the quotes around it. `inventory_paths.png` shows 10 paths per strategy at `gamma = 0.1`: the inventory strategy keeps inventory in a narrow band around zero while the symmetric strategy wanders widely. The inventory band widens somewhat late in the horizon, as the skew weight `(T - t)` shrinks. `pnl_hist.png` overlays the two final-PnL distributions (means and stds are in its legend).

## Comparison with the paper

**What matches.**
- The average spreads agree with the paper's to the cent (1.49, 1.35), apart from 3.03 vs 3.02 at `gamma = 1`, which is a time-grid rounding difference.
- At `gamma = 0.1`, inventory mean PnL is 64.96 vs 65.0 in the paper, PnL std 6.49 vs 6.6, and final-q std 2.96 vs 2.9. Symmetric is 68.86 / 13.12 / 8.34 vs 68.4 / 12.7 / 8.4.
- The direction of every effect is the same: the inventory strategy gives up some mean PnL (3.90 at `gamma = 0.1`, vs 3.4 in the paper) for a PnL std about half of symmetric (6.49 vs 13.12) and a final-q std about a third (2.96 vs 8.34). At `gamma = 0.01` the two strategies have nearly equal mean PnL, as in the paper (68.68 vs 69.30 here, 68.6 vs 68.8 in the paper), and at `gamma = 1` the inventory strategy is far safer but earns much less (31.57 vs 43.61).
- Mean |final inventory| falls monotonically as `gamma` rises (4.30, 2.33, 1.51, and 1.24 at `gamma = 1`).

**What differs, and why it is not forced.** Standard deviations are within roughly 6% of the paper's, and final-q means differ by up to about 0.2. With 1,000 paths the standard error of a mean PnL is about 0.2-0.4 and of a standard deviation about 2% (derived from the table as `std / sqrt(n)` and `std / sqrt(2n)`), so differences of this size are expected from the seed and the discretisation. Exact numbers are not expected to match, and nothing was tuned to match them.

## Model history (honest notes)

My first symmetric benchmark used the same time-varying spread as the inventory strategy. That differed from the paper, which centres a **constant** average spread on the mid. The gap showed up mostly at high `gamma`, where the spread varies a lot over time. I switched the benchmark to the paper's definition, and the symmetric rows moved closer to the paper's.

## Limitations

- **Discrete time:** quotes are fixed within each of the 200 steps and updated only at step boundaries.
- **Approximate Poisson fills:** fill probability is `lambda * dt` clipped to [0, 1], not `1 - exp(-lambda * dt)`. At the mid `A * dt = 0.7`, so this is not a small-step regime. Each side can fill at most once per step, and both sides can fill in the same step. How often the clip binds was not measured.
- **Asymptotic solution:** quotes use the paper's closed-form approximation, not the exact solution of the HJB equation.
- **No frictions:** no fees, rebates, tick size, queue position, latency, or market impact. Order size is always 1.
- **Exogenous mid:** the mid price does not respond to the dealer's trades.
- **Terminal inventory:** leftover inventory is marked at the final mid with no liquidation cost or penalty.
- **Constant parameters:** `sigma`, `k`, `A` and `gamma` are fixed and assumed known; the paper's estimation of `k` and `A` is not part of this project.
- **One seed:** every result uses seed 42, and the paper's own random draws are unknown.

## How to run

```
python -m venv .venv
.venv\Scripts\activate        # Windows (use source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
python avellaneda_stoikov.py > results.txt   # Gates 1-2, with asserts
python plots.py                              # writes the three PNGs
```

Pinned versions were run on Python 3.12.3.

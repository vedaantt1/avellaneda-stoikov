"""Avellaneda & Stoikov (2008) market-making simulator: core sim and Table 1 recreation."""
import numpy as np

S0, T, SIGMA, DT = 100.0, 1.0, 2.0, 0.005
GAMMA, K, A = 0.1, 1.5, 140.0
SEED = 42


def optimal_spread(gamma, tau, sigma=SIGMA, k=K):
    """Total optimal spread: gamma*sigma^2*tau + (2/gamma)*ln(1 + gamma/k)."""
    return gamma * sigma**2 * tau + (2.0 / gamma) * np.log1p(gamma / k)


def reservation_price(s, q, gamma, tau, sigma=SIGMA):
    """Inventory-adjusted reference price r = s - q*gamma*sigma^2*tau."""
    return s - q * gamma * sigma**2 * tau


def fill_prob(delta, k=K, a=A, dt=DT):
    """Per-step fill probability lambda(delta)*dt with lambda = A*exp(-k*delta), clipped to [0, 1]."""
    return np.clip(a * np.exp(-k * delta) * dt, 0.0, 1.0)


def avg_spread(gamma):
    """Time-average of the optimal spread over the simulation's time grid."""
    n_steps = int(round(T / DT))
    return float(np.mean([optimal_spread(gamma, T - i * DT) for i in range(n_steps)]))


def simulate(strategy, gamma=GAMMA, n_paths=100, seed=SEED, record=False):
    """Simulate `n_paths` market-making paths and return per-path results.

    strategy: "inventory" quotes around the reservation price r with the optimal
    time-varying spread; "symmetric" (the paper's benchmark) quotes around the mid s
    with a constant spread equal to the inventory strategy's average spread at the
    same gamma.
    Each step: quote, fill bid/ask independently with prob lambda(delta)*dt
    (delta = distance of the quote from the mid), then the mid moves by
    sigma*sqrt(dt)*Z. Random draws depend only on `seed`, so strategies and
    gammas see identical mid paths and uniform fill draws.
    """
    n_steps = int(round(T / DT))
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_paths, n_steps))
    u_bid = rng.random((n_paths, n_steps))
    u_ask = rng.random((n_paths, n_steps))

    s = np.full(n_paths, S0)
    q = np.zeros(n_paths, dtype=np.int64)
    cash = np.zeros(n_paths)
    pnl_running = np.zeros(n_paths)   # independent accumulation: trade edge + revaluation
    n_fills = np.zeros(n_paths)
    paths = {"s": [s.copy()], "r": [s.copy()], "q": [q.copy()], "bid": [], "ask": []} if record else None
    const_half = avg_spread(gamma) / 2.0            # symmetric strategy: fixed average spread
    for i in range(n_steps):
        tau = T - i * DT
        half = const_half if strategy == "symmetric" else optimal_spread(gamma, tau) / 2.0
        r = reservation_price(s, q, gamma, tau)
        center = r if strategy == "inventory" else s
        bid, ask = center - half, center + half
        hit_bid = u_bid[:, i] < fill_prob(s - bid)   # someone sells to us at bid
        hit_ask = u_ask[:, i] < fill_prob(ask - s)   # someone buys from us at ask
        cash += ask * hit_ask - bid * hit_bid
        edge = (ask - s) * hit_ask + (s - bid) * hit_bid
        q = q + hit_bid.astype(np.int64) - hit_ask.astype(np.int64)
        n_fills += hit_bid + hit_ask
        s_new = s + SIGMA * np.sqrt(DT) * z[:, i]
        pnl_running += edge + q * (s_new - s)
        s = s_new
        if record:
            paths["bid"].append(bid.copy())
            paths["ask"].append(ask.copy())
            paths["s"].append(s.copy())
            paths["r"].append(reservation_price(s, q, gamma, T - (i + 1) * DT))
            paths["q"].append(q.copy())
    pnl = cash + q * s
    assert np.allclose(pnl, pnl_running), "accounting identity violated"
    out = {"pnl": pnl, "q": q, "n_fills": n_fills}
    if record:
        out["paths"] = {key: np.array(v).T for key, v in paths.items()}
    return out


def gate1(n_paths=100):
    """Gate 1: compare inventory vs symmetric (constant average spread) strategy at gamma=0.1 over 100 paths."""
    print(f"[Gate 1] s0={S0}, T={T}, sigma={SIGMA}, dt={DT}, gamma={GAMMA}, k={K}, A={A}, "
          f"{n_paths} paths, seed {SEED}")
    print(f"{'strategy':>10} {'PnL mean':>9} {'PnL std':>8} {'q mean':>7} {'q std':>6} "
          f"{'mean|q|':>8} {'fills':>6}")
    res = {}
    for strat in ("inventory", "symmetric"):
        r = simulate(strat, n_paths=n_paths)
        res[strat] = r
        print(f"{strat:>10} {r['pnl'].mean():>9.2f} {r['pnl'].std():>8.2f} {r['q'].mean():>7.2f} "
              f"{r['q'].std():>6.2f} {np.abs(r['q']).mean():>8.2f} {r['n_fills'].mean():>6.1f}")
    assert np.abs(res["inventory"]["q"]).mean() < np.abs(res["symmetric"]["q"]).mean(), \
        "inventory strategy must have smaller mean |final q|"
    print("Gate 1 asserts passed.")


# Paper reference rows (Avellaneda & Stoikov 2008, Tables 1-3, 1000 simulations):
# gamma -> (inventory row, symmetric row), each (avg spread, profit, std profit, final q, std final q)
PAPER = {0.1: ((1.49, 65.0, 6.6, 0.08, 2.9), (1.49, 68.4, 12.7, 0.26, 8.4)),
         0.01: ((1.35, 68.6, 8.7, 0.12, 5.1), (1.35, 68.8, 12.8, 0.09, 8.7)),
         1.0: ((3.02, 31.4, 5.0, 0.02, 1.7), (3.02, 44.0, 11.0, 0.00, 5.1))}


def summary(strategy, gamma, n_paths=1000):
    """Run one config and return (avg spread, PnL mean, PnL std, q mean, q std, mean|q|)."""
    r = simulate(strategy, gamma=gamma, n_paths=n_paths)
    return (avg_spread(gamma), r["pnl"].mean(), r["pnl"].std(), r["q"].mean(), r["q"].std(),
            np.abs(r["q"]).mean())


def gate2(n_paths=1000):
    """Gate 2: recreate Table 1 (gamma 0.01/0.1/0.5 inventory + symmetric at 0.1) and compare to the paper."""
    print(f"[Gate 2] {n_paths} paths, seed {SEED}, same mid/fill draws for every row")
    head = (f"{'strategy':>10} {'gamma':>6} {'avg spread':>10} {'PnL mean':>9} {'PnL std':>8} "
            f"{'q mean':>7} {'q std':>6} {'mean|q|':>8}")
    rows = {}

    def show(label, strategy, gamma):
        rows[(strategy, gamma)] = summary(strategy, gamma, n_paths)
        sp, pm, ps, qm, qs, qa = rows[(strategy, gamma)]
        print(f"{strategy:>10} {gamma:>6.2f} {sp:>10.2f} {pm:>9.2f} {ps:>8.2f} {qm:>7.2f} {qs:>6.2f} {qa:>8.2f}")

    print("Table 1 (as spec'd)")
    print(head)
    for g in (0.01, 0.1, 0.5):
        show("inv", "inventory", g)
    show("sym", "symmetric", 0.1)
    print("\nExtra rows for comparison with the paper's Tables 2-3 (not in the spec)")
    print(head)
    show("inv", "inventory", 1.0)
    show("sym", "symmetric", 0.01)
    show("sym", "symmetric", 1.0)

    print("\nPaper vs ours (spread, profit, std profit, final q, std final q)")
    for g, (p_inv, p_sym) in PAPER.items():
        for name, paper in (("inventory", p_inv), ("symmetric", p_sym)):
            ours = rows[(name, g)][:5]
            print(f"gamma={g:<5} {name:>9}  paper " + " ".join(f"{x:>7.2f}" for x in paper)
                  + "\n" + " " * 26 + "ours  " + " ".join(f"{x:>7.2f}" for x in ours))

    inv, sym = rows[("inventory", 0.1)], rows[("symmetric", 0.1)]
    assert inv[2] < sym[2], "inventory PnL std must be below symmetric PnL std (gamma=0.1)"
    mean_abs_q = [rows[("inventory", g)][5] for g in (0.01, 0.1, 0.5)]
    assert mean_abs_q[0] > mean_abs_q[1] > mean_abs_q[2], "higher gamma must lower mean |final q|"
    print("\nGate 2 asserts passed.")


if __name__ == "__main__":
    gate1()
    print()
    gate2()

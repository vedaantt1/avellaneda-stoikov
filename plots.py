"""Plots for the Avellaneda-Stoikov recreation: quotes, inventory paths, PnL distributions."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from avellaneda_stoikov import simulate, T, DT, GAMMA

N_PATHS = 1000


def plot_quotes(inv):
    """Save mid price, reservation price and bid/ask quotes for path 0 of the inventory strategy."""
    p = {k: v[0] for k, v in inv["paths"].items()}
    t = np.arange(len(p["s"])) * DT
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(t, p["s"], color="k", lw=1.0, label="mid price s")
    ax.plot(t, p["r"], color="tab:orange", lw=1.0, label="reservation price r")
    ax.step(t[:-1], p["bid"], where="post", color="tab:blue", lw=0.7, alpha=0.8, label="bid")
    ax.step(t[:-1], p["ask"], where="post", color="tab:red", lw=0.7, alpha=0.8, label="ask")
    ax.set(xlabel="time t", ylabel="price", title=f"Mid, reservation price and quotes (inventory strategy, gamma={GAMMA}, path 0)")
    ax.legend(ncol=4, loc="upper left")
    fig.tight_layout()
    fig.savefig("quotes_path.png", dpi=130)
    plt.close(fig)


def plot_inventory(inv, sym, n_show=10):
    """Save inventory paths of the first n_show paths: inventory strategy vs symmetric."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, res, name in ((axes[0], inv, "inventory"), (axes[1], sym, "symmetric")):
        t = np.arange(res["paths"]["q"].shape[1]) * DT
        for i in range(n_show):
            ax.plot(t, res["paths"]["q"][i], lw=0.7)
        ax.axhline(0, color="k", lw=0.5)
        ax.set(xlabel="time t", title=f"{name} strategy (gamma={GAMMA}), {n_show} paths")
    axes[0].set_ylabel("inventory q")
    fig.tight_layout()
    fig.savefig("inventory_paths.png", dpi=130)
    plt.close(fig)


def plot_pnl(inv, sym):
    """Save overlaid final-PnL histograms for both strategies."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bins = np.linspace(min(inv["pnl"].min(), sym["pnl"].min()), max(inv["pnl"].max(), sym["pnl"].max()), 50)
    ax.hist(inv["pnl"], bins=bins, alpha=0.6, label=f"inventory (mean {inv['pnl'].mean():.1f}, std {inv['pnl'].std():.1f})")
    ax.hist(sym["pnl"], bins=bins, alpha=0.6, label=f"symmetric (mean {sym['pnl'].mean():.1f}, std {sym['pnl'].std():.1f})")
    ax.set(xlabel="final PnL", ylabel="paths", title=f"PnL distribution, {N_PATHS} paths, gamma={GAMMA}")
    ax.legend()
    fig.tight_layout()
    fig.savefig("pnl_hist.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    inv = simulate("inventory", n_paths=N_PATHS, record=True)
    sym = simulate("symmetric", n_paths=N_PATHS, record=True)
    plot_quotes(inv)
    plot_inventory(inv, sym)
    plot_pnl(inv, sym)
    print("saved quotes_path.png, inventory_paths.png, pnl_hist.png")

"""
Figures for the report. Each figure has its own function and its own file in
figures/, which is overwritten every time the figure is drawn.

Run with:
    python plots.py          # draw every figure whose results file exists
    python plots.py 3 4      # draw only figures 3 and 4

Figure                                    Reads                       Owner
 1  PER vs number of links (Howitt)       results/validation.npz      George (draft)
 2  Signal drop from bodies vs distance   results/validation.npz      George (draft)
 3  BER vs crowd density                  results/scenario_a*.npz     George
 4  CDF of the BER per link               results/scenario_a.npz      George
 5  BER vs local density (B over A)       results/scenario_b.npz      Paolo
 6  BER and people remaining vs time      results/scenario_b.npz      Paolo
 7  BER map of the platform               results/scenario_b.npz      Paolo
"""

import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")                   
import matplotlib.pyplot as plt
import numpy as np
import params as p

# ---------------------------------------------------------------- Settings and styles

RESULTS = Path("results")
FIGURES = Path("figures")

# Colours (fixed order) and the style of the reference lines
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
GREY = "#666666"
Z_95 = 1.96          # 95 % confidence interval of a mean: mean +- 1.96 * std / sqrt(n_seeds)

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e0e0e0", "grid.linewidth": 0.6,
                     "lines.linewidth": 2, "savefig.dpi": 200})


def mean_ci(x):
    """Mean over the seeds (last axis) and the half-width of its 95 % confidence interval."""
    return x.mean(axis=-1), Z_95 * x.std(axis=-1, ddof=1) / np.sqrt(x.shape[-1])


def ber_limit_line(ax, horizontal=True):
    """The 10^-3 limit as a grey dashed reference line."""
    line = ax.axhline if horizontal else ax.axvline
    line(p.BER_LIMIT, color=GREY, linestyle=":", linewidth=1.2, label="BER limit $10^{-3}$")


# ---------------------------------------------------------------- Validation

def fig1_howitt_per():
    """Simulated PER next to Howitt's formula vs the number of links N (check 1)."""
    r = np.load(RESULTS / "validation.npz")
    n = r["n_links"]
    m, ci = mean_ci(r["per"])                         # mean and 95 % CI over the runs
    N = np.arange(2, n.max() + 1)
    q = p.PACKET_RATE * 2 * p.TAU_P / p.N_CHANNELS    # same formula as validation.howitt_per
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(N, 1 - (1 - q) ** (N - 1), color=GREY, linewidth=1.5, label="Howitt's formula")
    ax.errorbar(n, m, yerr=ci, fmt="o", markersize=7, color=COLORS[0], capsize=3,
                label="simulated (mean, 95 % CI)")
    ax.set_xscale("log")
    ax.set_xticks(n, [str(x) for x in n])
    ax.minorticks_off()
    ax.set_xlabel("Number of links N (log scale)")
    ax.set_ylabel("Packet error rate (share of packets lost)")
    ax.set_ylim(0, 1)
    ax.set_title("Validation 1: collisions, all links at equal loss")
    ax.legend(fontsize=8)
    return fig


def fig2_body_drop(densities=(0.1, 0.5, 1, 6)):
    """Mean drop in received power caused by bodies vs distance, with Humaid's 16.5 dB (check 2)."""
    r = np.load(RESULTS / "validation.npz")
    bins = r["distance_bins"]
    centres = (bins[:-1] + bins[1:]) / 2
    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    for density, color in zip(densities, COLORS):
        d = list(r["densities"]).index(density)
        ax.plot(centres, r["drop_by_distance"][d], marker="o", markersize=4, color=color,
                label=f"{density:g} persons/m²")
    ax.axhline(float(r["humaid_drop"]), color=GREY, linestyle=":", linewidth=1.2,
               label=f"Humaid and Moustafa: up to {float(r['humaid_drop']):g} dB (measured)")
    ax.axhline(p.BODY_LOSS_MAX_DB, color=GREY, linestyle="--", linewidth=1,
               label=f"model maximum {p.BODY_LOSS_MAX_DB:g} dB")
    ax.set_xlabel("Distance between the two people [m]")
    ax.set_ylabel("Drop in received power from bodies [dB]")
    ax.set_xlim(0, bins[-1])
    ax.set_ylim(0, p.BODY_LOSS_MAX_DB + 3)
    ax.set_title("Validation 2: crowded vs uncrowded")
    ax.legend(fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.15))
    return fig


# ---------------------------------------------------------------- Scenario A 

def fig3_ber_vs_density():
    """Mean and 95th-percentile BER vs density, with and without bodies, 95 % CI over the seeds."""
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    runs = [("scenario_a.npz", "with bodies", COLORS[0]),
            ("scenario_a_nobodies.npz", "without bodies", COLORS[1])]
    for name, label, color in runs:
        if not (RESULTS / name).exists():
            print(f"  {name} not found, curve '{label}' left out")
            continue
        r = np.load(RESULTS / name)
        for key, stat, style in (("mean_ber", "mean", "-"), ("p95_ber", "95th pct.", "--")):
            m, ci = mean_ci(r[key])
            ax.plot(r["densities"], m, style, marker="o", markersize=4, color=color,
                    label=f"{stat}, {label}")
            ax.fill_between(r["densities"], m - ci, m + ci, color=color, alpha=0.2, linewidth=0)
    ber_limit_line(ax)
    # Log axis because the densities go from 0.05 to 6 (factor 120): on a linear
    # axis the five lowest densities would sit on top of each other.
    # The ticks show the simulated densities themselves.
    ax.set_xscale("log")
    ax.set_xticks(p.DENSITIES, [f"{x:g}" for x in p.DENSITIES])
    ax.minorticks_off()
    ax.set_yscale("log")
    ax.set_xlabel("Crowd density [persons/m²] (log scale)")
    ax.set_ylabel("BER per link [bit errors / bit]")
    ax.set_title("Scenario A: BER vs crowd density (bands: 95 % CI over seeds)")
    ax.legend(fontsize=8)
    return fig


def fig4_ber_cdf(densities=(0.05, 0.2, 1, 6)):
    """CDF of the BER of every measured link (all seeds together) for a few densities."""
    r = np.load(RESULTS / "scenario_a.npz")
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for density, color in zip(densities, COLORS):
        d = list(r["densities"]).index(density)
        ber = r["ber_links"][d].ravel()
        ber = np.sort(ber[~np.isnan(ber)])
        share = np.arange(1, ber.size + 1) / ber.size
        if np.any(ber == 0):
            print(f"  {density:g} persons/m²: {np.sum(ber == 0)} links with BER 0 are left out of the log axis")
        ax.plot(ber, share, color=color, label=f"{density:g} persons/m²")
    ber_limit_line(ax, horizontal=False)
    ax.set_xscale("log")
    ax.set_xlabel("BER per link [bit errors / bit] (log scale)")
    ax.set_ylabel("Share of links with lower BER (CDF)")
    ax.set_ylim(0, 1)
    ax.set_title("Scenario A: distribution of BER over links")
    ax.legend(fontsize=8)
    return fig


# ---------------------------------------------------------------- Scenario B

def fig5_b_ber_vs_local_density():
    """BER of people in the moving crowd (scenario_b.npz: ber) vs their local_density,
    drawn over the scenario A mean-BER curve (scenario_a.npz)."""
    raise NotImplementedError("figure 5: to be written by Paolo")


def fig6_b_ber_over_time():
    """Mean and 95th-percentile BER and the number of people still on the platform
    (active) vs time (times_s). Two panels, one y-axis each."""
    raise NotImplementedError("figure 6: to be written by Paolo")


def fig7_b_ber_map():
    """Each person's position (positions) coloured by BER, at two moments (e.g. 10 s and 40 s)."""
    raise NotImplementedError("figure 7: to be written by Paolo")


# ----------------------------------------------------------------

FIGS = {1: fig1_howitt_per, 2: fig2_body_drop, 3: fig3_ber_vs_density, 4: fig4_ber_cdf,
        5: fig5_b_ber_vs_local_density, 6: fig6_b_ber_over_time, 7: fig7_b_ber_map}


def main():
    chosen = [int(a) for a in sys.argv[1:]] or list(FIGS)
    FIGURES.mkdir(exist_ok=True)
    for n in chosen:
        draw = FIGS[n]
        try:
            fig = draw()
        except (NotImplementedError, FileNotFoundError) as e:
            print(f"Figure {n} skipped: {e}")
            continue
        fig.tight_layout()
        out = FIGURES / f"{draw.__name__}.png"
        fig.savefig(out)
        plt.close(fig)
        print(f"Figure {n} saved: {out}")


if __name__ == "__main__":
    main()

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
 5  BER vs local density (B over A)       results/scenario_b_runs/    Paolo
 6  BER and people remaining vs time      results/scenario_b_runs/    Paolo
 7  BER map of the platform (first seed)   results/scenario_b_runs/    Paolo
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

def load_scenario_b_runs():
    """Load the runs listed in the latest batch summary, or a legacy single run."""
    summary = RESULTS / "scenario_b_summary.npz"
    runs_dir = RESULTS / "scenario_b_runs"
    if summary.exists():
        with np.load(summary) as data:
            seeds = data["seeds"].copy()
        paths = [runs_dir / f"seed_{int(seed)}.npz" for seed in seeds]
    else:
        paths = sorted(runs_dir.glob("seed_*.npz"))
        if not paths and (RESULTS / "scenario_b.npz").exists():
            paths = [RESULTS / "scenario_b.npz"]
    if not paths:
        raise FileNotFoundError("no Scenario B run files found; run scenario_b.py first")

    runs = []
    for path in paths:
        with np.load(path) as data:
            runs.append({key: data[key].copy() for key in data.files})
    return runs


def fig5_b_ber_vs_local_density():
    """BER of people in moving-crowd runs vs local density,
    drawn over the scenario A mean-BER curve (scenario_a.npz)."""
    runs = load_scenario_b_runs()
    static = np.load(RESULTS / "scenario_a.npz")

    fig, ax = plt.subplots(figsize=(6.4, 4.2))

    # Scenario A: mean across seeds, with a 95 % confidence interval.
    mean, ci = mean_ci(static["mean_ber"])
    ax.plot(static["densities"], mean, color=COLORS[0], marker="o", markersize=4,
            label="Scenario A: mean BER")
    ax.fill_between(static["densities"], mean - ci, mean + ci, color=COLORS[0], alpha=0.18,
                    linewidth=0, label="Scenario A: 95 % CI")

    # Bin each run separately, then average the run-level statistics so each
    # seed contributes equally even if its evacuation takes longer.
    valid_values = [
        (run["local_density"].ravel(), run["ber"].ravel())
        for run in runs
    ]
    finite_density = [d[np.isfinite(d)] for d, _ in valid_values if np.isfinite(d).any()]
    if not finite_density:
        raise ValueError("scenario_b.npz contains no finite BER and density samples")
    bin_width = 0.25
    upper = max(bin_width, np.ceil(max(np.max(d) for d in finite_density) / bin_width) * bin_width)
    edges = np.arange(0.0, upper + bin_width * 1.01, bin_width)
    centres, means, mean_cis, p95s = [], [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        run_means, run_p95s = [], []
        for density, ber in valid_values:
            in_bin = np.isfinite(density) & np.isfinite(ber) & (density >= lo) & (density < hi)
            if np.any(in_bin):
                run_means.append(np.mean(ber[in_bin]))
                run_p95s.append(np.percentile(ber[in_bin], 95))
        if run_means:
            centres.append((lo + hi) / 2)
            means.append(np.mean(run_means))
            mean_cis.append(
                Z_95 * np.std(run_means, ddof=1) / np.sqrt(len(run_means))
                if len(run_means) > 1 else 0.0
            )
            p95s.append(np.mean(run_p95s))
    ax.plot(centres, means, color=COLORS[1], marker="o", markersize=4,
            label=f"Scenario B: mean BER ({len(runs)} seeds, 0.25 bins)")
    ax.fill_between(centres, np.maximum(0, np.asarray(means) - mean_cis),
                    np.asarray(means) + mean_cis, color=COLORS[1], alpha=0.18,
                    linewidth=0, label="Scenario B: 95 % CI")
    ax.plot(centres, p95s, color=COLORS[1], linestyle="--",
            label="Scenario B: mean 95th percentile")
    ber_limit_line(ax)
    ax.set_xlabel("Local crowd density [persons/m²]")
    ax.set_ylabel("BER per link [bit errors / bit]")
    ax.set_ylim(bottom=0)
    ax.set_title("Scenario B: BER vs local density")
    ax.legend(fontsize=8)
    return fig


def fig6_b_ber_over_time():
    """Mean and 95th-percentile BER and the number of people still on the platform
    (active) vs time, averaged over runs."""
    runs = load_scenario_b_runs()
    n_steps = max(run["times_s"].size for run in runs)
    times = np.arange(1, n_steps + 1, dtype=float) * p.DT
    mean_runs = np.full((len(runs), n_steps), np.nan)
    p95_runs = np.full((len(runs), n_steps), np.nan)
    people_runs = np.full((len(runs), n_steps), np.nan)

    for run_i, run in enumerate(runs):
        n_run_steps = run["times_s"].size
        for step, row in enumerate(run["ber"]):
            samples = row[np.isfinite(row)]
            if samples.size:
                mean_runs[run_i, step] = np.mean(samples)
                p95_runs[run_i, step] = np.percentile(samples, 95)
        people_runs[run_i, :n_run_steps] = np.sum(run["active"], axis=1)
        if bool(run["completed"]):
            people_runs[run_i, n_run_steps:] = 0

    def mean_and_ci(values):
        mean = np.full(values.shape[1], np.nan)
        ci = np.full(values.shape[1], np.nan)
        for step in range(values.shape[1]):
            samples = values[:, step]
            samples = samples[np.isfinite(samples)]
            if samples.size:
                mean[step] = np.mean(samples)
                ci[step] = (Z_95 * np.std(samples, ddof=1) / np.sqrt(samples.size)
                            if samples.size > 1 else 0.0)
        return mean, ci

    mean, mean_ci_time = mean_and_ci(mean_runs)
    p95, _ = mean_and_ci(p95_runs)
    people_left, people_ci = mean_and_ci(people_runs)

    fig, (ax_ber, ax_people) = plt.subplots(2, 1, figsize=(6.4, 6.0), sharex=True)
    ax_ber.plot(times, mean, color=COLORS[0], label="Mean BER")
    ax_ber.fill_between(times, np.maximum(0, mean - mean_ci_time), mean + mean_ci_time,
                        color=COLORS[0], alpha=0.18, linewidth=0,
                        label="Mean BER: 95 % CI")
    ax_ber.plot(times, p95, color=COLORS[1], linestyle="--", label="95th-percentile BER")
    ber_limit_line(ax_ber)
    ax_ber.set_ylabel("BER per link")
    ax_ber.set_ylim(bottom=0)
    ax_ber.set_title(f"Scenario B: link quality and evacuation ({len(runs)} seeds)")
    ax_ber.legend(fontsize=8)

    ax_people.plot(times, people_left, color=COLORS[2])
    ax_people.fill_between(times, np.maximum(0, people_left - people_ci),
                           people_left + people_ci, color=COLORS[2], alpha=0.18,
                           linewidth=0)
    ax_people.set_xlabel("Time [s]")
    ax_people.set_ylabel("People still on platform")
    ax_people.set_ylim(bottom=0)
    return fig


def fig7_b_ber_map():
    """Show positions and BER for the first seed in the Scenario B batch."""
    r = load_scenario_b_runs()[0]
    times = r["times_s"]
    targets = (10.0, 40.0)
    fig = plt.figure(figsize=(10.5, 4.6))
    grid = fig.add_gridspec(1, 3, width_ratios=(1.0, 1.0, 0.045), wspace=0.2)
    ax_left = fig.add_subplot(grid[0, 0])
    ax_right = fig.add_subplot(grid[0, 1], sharex=ax_left, sharey=ax_left)
    colorbar_ax = fig.add_subplot(grid[0, 2])
    axes = (ax_left, ax_right)
    scatter = None
    platform_length, platform_width = p.PLATFORM
    exit_low = (platform_width - p.EXIT_WIDTH) / 2
    exit_high = (platform_width + p.EXIT_WIDTH) / 2

    for ax, target in zip(axes, targets):
        i = int(np.argmin(np.abs(times - target)))
        positions = r["positions"][i]
        ber = r["ber"][i]
        valid = (r["active"][i] & np.isfinite(ber)
                 & np.all(np.isfinite(positions), axis=1))
        if np.any(valid):
            scatter = ax.scatter(positions[valid, 0], positions[valid, 1], c=ber[valid],
                                 cmap="viridis", vmin=0, vmax=0.5, s=14, linewidths=0)
        ax.plot([platform_length, platform_length], [exit_low, exit_high],
                color=COLORS[2], linewidth=4, solid_capstyle="butt", label="Exit")
        ax.set_xlim(0, platform_length + 1)
        ax.set_ylim(0, platform_width)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("Platform length [m]", fontsize=9)
        ax.set_title(f"t = {times[i]:.1f} s · {int(np.sum(r['active'][i]))} people",
                     fontsize=11, pad=7)
    axes[0].set_ylabel("Platform width [m]")
    if scatter is not None:
        fig.colorbar(scatter, cax=colorbar_ax, label="BER per link")
    else:
        colorbar_ax.set_visible(False)
    fig.suptitle(f"Scenario B: spatial distribution of BER (seed {int(r['seed'])})")
    # The colour bar has its own GridSpec column; main() skips tight_layout here.
    fig.subplots_adjust(left=0.08, right=0.96, bottom=0.14, top=0.85, wspace=0.2)
    return fig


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
        if n != 7:
            fig.tight_layout()
        out = FIGURES / f"{draw.__name__}.png"
        fig.savefig(out)
        plt.close(fig)
        print(f"Figure {n} saved: {out}")


if __name__ == "__main__":
    main()

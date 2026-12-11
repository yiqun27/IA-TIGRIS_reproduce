#!/usr/bin/env python3
"""Analyze IA-TIGRIS Batch 1-3 Monte Carlo results and generate publication-ready figures."""

import json
import os
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent
FIG_DIR = BASE_DIR / "figures"
BENCH_JSON = BASE_DIR.parent / "tier1_results" / "ipp_planners_benchmark.json"

# Method registry: (key, display_name, subdir, file_prefix, paper_ref, color, linestyle)
METHODS = [
    ("ia-tigris", "IA-TIGRIS", "batch1_all6", "ia-tigris", "25.36 ± 2.3%", "#1f77b4", "-"),
    ("tigris_noreplan", "TIGRIS (No Replan)", "batch2_tigris_noreplan", "tigris", "21.72 ± 1.9%", "#ff7f0e", "-"),
    ("ia-tigris_norecycle", "IA-TIGRIS (No Recycle)", "batch3_norecycle", "ia-tigris", "23.1 ± 3.3% (V-C1)", "#17becf", "--"),
    ("primtreebnb", "ReASC (primtreebnb)", "batch1_all6", "primtreebnb", "18.37 ± 1.5%", "#2ca02c", "-"),
    ("greedy", "Greedy", "batch1_all6", "greedy", "17.97 ± 2.0%", "#d62728", "-"),
    ("mcts_search", "MCTS", "batch1_all6", "mcts_search", "17.11 ± 1.4%", "#9467bd", "-"),
    ("random", "Random", "batch1_all6", "random", "6.61 ± 0.6%", "#8c564b", "-"),
    ("rect_coverage", "Coverage", "batch1_all6", "rect_coverage", "4.09 ± 0.7%", "#7f7f7f", "-"),
]


def load_trial_series(csv_path: Path):
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()
    if df.empty or "average_entropy" not in df.columns or "time" not in df.columns:
        return None
    t = df["time"].to_numpy(dtype=float)
    h = df["average_entropy"].to_numpy(dtype=float)
    h0 = h[0]
    if h0 <= 0:
        return None
    t_rel = t - t[0]
    red = (h0 - h) / h0 * 100.0
    return {
        "t_rel": t_rel,
        "red": red,
        "h0": float(h0),
        "hend": float(h[-1]),
        "final_red": float(red[-1]),
    }


def collect_all_trials():
    records = {}
    for key, label, subdir, prefix, paper_ref, color, ls in METHODS:
        folder = BASE_DIR / subdir
        trials = []
        if folder.exists():
            pattern = re.compile(rf"^{re.escape(prefix)}_search_map_metrics_(\d+)\.csv$")
            matched = []
            for p in folder.iterdir():
                m = pattern.match(p.name)
                if m:
                    matched.append((int(m.group(1)), p))
            matched.sort(key=lambda x: x[0])
            for trial_idx, p in matched:
                data = load_trial_series(p)
                if data is not None:
                    data["trial"] = trial_idx
                    trials.append(data)
        records[key] = {
            "label": label,
            "subdir": subdir,
            "prefix": prefix,
            "paper_ref": paper_ref,
            "color": color,
            "ls": ls,
            "trials": trials,
        }
    return records


def save_table1_summary(records):
    rows = []
    for key, _, _, _, _, _, _ in METHODS:
        info = records[key]
        trials = info["trials"]
        n = len(trials)
        if n == 0:
            continue
        vals = np.array([t["final_red"] for t in trials], dtype=float)
        mean = float(np.mean(vals))
        std = float(np.std(vals, ddof=1)) if n > 1 else 0.0
        ci_z = 1.96 * std / np.sqrt(n) if n > 1 else 0.0
        ci_t = float(stats.t.ppf(0.975, df=n - 1) * std / np.sqrt(n)) if n > 1 else 0.0
        rows.append({
            "Method": info["label"],
            "n": n,
            "Mean (%)": round(mean, 2),
            "Std (%)": round(std, 2),
            "95% CI z (±%)": round(ci_z, 2),
            "95% CI t (±%)": round(ci_t, 2),
            "Paper Ref (15,000 m)": info["paper_ref"],
        })

    df = pd.DataFrame(rows)
    df.to_csv(FIG_DIR / "table1_summary.csv", index=False)

    md_lines = [
        "# Table I Reproduction Summary (15,000 m Budget, Fixed Seeds)\n",
        "| Method | n | Mean ± Std (%) | Mean ± 95% CI (z) | Mean ± 95% CI (t) | Paper Ref (15,000 m) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['Method']} | {r['n']} | {r['Mean (%)']:.2f} ± {r['Std (%)']:.2f}% | "
            f"{r['Mean (%)']:.2f} ± {r['95% CI z (±%)']:.2f}% | "
            f"{r['Mean (%)']:.2f} ± {r['95% CI t (±%)']:.2f}% | {r['Paper Ref (15,000 m)']} |"
        )
    (FIG_DIR / "table1_summary.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return df


def plot_fig12_entropy_over_time(records):
    t_grid = np.arange(0.0, 305.0, 5.0)
    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=300)
    plotted = 0
    for key, _, _, _, _, _, _ in METHODS:
        info = records[key]
        trials = info["trials"]
        if not trials:
            continue
        interp_matrix = []
        for tr in trials:
            t_rel = tr["t_rel"]
            red = tr["red"]
            # Ensure monotonic time for np.interp
            order = np.argsort(t_rel)
            y = np.interp(t_grid, t_rel[order], red[order], left=red[order][0], right=red[order][-1])
            interp_matrix.append(y)
        arr = np.vstack(interp_matrix)
        mean_curve = np.mean(arr, axis=0)
        n = arr.shape[0]
        if n > 1:
            std_curve = np.std(arr, axis=0, ddof=1)
            ci95 = 1.96 * std_curve / np.sqrt(n)
        else:
            ci95 = np.zeros_like(mean_curve)

        ax.plot(t_grid, mean_curve, label=f"{info['label']} (n={n})",
                color=info["color"], linestyle=info["ls"], linewidth=2.2)
        if key != "ia-tigris_norecycle" and n > 1:
            ax.fill_between(t_grid, mean_curve - ci95, mean_curve + ci95,
                            color=info["color"], alpha=0.14)
        plotted += 1

    if plotted == 0:
        plt.close(fig)
        return
    ax.set_title("Percent Reduction in Entropy Over Simulation Time (15,000 m Budget)", fontsize=12)
    ax.set_xlabel("Simulation Time (s)", fontsize=11)
    ax.set_ylabel("Entropy Reduction (%)", fontsize=11)
    ax.set_xlim(0, 300)
    ax.set_ylim(bottom=0)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig12_entropy_over_time.png", dpi=300)
    fig.savefig(FIG_DIR / "fig12_entropy_over_time.pdf")
    plt.close(fig)


def plot_fig13_violin_distribution(records):
    available = [m for m in METHODS if len(records[m[0]]["trials"]) > 0]
    if not available:
        return

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 8.5), dpi=300)

    # Top panel: violin plot across all methods
    data_lists = [[t["final_red"] for t in records[m[0]]["trials"]] for m in available]
    labels = [records[m[0]]["label"] for m in available]
    colors = [records[m[0]]["color"] for m in available]
    positions = np.arange(1, len(available) + 1)

    parts = ax1.violinplot(data_lists, positions=positions, showmeans=True, showmedians=True, showextrema=True)
    for body, c in zip(parts["bodies"], colors):
        body.set_facecolor(c)
        body.set_edgecolor("black")
        body.set_alpha(0.45)
    if "cmeans" in parts:
        parts["cmeans"].set_color("black")
        parts["cmeans"].set_linestyle(":")
        parts["cmeans"].set_linewidth(1.8)
    if "cmedians" in parts:
        parts["cmedians"].set_color("black")
        parts["cmedians"].set_linestyle("-")
        parts["cmedians"].set_linewidth(1.8)

    rng = np.random.default_rng(42)
    for pos, vals, c in zip(positions, data_lists, colors):
        jitter = rng.uniform(-0.08, 0.08, size=len(vals))
        ax1.scatter(np.full(len(vals), pos) + jitter, vals, color=c, edgecolor="black", s=24, zorder=3, alpha=0.85)

    ax1.set_xticks(positions)
    ax1.set_xticklabels(labels, rotation=18, ha="right", fontsize=9)
    ax1.set_ylabel("Final Entropy Reduction (%)", fontsize=10.5)
    ax1.set_title("Distribution Across Planners (Solid = Median, Dotted = Mean)", fontsize=11.5)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.6)

    # Bottom panel: stratified by Low-H0 vs High-H0 (median split based on reference method H0)
    ref_trials = records["ia-tigris"]["trials"] or records[available[0][0]]["trials"]
    h0_by_trial = {t["trial"]: t["h0"] for t in ref_trials}
    median_h0 = float(np.median(list(h0_by_trial.values())))
    low_ids = {tid for tid, h0 in h0_by_trial.items() if h0 <= median_h0}
    high_ids = {tid for tid, h0 in h0_by_trial.items() if h0 > median_h0}

    low_means, low_stds, high_means, high_stds = [], [], [], []
    for m in available:
        trs = records[m[0]]["trials"]
        lv = [t["final_red"] for t in trs if t["trial"] in low_ids]
        hv = [t["final_red"] for t in trs if t["trial"] in high_ids]
        low_means.append(np.mean(lv) if lv else 0.0)
        low_stds.append(np.std(lv, ddof=1) if len(lv) > 1 else 0.0)
        high_means.append(np.mean(hv) if hv else 0.0)
        high_stds.append(np.std(hv, ddof=1) if len(hv) > 1 else 0.0)

    w = 0.36
    ax2.bar(positions - w / 2, low_means, yerr=low_stds, width=w, capsize=3,
            label=f"Low Initial Entropy ($H_0 \\leq {median_h0:.3f}$, n={len(low_ids)})", color="#4c72b0", alpha=0.85)
    ax2.bar(positions + w / 2, high_means, yerr=high_stds, width=w, capsize=3,
            label=f"High Initial Entropy ($H_0 > {median_h0:.3f}$, n={len(high_ids)})", color="#dd8452", alpha=0.85)
    ax2.set_xticks(positions)
    ax2.set_xticklabels(labels, rotation=18, ha="right", fontsize=9)
    ax2.set_ylabel("Mean Entropy Reduction (%)", fontsize=10.5)
    ax2.set_title("Effect of Initial Map Entropy Density ($H_0$ Median Split, Mean ± Std)", fontsize=11.5)
    ax2.legend(fontsize=9, frameon=True)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.6)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig13_violin_distribution.png", dpi=300)
    fig.savefig(FIG_DIR / "fig13_violin_distribution.pdf")
    plt.close(fig)


def plot_fig8_tree_recycle_and_hashmap():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=300)

    # Left panel: Tree size before recycle vs rebuild time from stdout.log
    log_path = BASE_DIR / "batch1_all6" / "stdout.log"
    sizes, times_ms = [], []
    if log_path.exists():
        text = log_path.read_text(encoding="utf-8", errors="ignore")
        pattern = re.compile(
            r"Tree size before recycle\s+(\d+).*?Size of recycled tree is\s+(\d+).*?Time to build tree:\s+([0-9eE.+\-]+)",
            re.S,
        )
        for m in pattern.finditer(text):
            sz_before = int(m.group(1))
            sz_recycled = int(m.group(2))
            dt_sec = float(m.group(3))
            if sz_recycled > 0:
                sizes.append(sz_before)
                times_ms.append(dt_sec * 1000.0)

    if sizes:
        ax1.scatter(sizes, times_ms, color="#1f77b4", alpha=0.65, s=26, edgecolor="white", linewidth=0.4)
        med_ms = float(np.median(times_ms))
        mean_ms = float(np.mean(times_ms))
        ax1.axhline(med_ms, color="#d62728", linestyle="--", linewidth=1.4, label=f"Median: {med_ms:.1f} ms")
        ax1.axhline(mean_ms, color="#ff7f0e", linestyle=":", linewidth=1.4, label=f"Mean: {mean_ms:.1f} ms")
        ax1.set_title(f"Incremental Tree Recycling Time (n={len(sizes)} replans)", fontsize=11)
        ax1.set_xlabel("Tree Size Before Recycle (nodes)", fontsize=10)
        ax1.set_ylabel("Tree Recycle Time (ms)", fontsize=10)
        ax1.legend(fontsize=8.5, frameon=True)
        ax1.grid(True, linestyle=":", alpha=0.6)
    else:
        ax1.text(0.5, 0.5, "No tree recycling logs found yet", ha="center", va="center", transform=ax1.transAxes)
        ax1.set_title("Incremental Tree Recycling Time", fontsize=11)

    # Right panel: Google Benchmark Hashmap vs Non-Hashmap from Tier 1 JSON
    if BENCH_JSON.exists():
        data = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
        bmap = {b["name"]: b["real_time"] / 1e6 for b in data.get("benchmarks", [])}  # ns -> ms
        cases = [("1/10", "Large Map (k=10)"), ("1/8", "Medium Map (k=8)")]
        x = np.arange(len(cases))
        no_hm = [bmap.get(f"BM_SearchMap_Search_Information_Gain/{c[0]}", 0.0) for c in cases]
        with_hm = [bmap.get(f"BM_SearchMap_Search_Information_Gain_Hashmap/{c[0]}", 0.0) for c in cases]
        w = 0.35
        b1 = ax2.bar(x - w / 2, no_hm, width=w, label="Without Hashmap", color="#d62728", alpha=0.85)
        b2 = ax2.bar(x + w / 2, with_hm, width=w, label="With Hashmap (IA-TIGRIS)", color="#2ca02c", alpha=0.85)
        for rect in list(b1) + list(b2):
            h = rect.get_height()
            ax2.text(rect.get_x() + rect.get_width() / 2, h + 1.0, f"{h:.2f} ms", ha="center", va="bottom", fontsize=8.5)
        ax2.set_xticks(x)
        ax2.set_xticklabels([c[1] for c in cases], fontsize=9.5)
        ax2.set_ylabel("Evaluation Time (ms)", fontsize=10)
        ax2.set_title("Belief Map Node Embedding Speedup (Google Benchmark)", fontsize=11)
        ax2.legend(fontsize=8.5, frameon=True)
        ax2.grid(True, axis="y", linestyle=":", alpha=0.6)
    else:
        ax2.text(0.5, 0.5, "Benchmark JSON not found", ha="center", va="center", transform=ax2.transAxes)
        ax2.set_title("Hashmap Benchmark", fontsize=11)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig8_tree_recycle_and_hashmap.png", dpi=300)
    fig.savefig(FIG_DIR / "fig8_tree_recycle_and_hashmap.pdf")
    plt.close(fig)


def plot_trajectories_trial1():
    fig, ax = plt.subplots(figsize=(7.5, 7.5), dpi=300)
    plotted = 0
    for key, label, subdir, prefix, _, color, ls in METHODS:
        p = BASE_DIR / subdir / f"{prefix}_final_path_1.csv"
        if not p.exists():
            continue
        df = pd.read_csv(p)
        df.columns = df.columns.str.strip()
        if df.empty or "x" not in df.columns or "y" not in df.columns:
            continue
        ax.plot(df["x"], df["y"], label=label, color=color, linestyle=ls, linewidth=1.9, alpha=0.9)
        if plotted == 0:
            ax.scatter([df["x"].iloc[0]], [df["y"].iloc[0]], color="black", marker="*", s=130, zorder=5, label="Start Pose")
        plotted += 1

    if plotted == 0:
        plt.close(fig)
        return
    ax.set_xlim(0, 5000)
    ax.set_ylim(0, 5000)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("Trial 1 Executed Flight Trajectories (5,000 × 5,000 m, 15,000 m Budget)", fontsize=11.5)
    ax.set_xlabel("X (m)", fontsize=10.5)
    ax.set_ylabel("Y (m)", fontsize=10.5)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="best", fontsize=8.5, frameon=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "trajectories_trial1.png", dpi=300)
    fig.savefig(FIG_DIR / "trajectories_trial1.pdf")
    plt.close(fig)


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    records = collect_all_trials()
    df = save_table1_summary(records)
    print("=== Table I Summary ===")
    print(df.to_string(index=False))
    plot_fig12_entropy_over_time(records)
    plot_fig13_violin_distribution(records)
    plot_fig8_tree_recycle_and_hashmap()
    plot_trajectories_trial1()
    print(f"\nSaved outputs to: {FIG_DIR}")


if __name__ == "__main__":
    main()

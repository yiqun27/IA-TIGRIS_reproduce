#!/usr/bin/env python3
"""
Analyze Before vs. After for Gated Recycle-Time Dominance Re-Pruning
(prune_on_recycle=true, prune_on_recycle_min_nodes=2000) across all 10 paired seeds
(15,000 m budget), plus sensitivity summary of ungated (min_nodes=0, Trials 1-3).
Generates improvement_summary_10t.{csv,md} and fig_improvement_comparison.{png,pdf}.
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
ORIG_DIR = BASE_DIR / "batch1_all6"
PART1_LOG = BASE_DIR / "batch1_part1_t1_t2" / "stdout.log"
PART2_LOG = BASE_DIR / "batch1_part2_t3_t10" / "stdout.log"
EXP2_DIR = BASE_DIR / "exp2_gated_recycle_prune_10t"
FIG_DIR = BASE_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_search_map_trial(folder: Path, trial: int):
    df = pd.read_csv(folder / f"ia-tigris_search_map_metrics_{trial}.csv")
    df.columns = [c.strip() for c in df.columns]
    h0 = float(df["average_entropy"].iloc[0])
    he = float(df["average_entropy"].iloc[-1])
    red = (h0 - he) / h0 * 100.0
    return {"trial": trial, "h0": h0, "final_red": red}


def extract_orig_all10():
    p1 = PART1_LOG.read_text(encoding="utf-8", errors="ignore")
    p2 = PART2_LOG.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(
        r"Tree size before recycle\s+(\d+).*?Size of recycled tree is\s+(\d+).*?Time to build tree:\s+([0-9eE.+\-]+)",
        re.S,
    )
    recs = []
    for txt, keep_idx in [(p1, {0, 1}), (p2, set(range(8)))]:
        for b in re.split(r"(?=Planner:\s+\S+\s+Trial:\s+\d+)", txt):
            m = re.match(r"Planner:\s+(\S+)\s+Trial:\s+(\d+)", b)
            if m and m.group(1) == "ia-tigris" and int(m.group(2)) in keep_idx:
                recs.extend([(int(x[0]), int(x[1]), float(x[2]) * 1000.0) for x in pat.findall(b)])
    return recs


def extract_exp2_all10():
    txt = (EXP2_DIR / "stdout.log").read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(
        r"Tree size before recycle\s+(\d+).*?Recycle re-pruning active:\s+(true|false).*?Recycled nodes pruned:\s+(\d+).*?Size of recycled tree is\s+(\d+).*?Time to build tree:\s+([0-9eE.+\-]+)",
        re.S,
    )
    return [
        (int(x[0]), x[1] == "true", int(x[2]), int(x[3]), float(x[4]) * 1000.0)
        for x in pat.findall(txt)
    ]


def main():
    rows = []
    ro, ri, h0s = [], [], []
    for t in range(1, 11):
        o = load_search_map_trial(ORIG_DIR, t)
        i = load_search_map_trial(EXP2_DIR, t)
        po = pd.read_csv(ORIG_DIR / f"ia-tigris_planner_metrics_{t}.csv")
        pi = pd.read_csv(EXP2_DIR / f"ia-tigris_planner_metrics_{t}.csv")
        po.columns = [c.strip() for c in po.columns]
        pi.columns = [c.strip() for c in pi.columns]

        ro.append(o["final_red"])
        ri.append(i["final_red"])
        h0s.append(o["h0"])
        rows.append({
            "Trial": t,
            "H0": round(o["h0"], 4),
            "Orig_Entropy_Red_%": round(o["final_red"], 2),
            "Imp_Entropy_Red_%": round(i["final_red"], 2),
            "Diff_%": round(i["final_red"] - o["final_red"], 2),
            "Orig_Mean_Tree": round(float(po["tree_size"].mean()), 1),
            "Imp_Mean_Tree": round(float(pi["tree_size"].mean()), 1),
            "Orig_Max_Tree": int(po["tree_size"].max()),
            "Imp_Max_Tree": int(pi["tree_size"].max()),
            "Orig_Mean_Samples": round(float(po["num_samples"].mean()), 1),
            "Imp_Mean_Samples": round(float(pi["num_samples"].mean()), 1),
        })

    ro = np.array(ro)
    ri = np.array(ri)
    h0s = np.array(h0s)
    diffs = ri - ro
    t_stat, p_val = stats.ttest_rel(ri, ro)
    ci_o = float(stats.t.ppf(0.975, 9) * ro.std(ddof=1) / np.sqrt(10))
    ci_i = float(stats.t.ppf(0.975, 9) * ri.std(ddof=1) / np.sqrt(10))

    med_h0 = float(np.median(h0s))
    low = h0s <= med_h0
    high = h0s > med_h0

    orec = extract_orig_all10()
    irec = extract_exp2_all10()
    osb = np.array([x[0] for x in orec])
    osa = np.array([x[1] for x in orec])
    otm = np.array([x[2] for x in orec])

    isb = np.array([x[0] for x in irec])
    iact = np.array([x[1] for x in irec])
    ipr = np.array([x[2] for x in irec])
    isa = np.array([x[3] for x in irec])
    itm = np.array([x[4] for x in irec])

    pd.DataFrame(rows).to_csv(FIG_DIR / "improvement_summary_10t.csv", index=False)

    md_lines = [
        "# Gated Improvement Evaluation Summary (10 Paired Seeds, `min_nodes=2000`)\n\n",
        "| Metric | Original IA-TIGRIS (n=10) | Improved Gated (n=10) | Change |\n",
        "| :--- | :---: | :---: | :---: |\n",
        f"| Entropy Reduction (Overall, n=10) | {ro.mean():.2f} ± {ro.std(ddof=1):.2f}% | {ri.mean():.2f} ± {ri.std(ddof=1):.2f}% | {diffs.mean():+.2f}% (wins={int((diffs>0).sum())}/10, p={p_val:.4f}) |\n",
        f"| Entropy Reduction (Low-H0 <= {med_h0:.4f}, n=5) | {ro[low].mean():.2f} ± {ro[low].std(ddof=1):.2f}% | {ri[low].mean():.2f} ± {ri[low].std(ddof=1):.2f}% | {(ri[low]-ro[low]).mean():+.2f}% (wins={int((diffs[low]>0).sum())}/5) |\n",
        f"| Entropy Reduction (High-H0 > {med_h0:.4f}, n=5) | {ro[high].mean():.2f} ± {ro[high].std(ddof=1):.2f}% | {ri[high].mean():.2f} ± {ri[high].std(ddof=1):.2f}% | {(ri[high]-ro[high]).mean():+.2f}% (wins={int((diffs[high]>0).sum())}/5) |\n",
        f"| Recycled Tree Mean Size (after) | {osa.mean():.0f} nodes | {isa.mean():.0f} nodes | {(isa.mean()-osa.mean())/osa.mean()*100:+.1f}% |\n",
        f"| Recycled Tree Peak Size (after) | {osa.max()} nodes | {isa.max()} nodes | {(isa.max()-osa.max())/osa.max()*100:+.1f}% |\n",
        f"| Pre-Recycle Peak Tree Size | {osb.max()} nodes | {isb.max()} nodes | {(isb.max()-osb.max())/osb.max()*100:+.1f}% |\n",
        f"| Recycle Latency Median / Mean | {np.median(otm):.1f} / {otm.mean():.1f} ms | {np.median(itm):.1f} / {itm.mean():.1f} ms | {np.median(itm)-np.median(otm):+.1f} / {itm.mean()-otm.mean():+.1f} ms |\n",
        f"| Recycle Latency p90 / Max | {np.percentile(otm,90):.1f} / {otm.max():.1f} ms | {np.percentile(itm,90):.1f} / {itm.max():.1f} ms | {(np.percentile(itm,90)-np.percentile(otm,90))/np.percentile(otm,90)*100:+.1f}% / {(itm.max()-otm.max())/otm.max()*100:+.1f}% |\n",
        f"| Gate Activation & Subtrees Pruned | 0 / {len(orec)} | {iact.sum()} / {len(irec)} ({iact.mean()*100:.1f}%) | {ipr.sum()} pruned ({ipr[iact].mean():.1f}/active) |\n",
    ]
    (FIG_DIR / "improvement_summary_10t.md").write_text("".join(md_lines), encoding="utf-8")

    # 2-panel comparison figure
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.25})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.6), dpi=300)

    # Panel A: Stratified + Overall Entropy Reduction (10 paired seeds)
    cats1 = ["Overall\n(n=10)", f"Low-$H_0$ Sparse\n($H_0\\leq${med_h0:.3f}, n=5)", f"High-$H_0$ Dense\n($H_0>${med_h0:.3f}, n=5)"]
    o_m = [ro.mean(), ro[low].mean(), ro[high].mean()]
    o_s = [ro.std(ddof=1), ro[low].std(ddof=1), ro[high].std(ddof=1)]
    i_m = [ri.mean(), ri[low].mean(), ri[high].mean()]
    i_s = [ri.std(ddof=1), ri[low].std(ddof=1), ri[high].std(ddof=1)]

    x = np.arange(len(cats1))
    w = 0.34
    gap = 0.03
    b1 = ax1.bar(x - w / 2 - gap / 2, o_m, yerr=o_s, capsize=3.5, width=w, color="#4c72b0", label="Original IA-TIGRIS", edgecolor="black", linewidth=0.5, alpha=0.92)
    b2 = ax1.bar(x + w / 2 + gap / 2, i_m, yerr=i_s, capsize=3.5, width=w, color="#55a868", label="Improved (+Gated Re-Pruning)", edgecolor="black", linewidth=0.5, alpha=0.92)

    for idx, (bar_o, bar_i) in enumerate(zip(b1, b2)):
        ax1.text(bar_o.get_x() + bar_o.get_width() / 2, o_m[idx] + o_s[idx] + 0.7, f"{o_m[idx]:.2f}%", ha="center", va="bottom", fontsize=8)
        ax1.text(bar_i.get_x() + bar_i.get_width() / 2, i_m[idx] + i_s[idx] + 0.7, f"{i_m[idx]:.2f}%\n({i_m[idx]-o_m[idx]:+.2f}%)", ha="center", va="bottom", fontsize=7.8)

    ax1.set_xticks(x)
    ax1.set_xticklabels(cats1, fontsize=8.8)
    ax1.set_ylabel("Final Entropy Reduction (%)")
    ax1.set_ylim(0, 49)
    ax1.set_title("Paired Exploration Quality (10 Seeds, Mean ± Std)", fontsize=10.5)
    ax1.legend(loc="upper right", fontsize=8.2, frameon=True)

    # Panel B: Tree Compaction & Latency Profile
    cats2 = ["Mean\nRetained", "Peak\nRetained", "Peak\nPre-Recycle", "Recycle\nMedian (ms)", "Recycle\np90 (ms)"]
    ov2 = [osa.mean(), float(osa.max()), float(osb.max()), float(np.median(otm)), float(np.percentile(otm, 90))]
    iv2 = [isa.mean(), float(isa.max()), float(isb.max()), float(np.median(itm)), float(np.percentile(itm, 90))]
    orel = [100.0] * len(cats2)
    irel = [iv / ov * 100.0 for iv, ov in zip(iv2, ov2)]

    x2 = np.arange(len(cats2))
    c1 = ax2.bar(x2 - w / 2 - gap / 2, orel, width=w, color="#4c72b0", label=f"Original (100%, n={len(orec)})", edgecolor="black", linewidth=0.5)
    c2 = ax2.bar(x2 + w / 2 + gap / 2, irel, width=w, color="#dd8452", label=f"Improved (min_nodes=2000, n={len(irec)})", edgecolor="black", linewidth=0.5)

    lbl_o = [f"{int(round(ov2[0]))}", f"{int(round(ov2[1]))}", f"{int(round(ov2[2]))}", f"{ov2[3]:.0f}ms", f"{ov2[4]:.0f}ms"]
    lbl_i = [
        f"{int(round(iv2[0]))}\n({irel[0]-100:+.0f}%)",
        f"{int(round(iv2[1]))}\n({irel[1]-100:+.0f}%)",
        f"{int(round(iv2[2]))}\n({irel[2]-100:+.0f}%)",
        f"{iv2[3]:.0f}ms\n({irel[3]-100:+.0f}%)",
        f"{iv2[4]:.0f}ms\n({irel[4]-100:+.0f}%)",
    ]
    for idx, (bo, bi) in enumerate(zip(c1, c2)):
        ax2.text(bo.get_x() + bo.get_width() / 2, 102, lbl_o[idx], ha="center", va="bottom", fontsize=7.4)
        if irel[idx] < 80 or irel[idx] > 105:
            ax2.text(bi.get_x() + bi.get_width() / 2, irel[idx] + 2, lbl_i[idx], ha="center", va="bottom", fontsize=7.2, color="black")
        else:
            ax2.text(bi.get_x() + bi.get_width() / 2, irel[idx] / 2, lbl_i[idx], ha="center", va="center", fontsize=6.6, color="white", fontweight="bold")

    ax2.axhline(100.0, color="gray", linestyle="--", linewidth=0.9)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats2, fontsize=8.3)
    ax2.set_ylabel("Relative to Original Baseline (%)")
    ax2.set_ylim(0, 150)
    ax2.set_title("Tree Compaction & Latency Profile (min_nodes=2000)", fontsize=10.5)
    ax2.legend(loc="upper left", fontsize=8.0, frameon=True)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_improvement_comparison.png", dpi=300)
    fig.savefig(FIG_DIR / "fig_improvement_comparison.pdf")
    print("Saved 10-trial improvement_summary_10t.{csv,md} and fig_improvement_comparison.{png,pdf}")


if __name__ == "__main__":
    main()

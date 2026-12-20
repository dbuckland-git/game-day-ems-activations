#!/usr/bin/env python3
"""
Generate publication-grade Figure 1 (300 DPI PNG + vector PDF) from
results/model_results.json using an Okabe-Ito colorblind-safe palette.

Panel A: Pooled time-course trajectory across Pre-game (-2h to 0h), In-game,
         Immediate Post-game (0 to +4h), and Next Day (Day +1, 4-city daily).
Panel B: Forest plot stratified by game salience (All Big-4, NFL, Playoffs,
         Super Bowl) and post-game outcome (Win Only vs. Loss Only).
"""

from __future__ import annotations

import os

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS_JSON = ROOT / "results" / "model_results.json"
OUT_PNG = ROOT / "results" / "figure1.png"
OUT_PDF = ROOT / "results" / "figure1.pdf"

# Okabe-Ito colorblind-safe palette
COLORS = {
    "cardiac_chest_pain": "#0072B2",    # Blue
    "cardiac_arrest": "#D55E00",        # Vermilion
    "stroke_cva": "#009E73",            # Bluish Green
    "low_acuity_control": "#CC79A7",    # Reddish Purple
    "trauma_intox_control": "#E69F00",  # Orange
}

MARKERS = {
    "cardiac_chest_pain": "o",
    "cardiac_arrest": "s",
    "stroke_cva": "D",
    "low_acuity_control": "v",
    "trauma_intox_control": "^",
}

LABELS = {
    "cardiac_chest_pain": "Cardiac / Chest Pain",
    "cardiac_arrest": "Cardiac Arrest (OHCA)",
    "stroke_cva": "Stroke / CVA",
    "low_acuity_control": "Low-Acuity Control",
    "trauma_intox_control": "Trauma / Intox Control",
}


def get_term(res: dict, section: str, spec: str, outcome: str, term: str) -> tuple[float, float, float]:
    td = res[section][spec][outcome]["pooled"]["terms"][term]
    return float(td["irr"]), float(td["ci_low"]), float(td["ci_high"])


def make_figure() -> None:
    res = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 8.8,
            "ytick.labelsize": 8.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(16.8, 7.8),
        gridspec_kw={"width_ratios": [1.0, 1.32]},
    )

    # ------------------------------------------------------------------
    # Panel A: Pooled Time-Course Trajectory
    # ------------------------------------------------------------------
    windows = [
        ("Pre-game\n(-2h to 0)", "primary_tiers", "tier_all_big4", "pre_2h"),
        ("In-game\n(Big-4)", "primary_tiers", "tier_all_big4", "in_game"),
        ("Post-game\n(0 to +4h)", "primary_tiers", "tier_all_big4", "post_0_4h"),
        ("Next Day\n(Day +1, 4-city)", "sensitivities", "daily_all_big4", "any_next_day"),
    ]
    endpoints_a = [
        "cardiac_chest_pain",
        "cardiac_arrest",
        "stroke_cva",
        "low_acuity_control",
        "trauma_intox_control",
    ]
    offsets = [-0.20, -0.10, 0.0, 0.10, 0.20]
    x_base = np.arange(len(windows), dtype=float)

    ax_a.axhline(1.0, color="#444444", linestyle="--", linewidth=1.1, zorder=1)
    ax_a.axvspan(0.55, 1.45, color="#F3F6FA", alpha=0.9, zorder=0)

    for oc, dx in zip(endpoints_a, offsets):
        xs, irrs, ylo, yhi = [], [], [], []
        for idx_w, (_, sec, spec, term) in enumerate(windows):
            irr, lo, hi = get_term(res, sec, spec, oc, term)
            xs.append(x_base[idx_w] + dx)
            irrs.append(irr)
            ylo.append(irr - lo)
            yhi.append(hi - irr)
        ax_a.errorbar(
            xs,
            irrs,
            yerr=[ylo, yhi],
            fmt=MARKERS[oc],
            linestyle="-",
            linewidth=1.25,
            markersize=6.2,
            capsize=3.0,
            elinewidth=1.35,
            color=COLORS[oc],
            label=LABELS[oc],
            zorder=3,
        )

    ax_a.set_xticks(x_base)
    ax_a.set_xticklabels([w[0] for w in windows])
    ax_a.set_xlim(-0.45, 3.45)
    ax_a.set_ylim(0.935, 1.055)
    ax_a.set_ylabel("Pooled Incidence Rate Ratio (95% CI)")
    ax_a.set_title("A. Time-Course Across Big-4 Game Windows", loc="left", pad=10)
    ax_a.grid(axis="y", linestyle=":", alpha=0.45, zorder=0)
    ax_a.legend(
        loc="upper left",
        frameon=True,
        facecolor="white",
        edgecolor="#DDDDDD",
        fontsize=8.3,
        ncol=1,
    )

    # ------------------------------------------------------------------
    # Panel B: Salience Tiers & Win/Loss Outcome Forest Plot
    # ------------------------------------------------------------------
    forest_spec = [
        ("HEADER", "In-Game Salience Tiers", None, None, None),
        ("All Big-4: Cardiac / Chest Pain", "primary_tiers", "tier_all_big4", "cardiac_chest_pain", "in_game"),
        ("All Big-4: Cardiac Arrest (OHCA)", "primary_tiers", "tier_all_big4", "cardiac_arrest", "in_game"),
        ("All Big-4: Stroke / CVA", "primary_tiers", "tier_all_big4", "stroke_cva", "in_game"),
        ("NFL In-Game: Cardiac / Chest Pain", "primary_tiers", "tier_nfl", "cardiac_chest_pain", "nfl_in_game"),
        ("NFL In-Game: Cardiac Arrest (OHCA)", "primary_tiers", "tier_nfl", "cardiac_arrest", "nfl_in_game"),
        ("Playoffs In-Game: Cardiac / Chest Pain", "primary_tiers", "tier_playoffs", "cardiac_chest_pain", "playoff_in_game"),
        ("Playoffs In-Game: Cardiac Arrest (OHCA)", "primary_tiers", "tier_playoffs", "cardiac_arrest", "playoff_in_game"),
        ("Playoffs In-Game: Stroke / CVA", "primary_tiers", "tier_playoffs", "stroke_cva", "playoff_in_game"),
        ("HEADER", "Super Bowl Broadcast Windows", None, None, None),
        ("SB In-Game: Cardiac / Chest Pain", "primary_tiers", "tier_super_bowl", "cardiac_chest_pain", "sb_national_in_game"),
        ("SB Post-Game (0–4h): Cardiac Arrest", "primary_tiers", "tier_super_bowl", "cardiac_arrest", "sb_national_post_only"),
        ("SB Post-Game (0–4h): Trauma / Intox", "primary_tiers", "tier_super_bowl", "trauma_intox_control", "sb_national_post_only"),
        ("SB Next Day (4-city): Trauma / Intox", "sensitivities", "daily_super_bowl", "trauma_intox_control", "sb_national_next_day"),
        ("HEADER", "Post-Game Outcome (0–4h): Win vs. Loss", None, None, None),
        ("Big-4 Win Only: Cardiac / Chest Pain", "modifiers", "mod_win_loss", "cardiac_chest_pain", "win_only_post_0_4h"),
        ("Big-4 Loss Only: Cardiac / Chest Pain", "modifiers", "mod_win_loss", "cardiac_chest_pain", "loss_only_post_0_4h"),
        ("Playoff Win Only: Cardiac / Chest Pain", "modifiers", "mod_playoff_win_loss", "cardiac_chest_pain", "playoff_win_only_post_0_4h"),
        ("Playoff Loss Only: Cardiac / Chest Pain", "modifiers", "mod_playoff_win_loss", "cardiac_chest_pain", "playoff_loss_only_post_0_4h"),
    ]

    n_rows = len(forest_spec)
    y_positions = np.arange(n_rows - 1, -1, -1, dtype=float)

    ax_b.axvline(1.0, color="#444444", linestyle="--", linewidth=1.1, zorder=1)
    ax_b.set_xscale("log")
    ax_b.set_xlim(0.84, 1.88)

    yticks, yticklabels = [], []
    for y_pos, (label, sec, spec, oc, term) in zip(y_positions, forest_spec):
        if label == "HEADER":
            ax_b.text(
                0.845,
                y_pos - 0.08,
                sec,
                fontsize=9.2,
                fontweight="bold",
                color="#222222",
                va="center",
                ha="left",
            )
            ax_b.axhline(y_pos - 0.45, color="#E2E6EC", linewidth=0.8, zorder=0)
            continue

        irr, lo, hi = get_term(res, sec, spec, oc, term)
        col = COLORS[oc]
        mk = MARKERS[oc]
        ax_b.errorbar(
            irr,
            y_pos,
            xerr=[[irr - lo], [hi - irr]],
            fmt=mk,
            color=col,
            markersize=5.8,
            capsize=2.8,
            elinewidth=1.4,
            zorder=3,
        )
        ax_b.text(
            1.41,
            y_pos,
            f"{irr:.3f} ({lo:.3f}–{hi:.3f})",
            va="center",
            ha="left",
            fontsize=8.3,
            color="#222222",
        )
        yticks.append(y_pos)
        yticklabels.append(label)

    ax_b.set_yticks(yticks)
    ax_b.set_yticklabels(yticklabels)
    ticks = [0.85, 0.90, 0.95, 1.00, 1.10, 1.20, 1.35]
    ax_b.set_xticks(ticks)
    ax_b.set_xticklabels([f"{t:.2f}" for t in ticks])
    ax_b.set_xticks([], minor=True)
    ax_b.set_ylim(-0.7, n_rows - 0.1)
    ax_b.set_xlabel("Pooled Incidence Rate Ratio (log scale, 95% CI)")
    ax_b.set_title("B. Salience Tiers, Super Bowl, and Win/Loss Stratification", loc="left", pad=16)
    ax_b.text(1.41, n_rows - 0.45, "IRR (95% CI)", fontsize=8.8, fontweight="bold", color="#222222", ha="left")
    ax_b.grid(axis="x", linestyle=":", alpha=0.45, zorder=0)

    fig.suptitle(
        "Emergency Medical Services Activations During U.S. Professional Sporting Events (2015–2025; N = 18.46 Million Calls)",
        fontsize=12.4,
        fontweight="bold",
        y=0.975,
    )
    fig.text(
        0.04,
        0.015,
        "Hourly conditional quasi-Poisson models (NYC, Cincinnati, Minneapolis; Next Day & SB Next Day pooled with Milwaukee daily) adjusted for city × year × month × weekday × hour strata,\n"
        "nonlinear 4-day lagged temperature spline (3 df), precipitation, federal holidays, and calendar-day–clustered Huber-White sandwich standard errors.",
        fontsize=7.8,
        color="#555555",
    )

    fig.subplots_adjust(left=0.055, right=0.985, top=0.875, bottom=0.115, wspace=0.72)
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG, dpi=300)
    fig.savefig(OUT_PDF)
    plt.close(fig)
    print(f"[SAVED] {OUT_PNG} and {OUT_PDF}", flush=True)


if __name__ == "__main__":
    make_figure()

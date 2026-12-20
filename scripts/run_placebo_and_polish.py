#!/usr/bin/env python3
"""
Step 1 of Phase 3 Part 2:
1. Run negative-control morning placebo check (06:00-10:00 local, non-COVID)
   for any_game_day and playoff_day across NYC, Cincinnati, Minneapolis, and pooled.
   Save to results/placebo_check.json.
2. Clean up the single sparse zero-event separation row in results/results_summary.md
   (tier_super_bowl / stroke_cva / sb_national_post_only: Minneapolis 0 events in
   3 active-stratum hours) so Minneapolis reads NE (0 events) and PM-HKSJ uses the
   2 estimable cities (NYC + Cincinnati).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import analyze as A  # noqa: E402

OUT_PLACEBO = ROOT / "results" / "placebo_check.json"
SUMMARY_MD = ROOT / "results" / "results_summary.md"
RESULTS_JSON = ROOT / "results" / "model_results.json"


def run_placebo() -> dict[str, Any]:
    hourly = A.load_hourly_panel()
    # Map city -> per-cluster game_day and playoff_day indicators
    day_flags: dict[str, dict[str, np.ndarray]] = {}
    for city, h in hourly.items():
        cl = h["cluster_idx"]
        n_cl = int(cl.max() + 1)
        g_day = np.zeros(n_cl, dtype=np.float64)
        p_day = np.zeros(n_cl, dtype=np.float64)
        np.maximum.at(g_day, cl, h["any_in_game"])
        np.maximum.at(p_day, cl, h["playoff_in_game"])
        day_flags[city] = {"any_game_day": g_day, "playoff_day": p_day}

    out: dict[str, Any] = {
        "definition": "Negative-control morning window (hours 06:00-10:00 local, non-COVID 2020-03-01..2021-12-31 excluded)",
        "exposures": {},
    }

    for exp_label in ["any_game_day", "playoff_day"]:
        out["exposures"][exp_label] = {}
        for oc in A.OUTCOMES:
            elig = A.ELIGIBLE_HOURLY[oc]
            city_res: dict[str, Any] = {}
            xs_list, ys_list, off_list, s_list, cl_list = [], [], [], [], []
            nuis_blocks = []
            s_off = cl_off = 0

            for c in elig:
                h = hourly[c]
                mask = (h["hour"] >= 6) & (h["hour"] <= 10) & (h["is_covid_era"] == 0) & (~np.isnan(h[oc]))
                cl_sub = h["cluster_idx"][mask]
                x_exp = day_flags[c][exp_label][cl_sub]
                X_nuis = np.column_stack([
                    h["rcs_0"][mask],
                    h["rcs_1"][mask],
                    h["rcs_2"][mask],
                    h["precip_mm"][mask].astype(np.float64),
                    h["is_holiday"][mask].astype(np.float64),
                ])
                X_c = np.column_stack([x_exp, X_nuis])
                names_c = [exp_label, "rcs_0", "rcs_1", "rcs_2", "precip_mm", "is_holiday"]
                y_c = h[oc][mask]
                off_c = h["log_offset"][mask]
                _, s_c = np.unique(h["stratum_idx"][mask], return_inverse=True)
                _, c_c = np.unique(cl_sub, return_inverse=True)

                fit_c = A.fit_conditional_poisson(s_c, y_c, X_c, names_c, off_c, c_c)
                city_res[c] = fit_c["terms"].get(exp_label, {"estimable": False})

                xs_list.append(x_exp[:, None])
                nuis_blocks.append((c, X_nuis, ["rcs_0", "rcs_1", "rcs_2", "precip_mm", "is_holiday"]))
                ys_list.append(y_c)
                off_list.append(off_c)
                s_list.append(s_c + s_off)
                cl_list.append(c_c + cl_off)
                s_off += int(s_c.max() + 1)
                cl_off += int(c_c.max() + 1)

            n_rows_per = [len(arr) for arr in ys_list]
            n_tot = sum(n_rows_per)
            nuis_cols = []
            nuis_names = []
            rc = 0
            for idx_c, (c, Xn, nnames) in enumerate(nuis_blocks):
                nr = n_rows_per[idx_c]
                blk = np.zeros((n_tot, Xn.shape[1]), dtype=np.float64)
                blk[rc : rc + nr, :] = Xn
                nuis_cols.append(blk)
                nuis_names.extend([f"{c}__{nm}" for nm in nnames])
                rc += nr

            X_pool = np.hstack([np.vstack(xs_list)] + nuis_cols)
            fit_p = A.fit_conditional_poisson(
                np.concatenate(s_list),
                np.concatenate(ys_list),
                X_pool,
                [exp_label] + nuis_names,
                np.concatenate(off_list),
                np.concatenate(cl_list),
            )
            out["exposures"][exp_label][oc] = {
                "cities": city_res,
                "pooled": fit_p["terms"].get(exp_label, {"estimable": False}),
                "pooled_phi": fit_p.get("phi"),
                "pooled_n_obs_active": fit_p.get("n_obs_active"),
                "pooled_events": fit_p.get("total_events"),
            }

    OUT_PLACEBO.parent.mkdir(parents=True, exist_ok=True)
    OUT_PLACEBO.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"[SAVED] {OUT_PLACEBO}")
    return out


def polish_summary_separation() -> None:
    res = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    sb_stroke = res["primary_tiers"]["tier_super_bowl"]["stroke_cva"]
    nyc_td = sb_stroke["cities"]["nyc"]["terms"]["sb_national_post_only"]
    cin_td = sb_stroke["cities"]["cincinnati"]["terms"]["sb_national_post_only"]
    mpl_td = sb_stroke["cities"]["minneapolis"]["terms"]["sb_national_post_only"]
    assert mpl_td["exposed_events"] == 0, f"Unexpected Minneapolis events: {mpl_td}"

    m2 = A.meta_pm_hksj([nyc_td["beta"], cin_td["beta"]], [nyc_td["se_cluster"], cin_td["se_cluster"]])
    assert m2 is not None
    re_str_2 = f"{m2['irr_re']:.3f} ({m2['ci_low_hksj']:.3f}–{m2['ci_high_hksj']:.3f})"
    i2_str_2 = f"{100.0 * m2['I2']:.1f}%"

    text = SUMMARY_MD.read_text(encoding="utf-8")
    old_fragment = "| `stroke_cva` | `sb_national_post_only` | 0.931 (0.730–1.187) | 0.5644 | 0.7620 | 1.01 | 0.973 (0.759–1.247) | 0.552 (0.154–1.980) | 0.000 (0.000–0.000) | 0.0000 | 100.0% | 0.000 (0.000–485165195.410) |"
    new_fragment = f"| `stroke_cva` | `sb_national_post_only` | 0.931 (0.730–1.187) | 0.5644 | 0.7620 | 1.01 | 0.973 (0.759–1.247) | 0.552 (0.154–1.980) | NE (0 events) | — | {i2_str_2} | {re_str_2} |"
    assert old_fragment in text, "Target separation row not found in results_summary.md"
    text = text.replace(old_fragment, new_fragment, 1)
    SUMMARY_MD.write_text(text, encoding="utf-8")
    print(f"[POLISHED] Updated stroke_cva sb_national_post_only row in {SUMMARY_MD}: PM-HKSJ (NYC+Cincy)={re_str_2}, I2={i2_str_2}")


if __name__ == "__main__":
    p_res = run_placebo()
    polish_summary_separation()
    for exp_label, ocs in p_res["exposures"].items():
        print(f"\n=== Pooled Morning Placebo: {exp_label} ===")
        for oc, rec in ocs.items():
            t = rec["pooled"]
            print(f"  {oc:20s}: IRR={t['irr']:.3f} ({t['ci_low']:.3f}-{t['ci_high']:.3f}), p={t['p_value']:.4f}")

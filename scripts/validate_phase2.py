#!/usr/bin/env python3
"""
Validate Phase 2 ingestion and panel outputs and compute summary QC tables,
circadian profiles, year-by-year continuity, stratum identifiability, and
unadjusted descriptive rate ratios (sanity check only).

Pure Python 3 stdlib only.
Outputs:
  - data/processed/phase2_validation_summary.json
"""

from __future__ import annotations

import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

OUTCOMES = [
    "cardiac_chest_pain",
    "cardiac_arrest",
    "stroke_cva",
    "trauma_intox_control",
    "low_acuity_control",
    "all_ems",
]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    raw = root / "data" / "raw"
    proc = root / "data" / "processed"

    summary: dict[str, Any] = {}

    # 1. Games summary
    games_by_city_league: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"total": 0, "regular": 0, "playoff": 0, "super_bowl": 0, "home": 0, "away": 0, "won": 0, "lost": 0, "close": 0, "ot": 0}
    )
    with (raw / "schedules" / "games_all.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            st = games_by_city_league[(r["team_city"], r["league"])]
            st["total"] += 1
            st["playoff" if int(r["is_playoff"]) else "regular"] += 1
            if int(r["is_super_bowl"]):
                st["super_bowl"] += 1
            st["home" if int(r["is_home"]) else "away"] += 1
            if int(r["team_won"]):
                st["won"] += 1
            if int(r["team_lost"]):
                st["lost"] += 1
            if int(r["is_close"]):
                st["close"] += 1
            if int(r["is_overtime"]):
                st["ot"] += 1
    summary["games"] = {f"{k[0]}|{k[1]}": v for k, v in sorted(games_by_city_league.items())}

    # 2. Weather & Holidays completeness
    wx_counts: Counter[str] = Counter()
    wx_missing: Counter[str] = Counter()
    with (raw / "weather" / "weather_daily.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            wx_counts[r["city"]] += 1
            if not (r.get("temp_mean_c") or "").strip():
                wx_missing[r["city"]] += 1
    summary["weather"] = {"days_per_city": dict(wx_counts), "missing_temp_mean": dict(wx_missing)}

    with (raw / "weather" / "us_holidays.csv").open("r", encoding="utf-8") as f:
        summary["holidays_count"] = len(list(csv.DictReader(f)))

    # 3. Hourly panel validation + circadian + continuity + stratum identifiability
    seen_keys: set[tuple[str, str]] = set()
    dup_keys = 0
    missing_wx = 0
    missing_lag_wx = 0
    win_loss_collisions = 0
    dst_two_hour_rows = Counter()
    zero_call_hours = Counter()

    rate_acc: dict[str, dict[str, dict[str, list[float]]]] = defaultdict(
        lambda: defaultdict(lambda: {c: [0.0, 0.0] for c in OUTCOMES})
    )
    city_totals: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOMES})
    city_nostad_totals: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOMES})
    city_hours: Counter[str] = Counter()
    circadian: dict[tuple[str, int], list[float]] = defaultdict(lambda: [0.0, 0.0])
    yearly: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    strata_any: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    strata_nfl: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    strata_po: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])

    with gzip.open(proc / "panel_hourly.csv.gz", "rt", encoding="utf-8") as gz:
        for r in csv.DictReader(gz):
            city = r["city"]
            lh = r["local_hour"]
            hr = int(r["hour"])
            exp_h = float(r["exposure_hours"])
            if (city, lh) in seen_keys:
                dup_keys += 1
            seen_keys.add((city, lh))
            city_hours[city] += 1
            if exp_h > 1.0:
                dst_two_hour_rows[city] += 1
            if not (r.get("temp_mean_c") or "").strip():
                missing_wx += 1
            if not (r.get("temp_lag0_3_c") or "").strip():
                missing_lag_wx += 1
            if int(r["win_only_post_0_4h"]) == 1 and int(r["loss_only_post_0_4h"]) == 1:
                win_loss_collisions += 1

            ae = int(r["all_ems"])
            if ae == 0:
                zero_call_hours[city] += 1
            circadian[(city, hr)][0] += ae
            circadian[(city, hr)][1] += exp_h

            for c in OUTCOMES:
                val_s = (r.get(c) or "").strip()
                ns_s = (r.get(f"nostad_{c}") or "").strip()
                if val_s != "":
                    v_int = int(val_s)
                    city_totals[city][c] += v_int
                    yearly[(city, r["year"])][c] += v_int
                if ns_s != "":
                    city_nostad_totals[city][c] += int(ns_s)

            sid = r["stratum_id"]
            strata_any[(city, sid)][0] += int(r["any_in_game"])
            strata_any[(city, sid)][1] += 1
            strata_nfl[(city, sid)][0] += int(r["nfl_in_game"])
            strata_nfl[(city, sid)][1] += 1
            strata_po[(city, sid)][0] += int(r["playoff_in_game"])
            strata_po[(city, sid)][1] += 1

            ws = r["window_state"]
            windows = []
            if ws == "unexposed":
                windows.append("non_game_baseline")
            elif ws in ("in_game", "post_0_4h"):
                windows.append(ws)
            if int(r["any_next_4_24h"]) == 1:
                windows.append("next_4_24h")
            if int(r["sb_national_in_game"]) == 1:
                windows.append("sb_national_in_game")

            for w in windows:
                for c in OUTCOMES:
                    val_s = (r.get(c) or "").strip()
                    if val_s != "":
                        rate_acc[city][w][c][0] += int(val_s)
                        rate_acc[city][w][c][1] += exp_h

    hourly_stats: dict[str, Any] = {}
    for city in sorted(city_hours):
        rr_table: dict[str, Any] = {}
        base_map = rate_acc[city]["non_game_baseline"]
        for w in ("in_game", "post_0_4h", "next_4_24h", "sb_national_in_game"):
            w_map = rate_acc[city][w]
            rr_table[w] = {}
            for c in OUTCOMES:
                b_sum, b_h = base_map[c]
                w_sum, w_h = w_map[c]
                if b_h > 0 and w_h > 0 and b_sum > 0:
                    b_mean = b_sum / b_h
                    w_mean = w_sum / w_h
                    rr_table[w][c] = {
                        "window_hours": round(w_h, 1),
                        "window_mean": round(w_mean, 4),
                        "baseline_mean": round(b_mean, 4),
                        "crude_rr": round(w_mean / b_mean, 4),
                    }

        hr_rates = {hr: round(circadian[(city, hr)][0] / circadian[(city, hr)][1], 2) for hr in range(24)}
        peak_hr = max(hr_rates.items(), key=lambda x: x[1])
        trough_hr = min(hr_rates.items(), key=lambda x: x[1])

        ident = {}
        for label, smap in (("any_in_game", strata_any), ("nfl_in_game", strata_nfl), ("playoff_in_game", strata_po)):
            vals = [v for (cc, _), v in smap.items() if cc == city]
            ident[label] = {
                "total_strata": len(vals),
                "informative": sum(1 for e, n in vals if 0 < e < n),
                "all_exposed": sum(1 for e, n in vals if e == n),
            }

        hourly_stats[city] = {
            "hours": city_hours[city],
            "dst_fall_back_2hr_rows": dst_two_hour_rows[city],
            "zero_call_hours": zero_call_hours[city],
            "circadian_peak_hour": {"hour": peak_hr[0], "mean_all_ems": peak_hr[1]},
            "circadian_trough_hour": {"hour": trough_hr[0], "mean_all_ems": trough_hr[1]},
            "yearly_totals": {y: dict(yearly[(c, y)]) for (c, y) in sorted(yearly) if c == city},
            "stratum_identifiability": ident,
            "totals": city_totals[city],
            "nostad_totals": city_nostad_totals[city],
            "crude_rate_ratios": rr_table,
        }

    summary["panel_hourly"] = {
        "duplicate_keys": dup_keys,
        "missing_weather_rows": missing_wx,
        "missing_lag_weather_rows": missing_lag_wx,
        "win_loss_collisions": win_loss_collisions,
        "cities": hourly_stats,
    }

    # 4. Daily panel validation (skip is_valid_day == 0!)
    daily_days: Counter[str] = Counter()
    valid_daily_days: Counter[str] = Counter()
    daily_totals: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOMES})
    daily_nostad_totals: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOMES})
    daily_yearly: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    daily_rates: dict[str, dict[str, dict[str, list[int]]]] = defaultdict(
        lambda: defaultdict(lambda: {c: [0, 0] for c in OUTCOMES})
    )
    seen_d: set[tuple[str, str]] = set()
    dup_d = 0

    with (proc / "panel_daily.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            city = r["city"]
            d_str = r["date"]
            if (city, d_str) in seen_d:
                dup_d += 1
            seen_d.add((city, d_str))
            daily_days[city] += 1
            if int(r["is_valid_day"]) == 0:
                continue
            valid_daily_days[city] += 1

            for c in OUTCOMES:
                vs = (r.get(c) or "").strip()
                ns = (r.get(f"nostad_{c}") or "").strip()
                if vs != "":
                    vi = int(vs)
                    daily_totals[city][c] += vi
                    daily_yearly[(city, r["year"])][c] += vi
                if ns != "":
                    daily_nostad_totals[city][c] += int(ns)

            g0 = int(r["any_game_day"])
            g1 = int(r["any_next_day"])
            sb0 = int(r["sb_national_day"])
            wins = []
            if g0 == 0 and g1 == 0:
                wins.append("non_game_baseline")
            if g0 == 1:
                wins.append("game_day")
            if g1 == 1:
                wins.append("next_day")
            if sb0 == 1:
                wins.append("sb_national_day")
            for w in wins:
                for c in OUTCOMES:
                    vs = (r.get(c) or "").strip()
                    if vs != "":
                        daily_rates[city][w][c][0] += int(vs)
                        daily_rates[city][w][c][1] += 1

    daily_stats: dict[str, Any] = {}
    for city in sorted(daily_days):
        rr_t: dict[str, Any] = {}
        b_map = daily_rates[city]["non_game_baseline"]
        for w in ("game_day", "next_day", "sb_national_day"):
            w_map = daily_rates[city][w]
            rr_t[w] = {}
            for c in OUTCOMES:
                bs, bn = b_map[c]
                ws, wn = w_map[c]
                if bn > 0 and wn > 0 and bs > 0:
                    bm, wm = bs / bn, ws / wn
                    rr_t[w][c] = {
                        "window_days": wn,
                        "window_mean": round(wm, 3),
                        "baseline_mean": round(bm, 3),
                        "crude_rr": round(wm / bm, 4),
                    }
        daily_stats[city] = {
            "total_days": daily_days[city],
            "valid_days": valid_daily_days[city],
            "yearly_totals": {y: dict(daily_yearly[(c, y)]) for (c, y) in sorted(daily_yearly) if c == city},
            "totals": daily_totals[city],
            "nostad_totals": daily_nostad_totals[city],
            "crude_rate_ratios": rr_t,
        }

    summary["panel_daily"] = {"duplicate_keys": dup_d, "cities": daily_stats}

    out_path = proc / "phase2_validation_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[DONE] Wrote validation summary -> {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

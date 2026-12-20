#!/usr/bin/env python3
"""
Build zero-filled hourly (NYC, Cincinnati, Minneapolis) and daily (all 4 cities
including Milwaukee) analysis-ready panels linking EMS outcome counts, Big-4
sports exposure windows, weather (including 4-day lagged mean temperature), and
U.S. federal holidays.

Fixes implemented for methodological rigor:
  - Exact UTC-to-local DST hourly grid: omits nonexistent Spring-Forward 02:00
    hours, aggregates Fall-Back 01:00 with exposure_hours=2.0, flags is_dst_transition.
  - Mutually exclusive window_state (in_game > post_0_4h > pre_2h > unexposed).
  - Mutually exclusive win_only / loss_only / mixed_outcome indicators + same_city_derby.
  - Sport-specific post_0_4h indicators + fixed-offset [T0, T0+3h) / [T0+3h, T0+7h) sensitivity.
  - 4-day rolling mean temperature (temp_lag0_3_c) in hourly and daily panels.
  - Milwaukee portal-truncated dates masked with is_valid_day=0 and blank outcomes.

Pure Python 3 stdlib only.
Outputs:
  - data/processed/panel_hourly.csv.gz
  - data/processed/panel_daily.csv
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

OUTCOMES = [
    "cardiac_chest_pain",
    "cardiac_arrest",
    "stroke_cva",
    "trauma_intox_control",
    "low_acuity_control",
    "all_ems",
]

HOURLY_CITIES: dict[str, tuple[dt.date, dt.date, str]] = {
    "nyc": (dt.date(2015, 1, 1), dt.date(2025, 12, 31), "America/New_York"),
    "cincinnati": (dt.date(2015, 1, 1), dt.date(2025, 12, 31), "America/New_York"),
    "minneapolis": (dt.date(2021, 1, 1), dt.date(2025, 12, 31), "America/Chicago"),
}

DAILY_CITIES: dict[str, tuple[dt.date, dt.date, str]] = {
    "nyc": (dt.date(2015, 1, 1), dt.date(2025, 12, 31), "America/New_York"),
    "cincinnati": (dt.date(2015, 1, 1), dt.date(2025, 12, 31), "America/New_York"),
    "minneapolis": (dt.date(2021, 1, 1), dt.date(2025, 12, 31), "America/Chicago"),
    "milwaukee": (dt.date(2015, 1, 1), dt.date(2023, 12, 31), "America/Chicago"),
}

MILWAUKEE_INVALID_DATES: set[str] = {"2018-12-31"} | {f"2019-12-{d:02d}" for d in range(20, 32)}


def parse_utc(s: str) -> dt.datetime:
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    d = dt.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def iter_utc_hours_overlapping(t_start: dt.datetime, t_end: dt.datetime) -> list[dt.datetime]:
    """Return all UTC hour-starts [h, h+1h) intersecting [t_start, t_end)."""
    cur = t_start.replace(minute=0, second=0, microsecond=0)
    out: list[dt.datetime] = []
    while cur < t_end:
        if cur + dt.timedelta(hours=1) > t_start:
            out.append(cur)
        cur += dt.timedelta(hours=1)
    return out


def iter_local_dst_grid(d0: dt.date, d1: dt.date, tz_name: str) -> list[tuple[str, float, int]]:
    """
    Enumerate real elapsed UTC hours converted to tz_name, grouped by local wall-clock
    hour YYYY-MM-DD HH:00:00.
    Returns list of (local_hour, exposure_hours, is_dst_transition):
      - Spring-Forward skipped 02:00 does NOT appear.
      - Fall-Back repeated 01:00 appears once with exposure_hours=2.0.
      - is_dst_transition=1 on any local date with != 24 elapsed hours.
    """
    tz = ZoneInfo(tz_name)
    start_local = dt.datetime.combine(d0, dt.time(0, 0, 0), tzinfo=tz)
    end_local = dt.datetime.combine(d1 + dt.timedelta(days=1), dt.time(0, 0, 0), tzinfo=tz)
    cur_utc = start_local.astimezone(dt.timezone.utc)
    end_utc = end_local.astimezone(dt.timezone.utc)

    ordered_hours: list[str] = []
    hour_counts: Counter[str] = Counter()
    day_elapsed_hours: Counter[str] = Counter()

    while cur_utc < end_utc:
        loc = cur_utc.astimezone(tz)
        lh = loc.strftime("%Y-%m-%d %H:00:00")
        if lh not in hour_counts:
            ordered_hours.append(lh)
        hour_counts[lh] += 1
        day_elapsed_hours[lh[:10]] += 1
        cur_utc += dt.timedelta(hours=1)

    out: list[tuple[str, float, int]] = []
    for lh in ordered_hours:
        d_str = lh[:10]
        exp_h = float(hour_counts[lh])
        is_dst = 1 if day_elapsed_hours[d_str] != 24 else 0
        out.append((lh, exp_h, is_dst))
    return out


def iter_days(d0: dt.date, d1: dt.date) -> list[str]:
    out: list[str] = []
    cur = d0
    while cur <= d1:
        out.append(cur.isoformat())
        cur += dt.timedelta(days=1)
    return out


def load_weather(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    by_city: dict[str, list[dict[str, str]]] = defaultdict(list)
    with path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by_city[r["city"]].append(r)

    out: dict[tuple[str, str], dict[str, str]] = {}
    for city, rows in by_city.items():
        rows.sort(key=lambda x: x["date"])
        temps: list[float | None] = []
        for idx, r in enumerate(rows):
            try:
                t_val = float(r["temp_mean_c"]) if (r.get("temp_mean_c") or "").strip() else None
            except ValueError:
                t_val = None
            temps.append(t_val)
            window = [v for v in temps[max(0, idx - 3) : idx + 1] if v is not None]
            lag_mean = f"{sum(window) / len(window):.2f}" if window else ""
            rec = dict(r)
            rec["temp_lag0_3_c"] = lag_mean
            out[(city, r["date"])] = rec
    return out


def load_holidays(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[r["date"]] = r["holiday_name"]
    return out


def load_games(path: Path) -> list[dict[str, Any]]:
    raw_games: list[dict[str, Any]] = []
    pair_counts: Counter[tuple[str, str]] = Counter()
    with path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pair_counts[(r["game_id"], r["team_city"])] += 1
            raw_games.append(
                {
                    "game_id": r["game_id"],
                    "league": r["league"],
                    "team_city": r["team_city"],
                    "is_home": int(r["is_home"]),
                    "is_playoff": int(r["is_playoff"]),
                    "is_super_bowl": int(r["is_super_bowl"]),
                    "is_overtime": int(r["is_overtime"]),
                    "is_close": int(r["is_close"]),
                    "team_won": int(r["team_won"]),
                    "team_lost": int(r["team_lost"]),
                    "start_utc": parse_utc(r["start_utc"]),
                    "end_utc": parse_utc(r["end_utc_est"]),
                    "local_date": r["local_date"],
                }
            )
    for g in raw_games:
        g["is_same_city_derby"] = 1 if (g["team_city"] != "national_sb" and pair_counts[(g["game_id"], g["team_city"])] > 1) else 0
    return raw_games


def load_ems_hourly(path: Path) -> dict[tuple[str, str, str, str], dict[str, int | str]]:
    data: dict[tuple[str, str, str, str], dict[str, int | str]] = {}
    with path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            vals: dict[str, int | str] = {}
            for col in OUTCOMES:
                raw = (r.get(col) or "").strip()
                vals[col] = int(raw) if raw != "" else ""
            data[(r["city"], r["local_hour"], r["stage"], r["scope"])] = vals
    return data


def load_ems_daily_milwaukee(path: Path) -> dict[tuple[str, str, str, str], dict[str, int]]:
    data: dict[tuple[str, str, str, str], dict[str, int]] = {}
    with path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            vals: dict[str, int] = {}
            for col in OUTCOMES:
                raw = (r.get(col) or "").strip()
                vals[col] = int(raw) if raw != "" else 0
            data[(r["city"], r["date"], r["stage"], r["scope"])] = vals
    return data


def build_hourly_exposures(games: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    """Map (city, local_hour) -> exposure flags, mutually exclusive states, and game count."""
    exp: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {
            "any_pre_2h": 0,
            "any_in_game": 0,
            "any_post_0_4h": 0,
            "any_next_4_24h": 0,
            "in_game_fixed_3h": 0,
            "post_fixed_3_7h": 0,
            "in_game_ids": set(),
            "same_city_derby_in_game": 0,
            "nfl_in_game": 0,
            "mlb_in_game": 0,
            "nba_in_game": 0,
            "nhl_in_game": 0,
            "nfl_post_0_4h": 0,
            "mlb_post_0_4h": 0,
            "nba_post_0_4h": 0,
            "nhl_post_0_4h": 0,
            "playoff_in_game": 0,
            "playoff_post_0_4h": 0,
            "home_in_game": 0,
            "away_in_game": 0,
            "_raw_win_post": 0,
            "_raw_loss_post": 0,
            "_raw_po_win_post": 0,
            "_raw_po_loss_post": 0,
            "close_in_game": 0,
            "close_post_0_4h": 0,
            "ot_in_game": 0,
            "sb_local_in_game": 0,
            "sb_national_in_game": 0,
            "sb_national_post_0_4h": 0,
            "sb_national_next_day": 0,
        }
    )

    for g in games:
        tcity = g["team_city"]
        t0 = g["start_utc"]
        t1 = g["end_utc"]

        if tcity == "national_sb":
            for city, (_, _, tz_name) in HOURLY_CITIES.items():
                tz = ZoneInfo(tz_name)
                for uh in iter_utc_hours_overlapping(t0, t1):
                    lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
                    exp[(city, lh)]["sb_national_in_game"] = 1
                for uh in iter_utc_hours_overlapping(t1, t1 + dt.timedelta(hours=4)):
                    lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
                    exp[(city, lh)]["sb_national_post_0_4h"] = 1
                sb_local_date = t0.astimezone(tz).date()
                next_day_str = (sb_local_date + dt.timedelta(days=1)).isoformat()
                for hr in range(24):
                    exp[(city, f"{next_day_str} {hr:02d}:00:00")]["sb_national_next_day"] = 1
            continue

        if tcity not in HOURLY_CITIES:
            continue
        tz = ZoneInfo(HOURLY_CITIES[tcity][2])

        # Pre-game: [T0 - 2h, T0)
        for uh in iter_utc_hours_overlapping(t0 - dt.timedelta(hours=2), t0):
            lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
            exp[(tcity, lh)]["any_pre_2h"] = 1

        # In-game: [T0, Tend)
        for uh in iter_utc_hours_overlapping(t0, t1):
            lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
            e = exp[(tcity, lh)]
            e["any_in_game"] = 1
            e["in_game_ids"].add(g["game_id"])
            if g["is_same_city_derby"]:
                e["same_city_derby_in_game"] = 1
            lg_key = f"{g['league'].lower()}_in_game"
            if lg_key in e:
                e[lg_key] = 1
            if g["is_playoff"]:
                e["playoff_in_game"] = 1
            if g["is_home"]:
                e["home_in_game"] = 1
            else:
                e["away_in_game"] = 1
            if g["is_close"]:
                e["close_in_game"] = 1
            if g["is_overtime"]:
                e["ot_in_game"] = 1
            if g["is_super_bowl"]:
                e["sb_local_in_game"] = 1

        # Fixed-offset sensitivity windows anchored strictly to start time T0
        for uh in iter_utc_hours_overlapping(t0, t0 + dt.timedelta(hours=3)):
            lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
            exp[(tcity, lh)]["in_game_fixed_3h"] = 1
        for uh in iter_utc_hours_overlapping(t0 + dt.timedelta(hours=3), t0 + dt.timedelta(hours=7)):
            lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
            exp[(tcity, lh)]["post_fixed_3_7h"] = 1

        # Immediate post-game: [Tend, Tend + 4h)
        for uh in iter_utc_hours_overlapping(t1, t1 + dt.timedelta(hours=4)):
            lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
            e = exp[(tcity, lh)]
            e["any_post_0_4h"] = 1
            lg_post = f"{g['league'].lower()}_post_0_4h"
            if lg_post in e:
                e[lg_post] = 1
            if g["is_playoff"]:
                e["playoff_post_0_4h"] = 1
            if g["team_won"]:
                e["_raw_win_post"] = 1
                if g["is_playoff"]:
                    e["_raw_po_win_post"] = 1
            if g["team_lost"]:
                e["_raw_loss_post"] = 1
                if g["is_playoff"]:
                    e["_raw_po_loss_post"] = 1
            if g["is_close"]:
                e["close_post_0_4h"] = 1

        # Next-day rebound: [Tend + 4h, Tend + 24h)
        for uh in iter_utc_hours_overlapping(t1 + dt.timedelta(hours=4), t1 + dt.timedelta(hours=24)):
            lh = uh.astimezone(tz).strftime("%Y-%m-%d %H:00:00")
            exp[(tcity, lh)]["any_next_4_24h"] = 1

    finalized: dict[tuple[str, str], dict[str, Any]] = {}
    for k, v in exp.items():
        rw = v["_raw_win_post"]
        rl = v["_raw_loss_post"]
        rpw = v["_raw_po_win_post"]
        rpl = v["_raw_po_loss_post"]
        rec: dict[str, Any] = {
            kk: vv
            for kk, vv in v.items()
            if kk not in ("in_game_ids", "_raw_win_post", "_raw_loss_post", "_raw_po_win_post", "_raw_po_loss_post")
        }
        rec["n_concurrent_games"] = len(v["in_game_ids"])
        rec["win_only_post_0_4h"] = 1 if (rw and not rl) else 0
        rec["loss_only_post_0_4h"] = 1 if (rl and not rw) else 0
        rec["mixed_outcome_post_0_4h"] = 1 if (rw and rl) else 0
        rec["playoff_win_only_post_0_4h"] = 1 if (rpw and not rpl) else 0
        rec["playoff_loss_only_post_0_4h"] = 1 if (rpl and not rpw) else 0
        if v["any_in_game"]:
            rec["window_state"] = "in_game"
        elif v["any_post_0_4h"]:
            rec["window_state"] = "post_0_4h"
        elif v["any_pre_2h"]:
            rec["window_state"] = "pre_2h"
        else:
            rec["window_state"] = "unexposed"
        finalized[k] = rec
    return finalized


def get_val(
    ems_map: dict[tuple[str, str, str, str], dict[str, int | str]],
    city: str,
    lh: str,
    stage: str,
    scope: str,
    col: str,
) -> int | str:
    if city == "minneapolis" and col in ("cardiac_arrest", "low_acuity_control"):
        return ""
    if city == "cincinnati" and stage == "final":
        return ""
    rec = ems_map.get((city, lh, stage, scope))
    if rec is None:
        return 0
    return rec[col]


def build_panel_hourly(
    out_path: Path,
    ems_map: dict[tuple[str, str, str, str], dict[str, int | str]],
    exp_map: dict[tuple[str, str], dict[str, Any]],
    weather: dict[tuple[str, str], dict[str, str]],
    holidays: dict[str, str],
) -> None:
    exp_cols = [
        "window_state",
        "any_pre_2h",
        "any_in_game",
        "any_post_0_4h",
        "any_next_4_24h",
        "in_game_fixed_3h",
        "post_fixed_3_7h",
        "n_concurrent_games",
        "same_city_derby_in_game",
        "nfl_in_game",
        "mlb_in_game",
        "nba_in_game",
        "nhl_in_game",
        "nfl_post_0_4h",
        "mlb_post_0_4h",
        "nba_post_0_4h",
        "nhl_post_0_4h",
        "playoff_in_game",
        "playoff_post_0_4h",
        "home_in_game",
        "away_in_game",
        "win_only_post_0_4h",
        "loss_only_post_0_4h",
        "mixed_outcome_post_0_4h",
        "playoff_win_only_post_0_4h",
        "playoff_loss_only_post_0_4h",
        "close_in_game",
        "close_post_0_4h",
        "ot_in_game",
        "sb_local_in_game",
        "sb_national_in_game",
        "sb_national_post_0_4h",
        "sb_national_next_day",
    ]
    fieldnames = (
        ["city", "local_hour", "date", "year", "month", "dow", "hour", "stratum_id", "exposure_hours", "is_dst_transition"]
        + OUTCOMES
        + [f"final_{c}" for c in OUTCOMES]
        + [f"nostad_{c}" for c in OUTCOMES]
        + exp_cols
        + ["temp_mean_c", "temp_lag0_3_c", "temp_max_c", "temp_min_c", "precip_mm", "snow_cm", "is_holiday", "holiday_name", "is_covid_era"]
    )

    with gzip.open(out_path, "wt", encoding="utf-8", newline="") as gz:
        w = csv.DictWriter(gz, fieldnames=fieldnames)
        w.writeheader()
        for city, (d0, d1, tz_name) in HOURLY_CITIES.items():
            grid = iter_local_dst_grid(d0, d1, tz_name)
            city_tot = {c: 0 for c in OUTCOMES}
            for lh, exp_h, is_dst in grid:
                d_str = lh[:10]
                yr = int(lh[:4])
                mo = int(lh[5:7])
                hr = int(lh[11:13])
                dow = dt.date.fromisoformat(d_str).weekday()
                stratum = f"{city}_{yr}_{mo:02d}_{dow}_{hr:02d}"
                row: dict[str, Any] = {
                    "city": city,
                    "local_hour": lh,
                    "date": d_str,
                    "year": yr,
                    "month": mo,
                    "dow": dow,
                    "hour": hr,
                    "stratum_id": stratum,
                    "exposure_hours": exp_h,
                    "is_dst_transition": is_dst,
                }
                for c in OUTCOMES:
                    v = get_val(ems_map, city, lh, "initial", "all", c)
                    row[c] = v
                    if isinstance(v, int):
                        city_tot[c] += v
                    row[f"final_{c}"] = get_val(ems_map, city, lh, "final", "all", c)
                    row[f"nostad_{c}"] = get_val(ems_map, city, lh, "initial", "no_stadium", c)

                e = exp_map.get((city, lh), {})
                for ec in exp_cols:
                    row[ec] = e.get(ec, "unexposed" if ec == "window_state" else 0)

                wx = weather.get((city, d_str), {})
                row["temp_mean_c"] = wx.get("temp_mean_c", "")
                row["temp_lag0_3_c"] = wx.get("temp_lag0_3_c", "")
                row["temp_max_c"] = wx.get("temp_max_c", "")
                row["temp_min_c"] = wx.get("temp_min_c", "")
                row["precip_mm"] = wx.get("precip_mm", "")
                row["snow_cm"] = wx.get("snow_cm", "")
                hname = holidays.get(d_str, "")
                row["is_holiday"] = 1 if hname else 0
                row["holiday_name"] = hname
                row["is_covid_era"] = 1 if ("2020-03-01" <= d_str <= "2021-12-31") else 0
                w.writerow(row)
            print(f"[PANEL-HOURLY] {city}: {len(grid)} hours, all_ems={city_tot['all_ems']}", flush=True)


def build_panel_daily(
    out_path: Path,
    ems_hourly: dict[tuple[str, str, str, str], dict[str, int | str]],
    ems_mil: dict[tuple[str, str, str, str], dict[str, int]],
    games: list[dict[str, Any]],
    weather: dict[tuple[str, str], dict[str, str]],
    holidays: dict[str, str],
) -> None:
    daily_counts: dict[tuple[str, str, str, str], dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOMES})
    for (city, lh, stage, scope), vals in ems_hourly.items():
        d_str = lh[:10]
        target = daily_counts[(city, d_str, stage, scope)]
        for c in OUTCOMES:
            v = vals.get(c, 0)
            if isinstance(v, int):
                target[c] += v
    for key, vals in ems_mil.items():
        daily_counts[key] = dict(vals)

    d_exp: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {
            "any_game_day": 0,
            "n_games_day": 0,
            "nfl_day": 0,
            "mlb_day": 0,
            "nba_day": 0,
            "nhl_day": 0,
            "playoff_day": 0,
            "home_day": 0,
            "away_day": 0,
            "_raw_win_day": 0,
            "_raw_loss_day": 0,
            "close_day": 0,
            "sb_local_day": 0,
            "sb_national_day": 0,
            "any_next_day": 0,
            "playoff_next_day": 0,
            "_raw_win_next": 0,
            "_raw_loss_next": 0,
            "close_next_day": 0,
            "sb_local_next_day": 0,
            "sb_national_next_day": 0,
        }
    )

    for g in games:
        tcity = g["team_city"]
        if tcity == "national_sb":
            for city, (_, _, tz_name) in DAILY_CITIES.items():
                ld = g["start_utc"].astimezone(ZoneInfo(tz_name)).date()
                nd = (ld + dt.timedelta(days=1)).isoformat()
                d_exp[(city, ld.isoformat())]["sb_national_day"] = 1
                d_exp[(city, nd)]["sb_national_next_day"] = 1
            continue
        if tcity not in DAILY_CITIES:
            continue
        ld = dt.date.fromisoformat(g["local_date"])
        ld_s = ld.isoformat()
        nd_s = (ld + dt.timedelta(days=1)).isoformat()

        e0 = d_exp[(tcity, ld_s)]
        e0["any_game_day"] = 1
        e0["n_games_day"] += 1
        lg_k = f"{g['league'].lower()}_day"
        if lg_k in e0:
            e0[lg_k] = 1
        if g["is_playoff"]:
            e0["playoff_day"] = 1
        if g["is_home"]:
            e0["home_day"] = 1
        else:
            e0["away_day"] = 1
        if g["team_won"]:
            e0["_raw_win_day"] = 1
        if g["team_lost"]:
            e0["_raw_loss_day"] = 1
        if g["is_close"]:
            e0["close_day"] = 1
        if g["is_super_bowl"]:
            e0["sb_local_day"] = 1

        e1 = d_exp[(tcity, nd_s)]
        e1["any_next_day"] = 1
        if g["is_playoff"]:
            e1["playoff_next_day"] = 1
        if g["team_won"]:
            e1["_raw_win_next"] = 1
        if g["team_lost"]:
            e1["_raw_loss_next"] = 1
        if g["is_close"]:
            e1["close_next_day"] = 1
        if g["is_super_bowl"]:
            e1["sb_local_next_day"] = 1

    exp_cols = [
        "any_game_day",
        "n_games_day",
        "nfl_day",
        "mlb_day",
        "nba_day",
        "nhl_day",
        "playoff_day",
        "home_day",
        "away_day",
        "win_only_day",
        "loss_only_day",
        "mixed_outcome_day",
        "close_day",
        "sb_local_day",
        "sb_national_day",
        "any_next_day",
        "playoff_next_day",
        "win_only_next_day",
        "loss_only_next_day",
        "mixed_outcome_next_day",
        "close_next_day",
        "sb_local_next_day",
        "sb_national_next_day",
    ]
    fieldnames = (
        ["city", "date", "year", "month", "dow", "stratum_id", "is_valid_day"]
        + OUTCOMES
        + [f"final_{c}" for c in OUTCOMES]
        + [f"nostad_{c}" for c in OUTCOMES]
        + exp_cols
        + ["temp_mean_c", "temp_lag0_3_c", "temp_max_c", "temp_min_c", "precip_mm", "snow_cm", "is_holiday", "holiday_name", "is_covid_era"]
    )

    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for city, (d0, d1, _) in DAILY_CITIES.items():
            days = iter_days(d0, d1)
            primary_stage = "final" if city == "milwaukee" else "initial"
            tot_ems = 0
            valid_cnt = 0
            for d_str in days:
                yr = int(d_str[:4])
                mo = int(d_str[5:7])
                dow = dt.date.fromisoformat(d_str).weekday()
                is_valid = 0 if (city == "milwaukee" and d_str in MILWAUKEE_INVALID_DATES) else 1
                if is_valid:
                    valid_cnt += 1
                row: dict[str, Any] = {
                    "city": city,
                    "date": d_str,
                    "year": yr,
                    "month": mo,
                    "dow": dow,
                    "stratum_id": f"{city}_{yr}_{mo:02d}_{dow}",
                    "is_valid_day": is_valid,
                }
                rec_p = daily_counts.get((city, d_str, primary_stage, "all"), {})
                rec_f = daily_counts.get((city, d_str, "final", "all"), {})
                rec_ns = daily_counts.get((city, d_str, primary_stage, "no_stadium"), {})
                for c in OUTCOMES:
                    if is_valid == 0 or (city == "minneapolis" and c in ("cardiac_arrest", "low_acuity_control")):
                        row[c] = ""
                        row[f"final_{c}"] = ""
                        row[f"nostad_{c}"] = ""
                    else:
                        v = rec_p.get(c, 0)
                        row[c] = v
                        if c == "all_ems":
                            tot_ems += v
                        row[f"final_{c}"] = "" if city == "cincinnati" else rec_f.get(c, 0)
                        row[f"nostad_{c}"] = rec_ns.get(c, 0)

                e = d_exp.get((city, d_str), {})
                rw0, rl0 = e.get("_raw_win_day", 0), e.get("_raw_loss_day", 0)
                rw1, rl1 = e.get("_raw_win_next", 0), e.get("_raw_loss_next", 0)
                for ec in exp_cols:
                    if ec == "win_only_day":
                        row[ec] = 1 if (rw0 and not rl0) else 0
                    elif ec == "loss_only_day":
                        row[ec] = 1 if (rl0 and not rw0) else 0
                    elif ec == "mixed_outcome_day":
                        row[ec] = 1 if (rw0 and rl0) else 0
                    elif ec == "win_only_next_day":
                        row[ec] = 1 if (rw1 and not rl1) else 0
                    elif ec == "loss_only_next_day":
                        row[ec] = 1 if (rl1 and not rw1) else 0
                    elif ec == "mixed_outcome_next_day":
                        row[ec] = 1 if (rw1 and rl1) else 0
                    else:
                        row[ec] = e.get(ec, 0)

                wx = weather.get((city, d_str), {})
                row["temp_mean_c"] = wx.get("temp_mean_c", "")
                row["temp_lag0_3_c"] = wx.get("temp_lag0_3_c", "")
                row["temp_max_c"] = wx.get("temp_max_c", "")
                row["temp_min_c"] = wx.get("temp_min_c", "")
                row["precip_mm"] = wx.get("precip_mm", "")
                row["snow_cm"] = wx.get("snow_cm", "")
                hname = holidays.get(d_str, "")
                row["is_holiday"] = 1 if hname else 0
                row["holiday_name"] = hname
                row["is_covid_era"] = 1 if ("2020-03-01" <= d_str <= "2021-12-31") else 0
                w.writerow(row)
            print(f"[PANEL-DAILY] {city}: {len(days)} days (valid={valid_cnt}), all_ems={tot_ems}", flush=True)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    raw = root / "data" / "raw"
    proc = root / "data" / "processed"

    games = load_games(raw / "schedules" / "games_all.csv")
    weather = load_weather(raw / "weather" / "weather_daily.csv")
    holidays = load_holidays(raw / "weather" / "us_holidays.csv")
    ems_hourly = load_ems_hourly(proc / "ems_hourly_counts.csv")
    ems_mil = load_ems_daily_milwaukee(proc / "ems_daily_milwaukee.csv")

    exp_hourly = build_hourly_exposures(games)
    build_panel_hourly(proc / "panel_hourly.csv.gz", ems_hourly, exp_hourly, weather, holidays)
    build_panel_daily(proc / "panel_daily.csv", ems_hourly, ems_mil, games, weather, holidays)
    return 0


if __name__ == "__main__":
    sys.exit(main())

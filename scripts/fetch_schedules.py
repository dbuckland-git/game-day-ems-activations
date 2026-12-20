#!/usr/bin/env python3
"""
Fetch Big-4 U.S. professional sports schedules (2015-2025), daily weather
(Open-Meteo Archive), and U.S. federal holidays using pure Python 3 stdlib.

Outputs:
  - data/raw/schedules/games_all.csv
  - data/raw/weather/weather_daily.csv
  - data/raw/weather/us_holidays.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

USER_AGENT = "GameDayEMSResearch/1.0"
TIMEOUT_SEC = 25

CITY_TZ: dict[str, str] = {
    "nyc": "America/New_York",
    "cincinnati": "America/New_York",
    "minneapolis": "America/Chicago",
    "milwaukee": "America/Chicago",
    "national_sb": "America/New_York",
}

CITY_COORDS: dict[str, tuple[float, float, str]] = {
    "nyc": (40.7128, -74.0060, "America/New_York"),
    "cincinnati": (39.1031, -84.5120, "America/New_York"),
    "minneapolis": (44.9778, -93.2650, "America/Chicago"),
    "milwaukee": (43.0389, -87.9065, "America/Chicago"),
}

NFL_TEAM_MAP: dict[str, tuple[str, str]] = {
    "NYG": ("nyc", "NYG"),
    "NYJ": ("nyc", "NYJ"),
    "CIN": ("cincinnati", "CIN"),
    "MIN": ("minneapolis", "MIN"),
    "GB": ("milwaukee", "GB"),
}

MLB_TEAMS: list[tuple[str, int, str]] = [
    ("nyc", 147, "NYY"),
    ("nyc", 121, "NYM"),
    ("cincinnati", 113, "CIN"),
    ("minneapolis", 142, "MIN"),
    ("milwaukee", 158, "MIL"),
]

NBA_TEAMS: list[tuple[str, str, str]] = [
    ("nyc", "ny", "NYK"),
    ("nyc", "bkn", "BKN"),
    ("minneapolis", "min", "MIN"),
    ("milwaukee", "mil", "MIL"),
]

NHL_TEAMS: list[tuple[str, str]] = [
    ("nyc", "NYR"),
    ("nyc", "NYI"),
    ("minneapolis", "MIN"),
]

START_DATE = dt.date(2015, 1, 1)
END_DATE = dt.date(2025, 12, 31)

OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def fetch_bytes(url: str, cache_path: Path | None = None, force: bool = False, retries: int = 3) -> bytes:
    if cache_path and not force and cache_path.exists() and cache_path.stat().st_size > 0:
        return cache_path.read_bytes()
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with OPENER.open(req, timeout=TIMEOUT_SEC) as resp:
                data = resp.read()
            if cache_path:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_bytes(data)
            return data
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed fetching {url}: {last_err}")


def parse_iso_utc(s: str) -> dt.datetime:
    # Handle trailing Z or +00:00
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    d = dt.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def make_game_row(
    *,
    game_id: str,
    league: str,
    season: str,
    game_type: str,
    team_city: str,
    team_abbr: str,
    opponent_abbr: str,
    is_home: int,
    is_playoff: int,
    is_super_bowl: int,
    is_overtime: int,
    is_close: int,
    team_score: int,
    opp_score: int,
    start_utc: dt.datetime,
    duration_hours: float,
) -> dict[str, Any]:
    tz_name = CITY_TZ[team_city]
    tz = ZoneInfo(tz_name)
    start_local = start_utc.astimezone(tz)
    end_utc_est = start_utc + dt.timedelta(hours=duration_hours)
    end_local_est = end_utc_est.astimezone(tz)
    margin = team_score - opp_score
    return {
        "game_id": game_id,
        "league": league,
        "season": season,
        "game_type": game_type,
        "team_city": team_city,
        "team_abbr": team_abbr,
        "opponent_abbr": opponent_abbr,
        "is_home": is_home,
        "is_playoff": is_playoff,
        "is_super_bowl": is_super_bowl,
        "is_overtime": is_overtime,
        "is_close": is_close,
        "team_won": 1 if margin > 0 else 0,
        "team_lost": 1 if margin < 0 else 0,
        "team_score": team_score,
        "opp_score": opp_score,
        "margin": margin,
        "start_utc": start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "end_utc_est": end_utc_est.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "start_local": start_local.strftime("%Y-%m-%dT%H:%M:%S"),
        "end_local_est": end_local_est.strftime("%Y-%m-%dT%H:%M:%S"),
        "local_tz": tz_name,
        "local_date": start_local.date().isoformat(),
    }


def fetch_nfl(cache_dir: Path, force: bool) -> list[dict[str, Any]]:
    print("[SCHED] Fetching NFL games (nflverse)...", flush=True)
    url = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
    raw = fetch_bytes(url, cache_dir / "nfl_games.csv", force=force)
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8", errors="replace")))
    ny_tz = ZoneInfo("America/New_York")
    rows: list[dict[str, Any]] = []
    for r in reader:
        gd = (r.get("gameday") or "").strip()
        if not gd or gd < "2015-01-01" or gd > "2025-12-31":
            continue
        hs_s = (r.get("home_score") or "").strip()
        as_s = (r.get("away_score") or "").strip()
        if not hs_s or not as_s:
            continue
        try:
            hs = int(float(hs_s))
            aws = int(float(as_s))
        except ValueError:
            continue

        gt = (r.get("gametime") or "").strip() or "13:00"
        if len(gt) == 5:
            gt = gt + ":00"
        start_ny = dt.datetime.fromisoformat(f"{gd}T{gt}").replace(tzinfo=ny_tz)
        start_utc = start_ny.astimezone(dt.timezone.utc)

        gtype = (r.get("game_type") or "REG").strip()
        is_po = 1 if gtype != "REG" else 0
        is_sb = 1 if gtype == "SB" else 0
        is_ot = 1 if str(r.get("overtime") or "").strip() in ("1", "True", "true") else 0
        margin_abs = abs(hs - aws)
        is_close = 1 if (margin_abs <= 8 or is_ot == 1) else 0
        dur = 3.5 + (0.5 if is_ot else 0.0)
        gid = r.get("game_id") or f"NFL_{gd}_{r.get('away_team')}_{r.get('home_team')}"
        season = str(r.get("season") or gd[:4])
        home_t = (r.get("home_team") or "").strip()
        away_t = (r.get("away_team") or "").strip()

        for side, t_abbr, o_abbr, t_score, o_score, is_home in (
            ("home", home_t, away_t, hs, aws, 1),
            ("away", away_t, home_t, aws, hs, 0),
        ):
            if t_abbr in NFL_TEAM_MAP:
                t_city, norm_abbr = NFL_TEAM_MAP[t_abbr]
                rows.append(
                    make_game_row(
                        game_id=gid,
                        league="NFL",
                        season=season,
                        game_type=gtype,
                        team_city=t_city,
                        team_abbr=norm_abbr,
                        opponent_abbr=o_abbr,
                        is_home=is_home,
                        is_playoff=is_po,
                        is_super_bowl=is_sb,
                        is_overtime=is_ot,
                        is_close=is_close,
                        team_score=t_score,
                        opp_score=o_score,
                        start_utc=start_utc,
                        duration_hours=dur,
                    )
                )

        if is_sb:
            rows.append(
                make_game_row(
                    game_id=gid,
                    league="NFL",
                    season=season,
                    game_type="SB",
                    team_city="national_sb",
                    team_abbr=f"{away_t}@{home_t}",
                    opponent_abbr=home_t,
                    is_home=0,
                    is_playoff=1,
                    is_super_bowl=1,
                    is_overtime=is_ot,
                    is_close=is_close,
                    team_score=hs,
                    opp_score=aws,
                    start_utc=start_utc,
                    duration_hours=dur + 0.5,  # Super Bowl broadcast/halftime typically ~4h
                )
            )
    print(f"  -> NFL matched rows: {len(rows)}", flush=True)
    return rows


def fetch_mlb(cache_dir: Path, force: bool) -> list[dict[str, Any]]:
    print("[SCHED] Fetching MLB schedules (Stats API 2015-2025)...", flush=True)
    rows: list[dict[str, Any]] = []
    for team_city, tid, abbr in MLB_TEAMS:
        team_count = 0
        for yr in range(2015, 2026):
            url = (
                f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId={tid}"
                f"&season={yr}&gameTypes=R,F,D,L,W&hydrate=linescore"
            )
            cfile = cache_dir / f"mlb_{abbr}_{yr}.json"
            data = json.loads(fetch_bytes(url, cfile, force=force).decode("utf-8", errors="replace"))
            seen_gids: set[str] = set()
            for date_blk in data.get("dates", []):
                for g in date_blk.get("games", []):
                    st = g.get("status", {})
                    if st.get("abstractGameState") != "Final":
                        continue
                    gid = str(g.get("gamePk"))
                    if gid in seen_gids:
                        continue
                    seen_gids.add(gid)
                    gtype = g.get("gameType") or "R"
                    if gtype not in ("R", "F", "D", "L", "W"):
                        continue
                    teams = g.get("teams", {})
                    home_obj = teams.get("home", {})
                    away_obj = teams.get("away", {})
                    h_id = home_obj.get("team", {}).get("id")
                    a_id = away_obj.get("team", {}).get("id")
                    h_score = home_obj.get("score")
                    a_score = away_obj.get("score")
                    if h_score is None or a_score is None:
                        continue
                    is_home = 1 if h_id == tid else 0
                    t_score = int(h_score) if is_home else int(a_score)
                    o_score = int(a_score) if is_home else int(h_score)
                    opp_name = (away_obj if is_home else home_obj).get("team", {}).get("name", "OPP")
                    opp_abbr = "".join(w[0] for w in opp_name.split()[:3]).upper() or "OPP"
                    start_utc = parse_iso_utc(g["gameDate"])
                    local_d = start_utc.astimezone(ZoneInfo(CITY_TZ[team_city])).date()
                    if local_d < START_DATE or local_d > END_DATE:
                        continue
                    innings = g.get("linescore", {}).get("currentInning") or 9
                    is_ot = 1 if int(innings) > 9 else 0
                    is_po = 1 if gtype != "R" else 0
                    is_close = 1 if (abs(t_score - o_score) <= 2 or is_ot == 1) else 0
                    dur = 3.0 + max(0, int(innings) - 9) * 0.33
                    rows.append(
                        make_game_row(
                            game_id=f"MLB_{gid}",
                            league="MLB",
                            season=str(yr),
                            game_type=gtype,
                            team_city=team_city,
                            team_abbr=abbr,
                            opponent_abbr=opp_abbr,
                            is_home=is_home,
                            is_playoff=is_po,
                            is_super_bowl=0,
                            is_overtime=is_ot,
                            is_close=is_close,
                            team_score=t_score,
                            opp_score=o_score,
                            start_utc=start_utc,
                            duration_hours=dur,
                        )
                    )
                    team_count += 1
        print(f"  -> MLB {abbr} ({team_city}): {team_count} games", flush=True)
    return rows


def extract_espn_score(comp_entry: dict[str, Any]) -> int | None:
    sc = comp_entry.get("score")
    if sc is None:
        return None
    if isinstance(sc, dict):
        val = sc.get("value")
        if val is not None:
            return int(float(val))
        disp = sc.get("displayValue")
        if disp is not None and str(disp).strip():
            return int(float(disp))
        return None
    try:
        return int(float(sc))
    except (TypeError, ValueError):
        return None


def fetch_nba(cache_dir: Path, force: bool) -> list[dict[str, Any]]:
    print("[SCHED] Fetching NBA schedules (ESPN API 2015-2026)...", flush=True)
    rows: list[dict[str, Any]] = []
    for team_city, slug, norm_abbr in NBA_TEAMS:
        seen_keys: set[str] = set()
        team_count = 0
        for yr in range(2015, 2027):
            for stype in (2, 3):
                url = (
                    f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/"
                    f"teams/{slug}/schedule?season={yr}&seasontype={stype}"
                )
                cfile = cache_dir / f"nba_{slug}_{yr}_st{stype}.json"
                data = json.loads(fetch_bytes(url, cfile, force=force).decode("utf-8", errors="replace"))
                for ev in data.get("events", []):
                    eid = str(ev.get("id"))
                    if eid in seen_keys:
                        continue
                    comps = ev.get("competitions", [])
                    if not comps:
                        continue
                    comp = comps[0]
                    st_obj = comp.get("status", {})
                    if not st_obj.get("type", {}).get("completed"):
                        continue
                    competitors = comp.get("competitors", [])
                    if len(competitors) != 2:
                        continue
                    ours = None
                    theirs = None
                    for c in competitors:
                        cabbr = (c.get("team", {}).get("abbreviation") or "").upper()
                        # ESPN uses NY / BKN / MIN / MIL
                        if cabbr == norm_abbr or (norm_abbr == "NYK" and cabbr == "NY"):
                            ours = c
                        else:
                            theirs = c
                    if not ours or not theirs:
                        continue
                    t_score = extract_espn_score(ours)
                    o_score = extract_espn_score(theirs)
                    if t_score is None or o_score is None:
                        continue
                    start_utc = parse_iso_utc(ev["date"])
                    local_d = start_utc.astimezone(ZoneInfo(CITY_TZ[team_city])).date()
                    if local_d < START_DATE or local_d > END_DATE:
                        continue
                    seen_keys.add(eid)
                    period = int(st_obj.get("period") or 4)
                    is_ot = 1 if period > 4 else 0
                    is_po = 1 if stype == 3 else 0
                    is_home = 1 if ours.get("homeAway") == "home" else 0
                    is_close = 1 if (abs(t_score - o_score) <= 5 or is_ot == 1) else 0
                    dur = 2.5 + max(0, period - 4) * 0.25
                    opp_abbr = (theirs.get("team", {}).get("abbreviation") or "OPP").upper()
                    rows.append(
                        make_game_row(
                            game_id=f"NBA_{eid}",
                            league="NBA",
                            season=str(yr),
                            game_type="POST" if is_po else "REG",
                            team_city=team_city,
                            team_abbr=norm_abbr,
                            opponent_abbr=opp_abbr,
                            is_home=is_home,
                            is_playoff=is_po,
                            is_super_bowl=0,
                            is_overtime=is_ot,
                            is_close=is_close,
                            team_score=t_score,
                            opp_score=o_score,
                            start_utc=start_utc,
                            duration_hours=dur,
                        )
                    )
                    team_count += 1
        print(f"  -> NBA {norm_abbr} ({team_city}): {team_count} games", flush=True)
    return rows


def fetch_nhl(cache_dir: Path, force: bool) -> list[dict[str, Any]]:
    print("[SCHED] Fetching NHL schedules (NHL Web API 2014-2026)...", flush=True)
    rows: list[dict[str, Any]] = []
    for team_city, abbr in NHL_TEAMS:
        seen_ids: set[str] = set()
        team_count = 0
        for y1 in range(2014, 2026):
            season_code = f"{y1}{y1 + 1}"
            url = f"https://api-web.nhle.com/v1/club-schedule-season/{abbr}/{season_code}"
            cfile = cache_dir / f"nhl_{abbr}_{season_code}.json"
            data = json.loads(fetch_bytes(url, cfile, force=force).decode("utf-8", errors="replace"))
            for g in data.get("games", []):
                gid = str(g.get("id"))
                if gid in seen_ids:
                    continue
                if g.get("gameType") not in (2, 3):
                    continue
                if g.get("gameState") not in ("OFF", "FINAL"):
                    continue
                ht = g.get("homeTeam", {})
                at = g.get("awayTeam", {})
                h_abbr = ht.get("abbrev")
                a_abbr = at.get("abbrev")
                h_score = ht.get("score")
                a_score = at.get("score")
                if h_score is None or a_score is None:
                    continue
                start_utc_str = g.get("startTimeUTC")
                if not start_utc_str:
                    continue
                start_utc = parse_iso_utc(start_utc_str)
                local_d = start_utc.astimezone(ZoneInfo(CITY_TZ[team_city])).date()
                if local_d < START_DATE or local_d > END_DATE:
                    continue
                seen_ids.add(gid)
                is_home = 1 if h_abbr == abbr else 0
                t_score = int(h_score) if is_home else int(a_score)
                o_score = int(a_score) if is_home else int(h_score)
                opp_abbr = str(a_abbr if is_home else h_abbr)
                last_pt = (g.get("gameOutcome") or {}).get("lastPeriodType", "")
                p_num = int((g.get("periodDescriptor") or {}).get("number") or 3)
                is_ot = 1 if (last_pt in ("OT", "SO") or p_num > 3) else 0
                is_po = 1 if g.get("gameType") == 3 else 0
                is_close = 1 if (abs(t_score - o_score) <= 1 or is_ot == 1) else 0
                dur = 2.5 + (0.33 if is_ot else 0.0)
                rows.append(
                    make_game_row(
                        game_id=f"NHL_{gid}",
                        league="NHL",
                        season=season_code,
                        game_type="POST" if is_po else "REG",
                        team_city=team_city,
                        team_abbr=abbr,
                        opponent_abbr=opp_abbr,
                        is_home=is_home,
                        is_playoff=is_po,
                        is_super_bowl=0,
                        is_overtime=is_ot,
                        is_close=is_close,
                        team_score=t_score,
                        opp_score=o_score,
                        start_utc=start_utc,
                        duration_hours=dur,
                    )
                )
                team_count += 1
        print(f"  -> NHL {abbr} ({team_city}): {team_count} games", flush=True)
    return rows


def fetch_weather(weather_dir: Path, force: bool) -> Path:
    print("[WEATHER] Fetching Open-Meteo Archive daily weather (2015-2025)...", flush=True)
    all_rows: list[dict[str, Any]] = []
    for city, (lat, lon, tz_name) in CITY_COORDS.items():
        params = urllib.parse.urlencode(
            {
                "latitude": f"{lat}",
                "longitude": f"{lon}",
                "start_date": "2015-01-01",
                "end_date": "2025-12-31",
                "daily": "temperature_2m_mean,temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum",
                "timezone": tz_name,
            }
        )
        url = f"https://archive-api.open-meteo.com/v1/archive?{params}"
        cfile = weather_dir / f"openmeteo_{city}_2015_2025.json"
        data = json.loads(fetch_bytes(url, cfile, force=force).decode("utf-8", errors="replace"))
        daily = data.get("daily", {})
        dates = daily.get("time", [])
        tmean = daily.get("temperature_2m_mean", [])
        tmax = daily.get("temperature_2m_max", [])
        tmin = daily.get("temperature_2m_min", [])
        precip = daily.get("precipitation_sum", [])
        snow = daily.get("snowfall_sum", [])
        for i, d_str in enumerate(dates):
            all_rows.append(
                {
                    "city": city,
                    "date": d_str,
                    "temp_mean_c": tmean[i] if i < len(tmean) else "",
                    "temp_max_c": tmax[i] if i < len(tmax) else "",
                    "temp_min_c": tmin[i] if i < len(tmin) else "",
                    "precip_mm": precip[i] if i < len(precip) else "",
                    "snow_cm": snow[i] if i < len(snow) else "",
                }
            )
        print(f"  -> Weather {city}: {len(dates)} days", flush=True)

    out_path = weather_dir / "weather_daily.csv"
    fieldnames = ["city", "date", "temp_mean_c", "temp_max_c", "temp_min_c", "precip_mm", "snow_cm"]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(all_rows)
    return out_path


def nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    d = dt.date(year, month, 1)
    offset = (weekday - d.weekday()) % 7
    return d + dt.timedelta(days=offset + 7 * (n - 1))


def last_weekday(year: int, month: int, weekday: int) -> dt.date:
    if month == 12:
        d = dt.date(year, 12, 31)
    else:
        d = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
    offset = (d.weekday() - weekday) % 7
    return d - dt.timedelta(days=offset)


def observed_date(d: dt.date) -> dt.date:
    if d.weekday() == 5:  # Saturday -> Friday
        return d - dt.timedelta(days=1)
    if d.weekday() == 6:  # Sunday -> Monday
        return d + dt.timedelta(days=1)
    return d


def generate_holidays(weather_dir: Path) -> Path:
    rows: list[dict[str, str]] = []
    for yr in range(2015, 2026):
        cands: list[tuple[dt.date, str]] = [
            (dt.date(yr, 1, 1), "New Year's Day"),
            (observed_date(dt.date(yr, 1, 1)), "New Year's Day (Observed)"),
            (nth_weekday(yr, 1, 0, 3), "Martin Luther King Jr. Day"),
            (nth_weekday(yr, 2, 0, 3), "Presidents' Day"),
            (last_weekday(yr, 5, 0), "Memorial Day"),
            (dt.date(yr, 7, 4), "Independence Day"),
            (observed_date(dt.date(yr, 7, 4)), "Independence Day (Observed)"),
            (nth_weekday(yr, 9, 0, 1), "Labor Day"),
            (nth_weekday(yr, 10, 0, 2), "Columbus Day"),
            (dt.date(yr, 11, 11), "Veterans Day"),
            (observed_date(dt.date(yr, 11, 11)), "Veterans Day (Observed)"),
            (nth_weekday(yr, 11, 3, 4), "Thanksgiving Day"),
            (dt.date(yr, 12, 25), "Christmas Day"),
            (observed_date(dt.date(yr, 12, 25)), "Christmas Day (Observed)"),
            (dt.date(yr, 12, 31), "New Year's Eve"),
        ]
        if yr >= 2021:
            cands.append((dt.date(yr, 6, 19), "Juneteenth"))
            cands.append((observed_date(dt.date(yr, 6, 19)), "Juneteenth (Observed)"))

        by_date: dict[dt.date, list[str]] = {}
        for d, name in cands:
            if d.year == yr or (d.year == yr - 1 and d.month == 12) or (d.year == yr + 1 and d.month == 1):
                if START_DATE <= d <= END_DATE:
                    by_date.setdefault(d, [])
                    if name not in by_date[d]:
                        by_date[d].append(name)
        for d, names in by_date.items():
            # Prefer non-(Observed) primary label when identical
            primary = next((n for n in names if "(Observed)" not in n), names[0])
            rows.append({"date": d.isoformat(), "holiday_name": primary})

    # Deduplicate across year boundaries (e.g. 2022-12-31 vs 2023-01-01)
    dedup: dict[str, str] = {}
    for r in rows:
        dedup.setdefault(r["date"], r["holiday_name"])
    final_rows = [{"date": d, "holiday_name": dedup[d]} for d in sorted(dedup)]

    out_path = weather_dir / "us_holidays.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["date", "holiday_name"])
        w.writeheader()
        w.writerows(final_rows)
    print(f"[HOLIDAYS] Wrote {len(final_rows)} holiday dates -> {out_path}", flush=True)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Re-fetch cached remote files")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    sched_dir = root / "data" / "raw" / "schedules"
    cache_dir = sched_dir / "cache"
    weather_dir = root / "data" / "raw" / "weather"
    sched_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    weather_dir.mkdir(parents=True, exist_ok=True)

    all_games: list[dict[str, Any]] = []
    all_games.extend(fetch_nfl(cache_dir, args.force))
    all_games.extend(fetch_mlb(cache_dir, args.force))
    all_games.extend(fetch_nba(cache_dir, args.force))
    all_games.extend(fetch_nhl(cache_dir, args.force))

    # Deduplicate by (game_id, team_city, team_abbr)
    seen: set[tuple[str, str, str]] = set()
    dedup_games: list[dict[str, Any]] = []
    for g in all_games:
        key = (g["game_id"], g["team_city"], g["team_abbr"])
        if key not in seen:
            seen.add(key)
            dedup_games.append(g)

    dedup_games.sort(key=lambda x: (x["start_utc"], x["team_city"], x["league"], x["team_abbr"]))

    games_path = sched_dir / "games_all.csv"
    fieldnames = [
        "game_id",
        "league",
        "season",
        "game_type",
        "team_city",
        "team_abbr",
        "opponent_abbr",
        "is_home",
        "is_playoff",
        "is_super_bowl",
        "is_overtime",
        "is_close",
        "team_won",
        "team_lost",
        "team_score",
        "opp_score",
        "margin",
        "start_utc",
        "end_utc_est",
        "start_local",
        "end_local_est",
        "local_tz",
        "local_date",
    ]
    with games_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(dedup_games)
    print(f"[SCHED] Wrote {len(dedup_games)} total game-team rows -> {games_path}", flush=True)

    fetch_weather(weather_dir, args.force)
    generate_holidays(weather_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())

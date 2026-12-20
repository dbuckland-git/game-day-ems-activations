#!/usr/bin/env python3
"""
Ingest and harmonize municipal 911 EMS dispatch records across:
  - Primary Hourly Cohort: NYC (FDNY 76xm-jjuj), Cincinnati (CFD vnsz-a3wp),
    Minneapolis (ArcGIS Incidents_Reported_911/FeatureServer/0)
  - Secondary Daily Cohort: Milwaukee (MFD CKAN calls-for-service, 2015-2023)

Pure Python 3 stdlib only. Resumable caching under data/raw/ems/.
Outputs:
  - data/processed/ems_hourly_counts.csv
  - data/processed/ems_daily_milwaukee.csv
  - data/processed/ems_ingestion_qc.json
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import math
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

USER_AGENT = "GameDayEMSResearch/1.0"
TIMEOUT_SEC = 45

OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)

OUTCOME_COLS = [
    "cardiac_chest_pain",
    "cardiac_arrest",
    "stroke_cva",
    "trauma_intox_control",
    "low_acuity_control",
    "all_ems",
]


def http_get_bytes(url: str, timeout: int = TIMEOUT_SEC, retries: int = 6) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with OPENER.open(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code in (429, 500, 502, 503, 504):
                time.sleep(min(30.0, 3.0 * (2 ** attempt)))
            else:
                raise
        except urllib.error.URLError as exc:
            last_err = exc
            if "name resolution" in str(exc).lower() or "nodename" in str(exc).lower():
                raise
            time.sleep(min(20.0, 2.0 * (attempt + 1)))
        except Exception as exc:
            last_err = exc
            time.sleep(min(20.0, 2.0 * (attempt + 1)))
    raise RuntimeError(f"GET failed for {url}: {last_err}")


def http_get_json(url: str, timeout: int = TIMEOUT_SEC, retries: int = 3) -> Any:
    return json.loads(http_get_bytes(url, timeout=timeout, retries=retries).decode("utf-8", errors="replace"))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def parse_float(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


# =============================================================================
# 1. CINCINNATI (Socrata vnsz-a3wp, 2015-2025)
# =============================================================================

CIN_STADIUMS = [
    (39.0955, -84.5161),  # Paycor Stadium
    (39.0979, -84.5082),  # Great American Ball Park
]

CIN_NON_MEDICAL_KEYWORDS = (
    "FIRE DRILL",
    "AUTOMATIC FIRE ALARM",
    "INFORMATION TELETYPE",
    "FALARM",
    "OUTDOOR FIRE",
    "STRUCTURE FIRE",
    "WIRES DOWN",
    "FUMES",
    "DETAIL/SPECIAL",
    "SALVAGE OPERATION",
    "INVESTIGATION (SELF",
    "SMOKE",
    "BRUSH",
    "TRASH",
    "DUMPSTER",
    "APPLIANCE FIRE",
    "VEHICLE FIRE",
    "ELEVATOR",
    "LOCKOUT",
    "WATER PROBLEM",
    "HAZMAT",
    "CARBON MONOXIDE",
    "GAS LEAK",
    "ODOR OF GAS",
    "FIRE ALARM",
    "TEST",
)


def classify_cincinnati_row(row: dict[str, str]) -> tuple[str | None, str]:
    """
    Returns (outcome_bucket_or_None_if_non_medical, source_used).
    outcome_bucket is one of OUTCOME_COLS[:-1] or 'other_ems' if medical but not in 5 specific buckets,
    or None if non-medical fire/alarm/admin call.
    """
    itype = (row.get("cfd_incident_type") or "").strip().upper()
    grp = (row.get("cfd_incident_type_group") or "").strip().upper()
    tid = (row.get("incident_type_id") or "").strip().upper()
    desc = (row.get("incident_type_desc") or "").strip().upper()
    combined = f"{grp} | {tid} | {desc}"

    # Exclude obvious non-medical fire/alarm/admin calls
    if any(kw in combined for kw in CIN_NON_MEDICAL_KEYWORDS):
        return None, "excluded_non_medical"

    if itype == "FIRE" and not any(
        kw in combined
        for kw in ("INJURY", "ACCIDENT", "ASSAULT", "MEDICAL", "HEART", "CHEST", "STROKE", "ARREST", "SICK", "OVERDOSE", "BREATH", "UNCONSCIOUS")
    ):
        return None, "excluded_fire_only"

    # Primary check via cfd_incident_type_group
    if grp:
        if "ARREST" in grp:
            return "cardiac_arrest", "group"
        if "CHEST PAIN" in grp or "HEART PROBLEM" in grp:
            return "cardiac_chest_pain", "group"
        if "STROKE" in grp or "CVA" in grp:
            return "stroke_cva", "group"
        if any(
            k in grp
            for k in (
                "ACCIDENT WITH INJURY",
                "ASSAULT",
                "DOMESTIC VIOLENCE",
                "TRAUMATIC",
                "TRAFFIC COLLISION",
                "TRAFFIC / TRANSPORTATION",
                "STAB",
                "GUNSHOT",
                "ROBBERY WITH INJURY",
                "RAPE WITH INJURY",
                "OVERDOSE",
                "HEROIN",
            )
        ):
            return "trauma_intox_control", "group"
        if any(k in grp for k in ("SICK PERSON", "ABDOMINAL PAIN", "BACK PAIN")):
            return "low_acuity_control", "group"
        if itype in ("ALS", "BLS", "MEDI") or any(
            k in grp for k in ("BREATHING", "MEDICAL", "UNCONSCIOUS", "FAINTING", "FALLS", "SEIZURE", "DIABETIC", "HEMORRHAGE", "PREGNANCY", "PERSON DOWN", "ALLERG", "CHOKING", "EYE PROBLEMS", "PSYCHIATRIC", "POISON")
        ):
            return "other_ems", "group"
        return None, "excluded_other_group"

    # Fallback when cfd_incident_type_group is NULL/empty -> parse incident_type_id & incident_type_desc
    tid_clean = tid.lstrip("=").strip()
    if not tid_clean and not desc:
        return None, "excluded_non_medical_tid"

    if tid_clean.startswith(
        (
            "FALARM",
            "INFOF",
            "DETAIL",
            "STILL",
            "FUMES",
            "WIRES",
            "OUTDR",
            "CALARM",
            "STUCK",
            "LOCK",
            "INVEST",
            "VEH",
            "SALV",
            "FDRILL",
            "PHELPF1",
            "AT",
            "HAZ",
            "GAS",
            "ELEV",
        )
    ):
        return None, "excluded_non_medical_tid"

    if tid_clean.startswith(("ARREST", "9B", "9D", "9E")) or "CARDIAC ARREST" in desc or "NOT BREATHING AT ALL" in desc:
        return "cardiac_arrest", "fallback_tid_desc"
    if (
        tid_clean.startswith(("CHESTPN", "HEARTPRB", "HEART", "10A", "10B", "10C", "10D", "19A", "19C", "19D"))
        or "CHEST PAIN" in desc
        or "HEART PROBLEM" in desc
        or "HEART ATTACK" in desc
    ):
        return "cardiac_chest_pain", "fallback_tid_desc"
    if tid_clean.startswith(("STROKE", "CVA", "28A", "28C")) or "STROKE" in desc or "CVA" in desc:
        return "stroke_cva", "fallback_tid_desc"
    if (
        tid_clean.startswith(
            (
                "ACCI",
                "ASSLTI",
                "ASSAULT",
                "DOMINJ",
                "OD",
                "OVERD",
                "HEROIN",
                "INJF",
                "INJ",
                "SHOOT",
                "STAB",
                "SHOT",
                "TRAUM",
                "TRAP",
                "ROB",
                "MVA",
                "29A",
                "29B",
                "29D",
                "4A",
                "4B",
                "4D",
                "27",
                "23",
                "30",
            )
        )
        or any(k in desc for k in ("ACCIDENT", "ASSAULT", "OVERDOSE", "HEROIN", "STAB", "GUNSHOT", "TRAUMA", "MOTOR VEHICLE", "DOMESTIC"))
    ):
        return "trauma_intox_control", "fallback_tid_desc"
    if tid_clean.startswith(("SICK", "SICKF", "ABDOM", "BACKPN", "HEADACHE", "26A", "26B", "1A", "5A")) or any(
        k in desc for k in ("SICK PERSON", "ABDOMINAL PAIN", "BACK PAIN")
    ):
        return "low_acuity_control", "fallback_tid_desc"

    if itype in ("ALS", "BLS", "MEDI") or tid_clean.startswith(
        (
            "BREATH",
            "FALL",
            "LIFT",
            "PERDWN",
            "FAINT",
            "SEIZURE",
            "BLEED",
            "DIABETIC",
            "PREG",
            "SUIC",
            "ALRGY",
            "EMS",
            "WELF",
            "WALKIN",
            "CHOKE",
            "PSYCH",
            "EYE",
            "BURN",
            "HEAT",
            "COLD",
            "ALLERG",
            "17",
            "12",
            "13",
            "21",
            "31",
            "32",
            "6",
            "11",
            "18",
            "24",
            "25",
            "2",
            "3",
            "7",
            "8",
            "14",
            "15",
            "16",
            "20",
            "22",
        )
    ):
        return "other_ems", "fallback_tid_desc"

    return None, "unmapped_null_group"


def ingest_cincinnati(raw_dir: Path, force: bool) -> tuple[dict[tuple[str, str, str], dict[str, int]], dict[str, Any]]:
    print("[EMS] Ingesting Cincinnati (CFD vnsz-a3wp, 2015-2025)...", flush=True)
    cdir = raw_dir / "cincinnati"
    cdir.mkdir(parents=True, exist_ok=True)
    counts: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOME_COLS})
    qc: dict[str, Any] = {
        "years": {},
        "classification_source": Counter(),
        "unmapped_null_group_top15": Counter(),
        "total_rows_read": 0,
        "total_ems_kept": 0,
        "stadium_rows": 0,
    }

    sel = urllib.parse.quote(
        "event_number,create_time_incident,cfd_incident_type,cfd_incident_type_group,incident_type_id,incident_type_desc,latitude_x,longitude_x,neighborhood"
    )
    for yr in range(2015, 2026):
        gz_path = cdir / f"cfd_{yr}.csv.gz"
        if force or not gz_path.exists() or gz_path.stat().st_size == 0:
            all_text_lines: list[str] = []
            offset = 0
            limit = 50000
            header_line = None
            while True:
                where = urllib.parse.quote(
                    f"create_time_incident >= '{yr}-01-01T00:00:00' AND create_time_incident < '{yr + 1}-01-01T00:00:00'"
                )
                url = (
                    f"https://data.cincinnati-oh.gov/resource/vnsz-a3wp.csv?$select={sel}"
                    f"&$where={where}&$order=create_time_incident%20ASC&$limit={limit}&$offset={offset}"
                )
                raw = http_get_bytes(url, timeout=60).decode("utf-8", errors="replace")
                lines = raw.splitlines()
                if not lines:
                    break
                if header_line is None:
                    header_line = lines[0]
                    all_text_lines.append(header_line)
                data_lines = lines[1:]
                all_text_lines.extend(data_lines)
                if len(data_lines) < limit:
                    break
                offset += limit
            with gzip.open(gz_path, "wt", encoding="utf-8") as gz:
                gz.write("\n".join(all_text_lines) + "\n")
            print(f"  -> Downloaded Cincinnati {yr}: {max(0, len(all_text_lines) - 1)} rows", flush=True)

        yr_total = 0
        yr_ems = 0
        yr_fallback = 0
        with gzip.open(gz_path, "rt", encoding="utf-8") as gz:
            reader = csv.DictReader(gz)
            for row in reader:
                yr_total += 1
                qc["total_rows_read"] += 1
                ts = (row.get("create_time_incident") or "").strip()
                if len(ts) < 13:
                    continue
                local_hour = f"{ts[:10]} {ts[11:13]}:00:00"
                bucket, src = classify_cincinnati_row(row)
                qc["classification_source"][src] += 1
                if src == "unmapped_null_group":
                    tid = (row.get("incident_type_id") or "").strip() or "(blank)"
                    qc["unmapped_null_group_top15"][tid] += 1
                if bucket is None:
                    continue
                if src == "fallback_tid_desc":
                    yr_fallback += 1
                yr_ems += 1
                qc["total_ems_kept"] += 1

                lat = parse_float(row.get("latitude_x"))
                lon = parse_float(row.get("longitude_x"))
                nb = (row.get("neighborhood") or "").strip().upper()
                is_stad = False
                if lat is not None and lon is not None:
                    is_stad = any(haversine_km(lat, lon, slat, slon) <= 1.0 for slat, slon in CIN_STADIUMS)
                elif nb == "DOWNTOWN":
                    is_stad = True
                if is_stad:
                    qc["stadium_rows"] += 1

                for scope in (("all",) if is_stad else ("all", "no_stadium")):
                    cdict = counts[("cincinnati", local_hour, "initial", scope)]
                    cdict["all_ems"] += 1
                    if bucket != "other_ems":
                        cdict[bucket] += 1

        qc["years"][str(yr)] = {"rows_read": yr_total, "ems_kept": yr_ems, "recovered_via_fallback": yr_fallback}

    qc["classification_source"] = dict(qc["classification_source"])
    qc["unmapped_null_group_top15"] = qc["unmapped_null_group_top15"].most_common(15)
    return counts, qc


# =============================================================================
# 2. MINNEAPOLIS (ArcGIS Incidents_Reported_911/FeatureServer/0, 2021-2025)
# =============================================================================

MSP_STADIUMS = [
    (44.9736, -93.2575),  # U.S. Bank Stadium
    (44.9817, -93.2776),  # Target Field
    (44.9795, -93.2761),  # Target Center
]


def classify_minneapolis_problem(problem: str, agency: str) -> tuple[str | None, bool]:
    """
    Returns (bucket_or_None, include_in_all_ems).
    Strictly restricted to Agency_Type == 'FIRE' (Fire-EMS co-response) for consistency
    across all Minneapolis outcomes; lacks standalone adult OHCA and BLS low-acuity denominator.
    """
    p = (problem or "").strip()
    pu = p.upper()
    ag = (agency or "").strip().upper()
    if ag != "FIRE":
        return None, False

    is_fire_ems = (
        "(FE)" in pu or "(PFE)" in pu or "(E)" in pu or "MEDICAL" in pu or "BREATH" in pu or "HEART" in pu or "STROKE" in pu or "UNCONSCIOUS" in pu
    ) and not pu.startswith(("F ALARM", "FIRE", "SMOKE", "CARBON", "GAS", "WIRES", "OUTSIDE FIRE"))

    if pu.startswith("HEART (FE)"):
        return "cardiac_chest_pain", True
    if pu.startswith("STROKE (FE)"):
        return "stroke_cva", True
    if any(
        k in pu
        for k in (
            "PERSONAL INJURY ACCIDENT",
            "POSS PERSONAL INJURY ACC",
            "PI ACCIDENT",
            "PI/HIT AND RUN",
            "ASSAULT",
            "DRUNK/INTOXICATED",
            "INJURIES FROM A FIGHT",
        )
    ):
        return "trauma_intox_control", True

    if is_fire_ems:
        return "other_ems", True
    return None, False


def ingest_minneapolis(raw_dir: Path, force: bool) -> tuple[dict[tuple[str, str, str], dict[str, Any]], dict[str, Any]]:
    print("[EMS] Ingesting Minneapolis (ArcGIS Incidents_Reported_911, 2021-2025)...", flush=True)
    mdir = raw_dir / "minneapolis"
    mdir.mkdir(parents=True, exist_ok=True)
    gz_path = mdir / "msp_2021_2025.csv.gz"
    layer_url = "https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/Incidents_Reported_911/FeatureServer/0/query"

    if force or not gz_path.exists() or gz_path.stat().st_size == 0:
        last_oid = 0
        total_fetched = 0
        fieldnames = [
            "OBJECTID",
            "Master_Incident_Number",
            "Response_Date",
            "Agency_Type",
            "Initial_Problem",
            "Problem__Final_",
            "Latitude",
            "Longitude",
            "Neighborhood__GIS_",
        ]
        # Buffer in memory or stream directly to gzip
        with gzip.open(gz_path, "wt", encoding="utf-8", newline="") as gz:
            writer = csv.DictWriter(gz, fieldnames=fieldnames)
            writer.writeheader()
            while True:
                where = (
                    "(Agency_Type='FIRE' OR Problem__Final_ IN ("
                    "'Drunk/Intoxicated Person (P)','Assault in Progress (P)','Assault Report Only (P)',"
                    "'Personal Injury Accident (PFE)','Personal Injury Accident (FE)','Poss Personal Injury Acc (P)',"
                    "'Heart (FE)','Stroke (FE)') OR Initial_Problem IN ("
                    "'Drunk/Intoxicated Person (P)','Assault in Progress (P)','Assault Report Only (P)',"
                    "'Personal Injury Accident (PFE)','Personal Injury Accident (FE)','Poss Personal Injury Acc (P)',"
                    f"'Heart (FE)','Stroke (FE)')) AND Response_Date >= TIMESTAMP '2020-12-31 18:00:00' "
                    f"AND Response_Date < TIMESTAMP '2026-01-01 07:00:00' AND OBJECTID > {last_oid}"
                )
                params = urllib.parse.urlencode(
                    {
                        "where": where,
                        "outFields": ",".join(fieldnames),
                        "orderByFields": "OBJECTID ASC",
                        "resultRecordCount": "16000",
                        "f": "json",
                    }
                )
                data = http_get_json(f"{layer_url}?{params}", timeout=60)
                feats = data.get("features", [])
                if not feats:
                    break
                for ft in feats:
                    attrs = ft.get("attributes", {})
                    oid = int(attrs.get("OBJECTID") or 0)
                    if oid > last_oid:
                        last_oid = oid
                    writer.writerow({k: attrs.get(k, "") for k in fieldnames})
                total_fetched += len(feats)
                print(f"  -> Minneapolis fetched {total_fetched} rows (last OBJECTID={last_oid})", flush=True)
                if len(feats) < 16000 and not data.get("exceededTransferLimit"):
                    break

    chi_tz = ZoneInfo("America/Chicago")
    counts: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(
        lambda: {
            "cardiac_chest_pain": 0,
            "cardiac_arrest": "",
            "stroke_cva": 0,
            "trauma_intox_control": 0,
            "low_acuity_control": "",
            "all_ems": 0,
        }
    )
    qc: dict[str, Any] = {
        "total_rows_read": 0,
        "kept_initial": 0,
        "kept_final": 0,
        "stadium_rows": 0,
        "by_year_final_all_ems": Counter(),
    }

    with gzip.open(gz_path, "rt", encoding="utf-8") as gz:
        reader = csv.DictReader(gz)
        for row in reader:
            qc["total_rows_read"] += 1
            ms_str = (row.get("Response_Date") or "").strip()
            if not ms_str:
                continue
            try:
                ts_utc = dt.datetime.fromtimestamp(float(ms_str) / 1000.0, tz=dt.timezone.utc)
            except ValueError:
                continue
            # ArcGIS Response_Date encodes local America/Chicago wall-clock time as UTC epoch ms
            ts_local = ts_utc.replace(tzinfo=None)
            if ts_local.year < 2021 or ts_local.year > 2025:
                continue
            local_hour = ts_local.strftime("%Y-%m-%d %H:00:00")
            ag = row.get("Agency_Type") or ""
            lat = parse_float(row.get("Latitude"))
            lon = parse_float(row.get("Longitude"))
            is_stad = False
            if lat is not None and lon is not None:
                is_stad = any(haversine_km(lat, lon, slat, slon) <= 1.0 for slat, slon in MSP_STADIUMS)
            if is_stad:
                qc["stadium_rows"] += 1

            for stage, col in (("initial", "Initial_Problem"), ("final", "Problem__Final_")):
                bucket, in_all_ems = classify_minneapolis_problem(row.get(col) or "", ag)
                if bucket is None and not in_all_ems:
                    continue
                if stage == "initial":
                    qc["kept_initial"] += 1
                else:
                    qc["kept_final"] += 1
                    if in_all_ems:
                        qc["by_year_final_all_ems"][str(ts_local.year)] += 1

                for scope in (("all",) if is_stad else ("all", "no_stadium")):
                    cdict = counts[("minneapolis", local_hour, stage, scope)]
                    if in_all_ems:
                        cdict["all_ems"] += 1
                    if bucket in ("cardiac_chest_pain", "stroke_cva", "trauma_intox_control"):
                        cdict[bucket] += 1

    qc["by_year_final_all_ems"] = dict(sorted(qc["by_year_final_all_ems"].items()))
    return counts, qc


# =============================================================================
# 3. NEW YORK CITY (FDNY Socrata 76xm-jjuj, Server-Side SoQL Aggregation)
# =============================================================================

NYC_STADIUM_ZIPS = ("10451", "11368", "10001", "11217", "11003")

NYC_OUTCOME_CODES = {
    "cardiac_chest_pain": ("CARD", "CARDBR", "CARDFC", "CDBRFC", "CARDRF", "CARDFT"),
    "cardiac_arrest": ("ARREST", "ARREFC", "DOA", "DDOA"),
    "stroke_cva": ("CVA", "CVAC", "CVACFC", "CVAFC", "CVACRF", "CVARF", "CVACFT"),
    "trauma_intox_control": ("INJURY", "INJMAJ", "INJMIN", "MVAINJ", "MVA", "PEDSTR", "TRAUMA", "STAB", "SHOT", "DRUG", "DRUGFC"),
    "low_acuity_control": ("SICK", "SICKFC", "SICMIN", "ABDPN", "ABDPFC", "HYPTN"),
}


def socrata_nyc_agg(where_clause: str, select_clause: str, group_clause: str) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode(
        {
            "$select": select_clause,
            "$where": where_clause,
            "$group": group_clause,
            "$limit": "50000",
        },
        quote_via=urllib.parse.quote,
    )
    url = f"https://data.cityofnewyork.us/resource/76xm-jjuj.json?{params}"
    return http_get_json(url, timeout=90, retries=6)


def probe_nyc_case_syntax() -> bool:
    """Test whether Socrata supports sum(case(...)) on 76xm-jjuj."""
    test_where = "incident_datetime >= '2024-01-01T00:00:00' AND incident_datetime < '2024-01-02T00:00:00'"
    test_sel = (
        "date_trunc_ymd(incident_datetime) as dt, date_extract_hh(incident_datetime) as hr, "
        "sum(case(initial_call_type in ('CARD','CARDBR'), 1, true, 0)) as cardiac_chest_pain, count(*) as all_ems"
    )
    try:
        res = socrata_nyc_agg(test_where, test_sel, "dt, hr")
        return bool(res and "cardiac_chest_pain" in res[0])
    except Exception as exc:
        print(f"  [NYC probe] sum(case(...)) fallback triggered: {exc}", flush=True)
        return False


def format_nyc_local_hour(dt_str: str, hr_val: Any) -> str:
    # date_trunc_ymd returns e.g. '2024-01-01T00:00:00.000'
    d_part = str(dt_str)[:10]
    hr_int = int(float(hr_val))
    return f"{d_part} {hr_int:02d}:00:00"


def nyc_build_select(col: str) -> str:
    parts = [
        "date_trunc_ymd(incident_datetime) as dt",
        "date_extract_hh(incident_datetime) as hr",
    ]
    for bucket, codes in NYC_OUTCOME_CODES.items():
        in_list = ",".join(f"'{c}'" for c in codes)
        parts.append(f"sum(case({col} in ({in_list}), 1, true, 0)) as {bucket}")
    parts.append("count(*) as all_ems")
    return ", ".join(parts)


def fetch_nyc_slice(where_base: str, col: str, use_case: bool) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOME_COLS})
    if use_case:
        rows = socrata_nyc_agg(where_base, nyc_build_select(col), "dt, hr")
        for r in rows:
            lh = format_nyc_local_hour(r["dt"], r["hr"])
            for c in OUTCOME_COLS:
                out[lh][c] += int(float(r.get(c) or 0))
        return out

    # Fallback: separate filtered grouped queries per outcome + total
    tot_rows = socrata_nyc_agg(where_base, "date_trunc_ymd(incident_datetime) as dt, date_extract_hh(incident_datetime) as hr, count(*) as n", "dt, hr")
    for r in tot_rows:
        lh = format_nyc_local_hour(r["dt"], r["hr"])
        out[lh]["all_ems"] += int(float(r["n"]))
    for bucket, codes in NYC_OUTCOME_CODES.items():
        in_list = ",".join(f"'{c}'" for c in codes)
        w = f"({where_base}) AND {col} in ({in_list})"
        b_rows = socrata_nyc_agg(w, "date_trunc_ymd(incident_datetime) as dt, date_extract_hh(incident_datetime) as hr, count(*) as n", "dt, hr")
        for r in b_rows:
            lh = format_nyc_local_hour(r["dt"], r["hr"])
            out[lh][bucket] += int(float(r["n"]))
    return out


def nyc_build_combined_select() -> str:
    parts = [
        "date_trunc_ymd(incident_datetime) as dt",
        "date_extract_hh(incident_datetime) as hr",
        "count(*) as all_ems",
    ]
    for prefix, col in (("init", "initial_call_type"), ("fin", "final_call_type")):
        for bucket, codes in NYC_OUTCOME_CODES.items():
            in_list = ",".join(f"'{c}'" for c in codes)
            parts.append(f"sum(case({col} in ({in_list}), 1, true, 0)) as {prefix}_{bucket}")
    return ", ".join(parts)


def fetch_nyc_combined_slice(where_base: str, use_case: bool) -> tuple[dict[str, dict[str, int]], dict[str, dict[str, int]]]:
    init_out: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOME_COLS})
    fin_out: dict[str, dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOME_COLS})
    if use_case:
        rows = socrata_nyc_agg(where_base, nyc_build_combined_select(), "dt, hr")
        for r in rows:
            lh = format_nyc_local_hour(r["dt"], r["hr"])
            tot = int(float(r.get("all_ems") or 0))
            init_out[lh]["all_ems"] += tot
            fin_out[lh]["all_ems"] += tot
            for c in OUTCOME_COLS[:-1]:
                init_out[lh][c] += int(float(r.get(f"init_{c}") or 0))
                fin_out[lh][c] += int(float(r.get(f"fin_{c}") or 0))
        return init_out, fin_out

    for col, target in (("initial_call_type", init_out), ("final_call_type", fin_out)):
        part = fetch_nyc_slice(where_base, col, False)
        for lh, vals in part.items():
            for c in OUTCOME_COLS:
                target[lh][c] += vals[c]
    return init_out, fin_out


def ingest_nyc(raw_dir: Path, force: bool) -> tuple[dict[tuple[str, str, str], dict[str, int]], dict[str, Any]]:
    print("[EMS] Ingesting NYC (FDNY 76xm-jjuj via quarterly combined SoQL, 2015-2025)...", flush=True)
    ndir = raw_dir / "nyc"
    ndir.mkdir(parents=True, exist_ok=True)
    all_cached = not force and all(
        (ndir / f"nyc_agg_{yr}.json").exists() and (ndir / f"nyc_agg_{yr}.json").stat().st_size > 0
        for yr in range(2015, 2026)
    )
    use_case = True if all_cached else probe_nyc_case_syntax()
    print(f"  -> NYC SoQL sum(case(...)) supported: {use_case} (cached={all_cached})", flush=True)

    counts: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOME_COLS})
    qc: dict[str, Any] = {"soql_case_supported": use_case, "years": {}}
    stad_zip_sql = ",".join(f"'{z}'" for z in NYC_STADIUM_ZIPS)

    for yr in range(2015, 2026):
        cache_file = ndir / f"nyc_agg_{yr}.json"
        if force or not cache_file.exists() or cache_file.stat().st_size == 0:
            quarters = [
                (f"{yr}-01-01T00:00:00", f"{yr}-04-01T00:00:00"),
                (f"{yr}-04-01T00:00:00", f"{yr}-07-01T00:00:00"),
                (f"{yr}-07-01T00:00:00", f"{yr}-10-01T00:00:00"),
                (f"{yr}-10-01T00:00:00", f"{yr + 1}-01-01T00:00:00"),
            ]
            yr_payload: dict[str, dict[str, dict[str, int]]] = {
                "initial_all": defaultdict(lambda: {c: 0 for c in OUTCOME_COLS}),
                "final_all": defaultdict(lambda: {c: 0 for c in OUTCOME_COLS}),
                "initial_stad": defaultdict(lambda: {c: 0 for c in OUTCOME_COLS}),
                "final_stad": defaultdict(lambda: {c: 0 for c in OUTCOME_COLS}),
            }
            for qi, (t0, t1) in enumerate(quarters, start=1):
                qfile = ndir / f"nyc_agg_{yr}_q{qi}.json"
                if not force and qfile.exists() and qfile.stat().st_size > 0:
                    qdata = json.loads(qfile.read_text(encoding="utf-8"))
                else:
                    base_filter = (
                        f"incident_datetime >= '{t0}' AND incident_datetime < '{t1}' "
                        f"AND (transfer_indicator IS NULL OR transfer_indicator != 'Y') "
                        f"AND (standby_indicator IS NULL OR standby_indicator != 'Y') "
                        f"AND initial_call_type NOT IN ('STNDBY','STNDBM','SPEVNT') "
                        f"AND NOT starts_with(initial_call_type, 'T-')"
                    )
                    stad_filter = f"({base_filter}) AND zipcode in ({stad_zip_sql})"
                    init_all_q, fin_all_q = fetch_nyc_combined_slice(base_filter, use_case)
                    init_stad_q, fin_stad_q = fetch_nyc_combined_slice(stad_filter, use_case)
                    qdata = {
                        "initial_all": dict(init_all_q),
                        "final_all": dict(fin_all_q),
                        "initial_stad": dict(init_stad_q),
                        "final_stad": dict(fin_stad_q),
                    }
                    qfile.write_text(json.dumps(qdata), encoding="utf-8")
                    q_tot = sum(v["all_ems"] for v in qdata["initial_all"].values())
                    print(f"    -> NYC {yr} Q{qi}: {len(qdata['initial_all'])} hours, {q_tot} EMS calls", flush=True)

                for key in ("initial_all", "final_all", "initial_stad", "final_stad"):
                    for lh, vals in qdata[key].items():
                        for c in OUTCOME_COLS:
                            yr_payload[key][lh][c] += int(vals.get(c, 0))

            serializable = {k: dict(v) for k, v in yr_payload.items()}
            cache_file.write_text(json.dumps(serializable), encoding="utf-8")
            tot_yr = sum(v["all_ems"] for v in serializable["initial_all"].values())
            stad_yr = sum(v["all_ems"] for v in serializable["initial_stad"].values())
            print(f"  -> NYC {yr} complete: {len(serializable['initial_all'])} hours, {tot_yr} EMS calls ({stad_yr} in stadium ZIPs)", flush=True)

        yr_data = json.loads(cache_file.read_text(encoding="utf-8"))
        yr_tot = 0
        yr_stad = 0
        for stage, all_k, stad_k in (
            ("initial", "initial_all", "initial_stad"),
            ("final", "final_all", "final_stad"),
        ):
            all_map = yr_data[all_k]
            stad_map = yr_data[stad_k]
            for lh, vals in all_map.items():
                stad_vals = stad_map.get(lh, {})
                for c in OUTCOME_COLS:
                    v_all = int(vals.get(c, 0))
                    v_st = int(stad_vals.get(c, 0))
                    counts[("nyc", lh, stage, "all")][c] = v_all
                    counts[("nyc", lh, stage, "no_stadium")][c] = max(0, v_all - v_st)
                if stage == "initial":
                    yr_tot += int(vals.get("all_ems", 0))
                    yr_stad += int(stad_vals.get("all_ems", 0))
        qc["years"][str(yr)] = {"hours": len(yr_data["initial_all"]), "all_ems_initial": yr_tot, "stadium_zip_ems": yr_stad}

    return counts, qc


# =============================================================================
# 4. MILWAUKEE (CKAN calls-for-service, 2015-2023 Daily Cohort)
# =============================================================================

MIL_STADIUM_ZIPS = {"53203", "53214"}


def normalize_mil_date(raw_d: str) -> str | None:
    s = (raw_d or "").strip()
    if not s or s.lower() == "incident date":
        return None
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return s[:10]
    if "/" in s:
        parts = s.split(" ")[0].split("/")
        if len(parts) == 3:
            m, d, y = parts
            if len(y) == 4:
                return f"{y}-{int(m):02d}-{int(d):02d}"
    return None


def classify_mil_mpds(call_str: str) -> str | None:
    s = (call_str or "").strip()
    su = s.upper()
    if not su or su in ("ORIGINAL CALL FOR SERVICE TYPE", "FINAL CALL FOR SERVICE TYPE"):
        return None
    # Exclude non-911 / scheduled service / fire alarms / queue placeholders
    if any(
        k in su
        for k in (
            "PRIVATE AMBULANCE",
            "COMMUNITY PARAMEDIC",
            "ALARM",
            "CARBON MONOXIDE",
            "LIMITED RESPONSE",
            "AWAIT CLEARANCE",
            "FIRE",
            "WIRES",
            "LOCKOUT",
            "WATER",
        )
    ):
        return None

    # Arrest strictly MPDS Protocol 9 (excludes 32D01 Possible DOA Protocol 32 inflation)
    if any(k in su for k in ("RESPIRATORY ARREST", "CARDIAC OR RESPIRATORY ARREST", "CARDIAC ARREST", "(9B", "(9D", "(9E", ": 9")):
        return "cardiac_arrest"
    # Cardiac / Chest Pain (MPDS 10* or 19*)
    if (
        "CHEST PAIN" in su
        or "HEART PROBLEM" in su
        or "ABNORMAL HEART RATE" in su
        or "CARDIAC HISTORY" in su
        or any(tok in su for tok in ("(10A", "(10B", "(10C", "(10D", ": 10", "(19A", "(19C", "(19D", ": 19"))
    ):
        return "cardiac_chest_pain"
    # Stroke (MPDS 28*)
    if "STROKE" in su or any(tok in su for tok in ("(28A", "(28C", ": 28")):
        return "stroke_cva"
    # Trauma / MVA / Assault / Overdose (both 2015-2019 text labels and 2020-2023 MPDS 29*, 4*, 23*, 27*)
    if any(
        k in su
        for k in (
            "TRAFFIC/TRANSPORTATION",
            "TRAFFIC",
            "ACCIDENT",
            "M.V.A",
            "MVA",
            "ASSAULT",
            "OVERDOSE",
            "NARCOTIC/OPIOID",
            "SHOOTING",
            "STABBING",
            "(29",
            "(4A",
            "(4B",
            "(4D",
            "(23",
            "(27",
        )
    ):
        return "trauma_intox_control"
    # Low-acuity control (both 2015-2019 text labels and 2020-2023 MPDS 26A*, 5A*, 1A*)
    if su == "SICK" or any(k in su for k in ("SICK PERSON", "ABDOMINAL PAIN", "BACK PAIN", "26A", "5A0", "1A0")):
        return "low_acuity_control"

    return "other_ems"


def fetch_milwaukee_csv_bytes(url: str, rid: str) -> bytes:
    """Download Milwaukee CKAN resource CSV, falling back to datastore dump or paginated datastore_search on 403."""
    try:
        return http_get_bytes(url, timeout=60)
    except urllib.error.HTTPError as exc:
        if exc.code not in (401, 403, 404):
            raise
        dump_url = f"https://data.milwaukee.gov/datastore/dump/{rid}?format=csv"
        try:
            return http_get_bytes(dump_url, timeout=60)
        except Exception:
            pass

        # Paginate via CKAN datastore_search API (proven accessible in Step 1 audit)
        all_records: list[dict[str, Any]] = []
        field_names: list[str] = []
        offset = 0
        limit = 32000
        while True:
            api_url = f"https://data.milwaukee.gov/api/3/action/datastore_search?resource_id={rid}&limit={limit}&offset={offset}"
            res = http_get_json(api_url, timeout=60).get("result", {})
            if not field_names:
                field_names = [f["id"] for f in res.get("fields", []) if f["id"] != "_id"]
            recs = res.get("records", [])
            if not recs:
                break
            all_records.extend(recs)
            if len(recs) < limit:
                break
            offset += limit

        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=field_names, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(all_records)
        return buf.getvalue().encode("utf-8")


def ingest_milwaukee(raw_dir: Path, force: bool) -> tuple[dict[tuple[str, str, str], dict[str, int]], dict[str, Any]]:
    print("[EMS] Ingesting Milwaukee (CKAN calls-for-service, 2015-2023)...", flush=True)
    mdir = raw_dir / "milwaukee"
    mdir.mkdir(parents=True, exist_ok=True)

    cached_files = sorted(mdir.glob("mfd_*.csv"))
    file_entries: list[tuple[str, str, str | None, Path]] = []
    if not force and len(cached_files) >= 9:
        for fpath in cached_files:
            # Filename format: mfd_{safe_name}_{rid8}.csv
            stem_parts = fpath.stem.split("_")
            rname = stem_parts[1] if len(stem_parts) >= 3 else fpath.stem
            rid = stem_parts[-1] if len(stem_parts) >= 3 else fpath.stem
            file_entries.append((rid, rname, None, fpath))
    else:
        pkg = http_get_json("https://data.milwaukee.gov/api/3/action/package_show?id=calls-for-service")
        resources = pkg.get("result", {}).get("resources", [])
        for r in resources:
            if (r.get("format") or "").upper() != "CSV":
                continue
            rid = r["id"]
            rname = (r.get("name") or rid).strip()
            url = r.get("url")
            if not url:
                continue
            safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in rname)
            fpath = mdir / f"mfd_{safe_name}_{rid[:8]}.csv"
            file_entries.append((rid, rname, url, fpath))

    file_audit: list[dict[str, Any]] = []
    for rid, rname, url, fpath in file_entries:
        if force or not fpath.exists() or fpath.stat().st_size == 0:
            if not url:
                raise RuntimeError(f"Missing URL for uncached Milwaukee file {fpath}")
            data = fetch_milwaukee_csv_bytes(url, rid)
            fpath.write_bytes(data)
        else:
            data = fpath.read_bytes()

        sha = hashlib.sha256(data).hexdigest()
        text = data.decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        yr_counts: Counter[str] = Counter()
        min_d, max_d = None, None
        valid_rows = 0
        for row in reader:
            norm = {k.strip().lower().replace(" ", "_"): v for k, v in row.items() if k}
            raw_d = norm.get("incident_date") or ""
            nd = normalize_mil_date(raw_d)
            if not nd:
                continue
            valid_rows += 1
            yr_counts[nd[:4]] += 1
            if min_d is None or nd < min_d:
                min_d = nd
            if max_d is None or nd > max_d:
                max_d = nd
        file_audit.append(
            {
                "resource_id": rid,
                "name": rname,
                "file": str(fpath.name),
                "sha256": sha,
                "valid_rows": valid_rows,
                "min_date": min_d,
                "max_date": max_d,
                "years_present": dict(sorted(yr_counts.items())),
            }
        )
        print(f"  -> Milwaukee file {fpath.name}: {valid_rows} rows ({min_d}..{max_d}), years={dict(sorted(yr_counts.items()))}", flush=True)

    # Resolve overlapping/duplicate resources cleanly:
    # For each calendar year 2015..2023, choose the single authoritative file covering that year
    # (prefer a dedicated single-year file; if a multi-year file is identical/authoritative, assign each year once).
    year_to_source: dict[str, dict[str, Any]] = {}
    for yr in [str(y) for y in range(2015, 2024)]:
        cands = [fa for fa in file_audit if fa["years_present"].get(yr, 0) > 0]
        if not cands:
            continue
        # Prefer file whose name explicitly contains yr and has fewest extraneous years, else largest count for yr
        cands.sort(key=lambda x: (0 if yr in x["name"] else 1, len(x["years_present"]), -x["years_present"][yr]))
        year_to_source[yr] = cands[0]

    counts: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: {c: 0 for c in OUTCOME_COLS})
    year_ems_summary: dict[str, int] = {}

    # Read each authoritative year slice exactly once!
    by_file: dict[str, list[str]] = defaultdict(list)
    for yr, fa in year_to_source.items():
        by_file[fa["file"]].append(yr)

    for fname, assigned_years in by_file.items():
        fpath = mdir / fname
        assigned_set = set(assigned_years)
        with fpath.open("r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                norm = {k.strip().lower().replace(" ", "_"): v for k, v in row.items() if k}
                raw_d = norm.get("incident_date") or ""
                nd = normalize_mil_date(raw_d)
                if not nd or nd[:4] not in assigned_set:
                    continue
                zip_c = (norm.get("zip_code") or "").strip()[:5]
                is_stad = zip_c in MIL_STADIUM_ZIPS
                orig_val = norm.get("original_call_for_service_type") or ""
                fin_val = norm.get("final_call_for_service_type") or ""

                for stage, call_val in (("initial", orig_val), ("final", fin_val)):
                    bucket = classify_mil_mpds(call_val)
                    if bucket is None:
                        continue
                    if stage == "final":
                        year_ems_summary[nd[:4]] = year_ems_summary.get(nd[:4], 0) + 1
                    for scope in (("all",) if is_stad else ("all", "no_stadium")):
                        cdict = counts[("milwaukee", nd, stage, scope)]
                        cdict["all_ems"] += 1
                        if bucket != "other_ems":
                            cdict[bucket] += 1

    qc = {
        "files_inspected": file_audit,
        "authoritative_year_mapping": {yr: fa["file"] for yr, fa in sorted(year_to_source.items())},
        "ems_kept_by_year_final": dict(sorted(year_ems_summary.items())),
    }
    return counts, qc


def write_hourly_csv(path: Path, rows_map: dict[tuple[str, str, str, str], dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["city", "local_hour", "stage", "scope"] + OUTCOME_COLS
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for (city, lh, stage, scope) in sorted(rows_map.keys()):
            rec = {"city": city, "local_hour": lh, "stage": stage, "scope": scope}
            rec.update(rows_map[(city, lh, stage, scope)])
            w.writerow(rec)
    print(f"[DONE] Wrote {len(rows_map)} hourly rows -> {path}", flush=True)


def write_daily_csv(path: Path, rows_map: dict[tuple[str, str, str, str], dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["city", "date", "stage", "scope"] + OUTCOME_COLS
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for (city, d, stage, scope) in sorted(rows_map.keys()):
            rec = {"city": city, "date": d, "stage": stage, "scope": scope}
            rec.update(rows_map[(city, d, stage, scope)])
            w.writerow(rec)
    print(f"[DONE] Wrote {len(rows_map)} daily rows -> {path}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Re-download cached raw files")
    parser.add_argument(
        "--cities",
        default="cincinnati,minneapolis,nyc,milwaukee",
        help="Comma-separated subset of cities to ingest",
    )
    args = parser.parse_args()
    targets = {c.strip().lower() for c in args.cities.split(",") if c.strip()}

    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "data" / "raw" / "ems"
    proc_dir = root / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    proc_dir.mkdir(parents=True, exist_ok=True)

    hourly_all: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    daily_mil: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    qc_report: dict[str, Any] = {"generated_at_utc": dt.datetime.now(tz=dt.timezone.utc).isoformat()}

    if "cincinnati" in targets:
        cin_counts, cin_qc = ingest_cincinnati(raw_dir, args.force)
        hourly_all.update(cin_counts)
        qc_report["cincinnati"] = cin_qc

    if "minneapolis" in targets:
        msp_counts, msp_qc = ingest_minneapolis(raw_dir, args.force)
        hourly_all.update(msp_counts)
        qc_report["minneapolis"] = msp_qc

    if "nyc" in targets:
        nyc_counts, nyc_qc = ingest_nyc(raw_dir, args.force)
        hourly_all.update(nyc_counts)
        qc_report["nyc"] = nyc_qc

    if "milwaukee" in targets:
        mil_counts, mil_qc = ingest_milwaukee(raw_dir, args.force)
        daily_mil.update(mil_counts)
        qc_report["milwaukee"] = mil_qc

    if hourly_all:
        write_hourly_csv(proc_dir / "ems_hourly_counts.csv", hourly_all)
    if daily_mil:
        write_daily_csv(proc_dir / "ems_daily_milwaukee.csv", daily_mil)

    qc_path = proc_dir / "ems_ingestion_qc.json"
    qc_path.write_text(json.dumps(qc_report, indent=2), encoding="utf-8")
    print(f"[DONE] Wrote QC summary -> {qc_path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

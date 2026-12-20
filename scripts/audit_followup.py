#!/usr/bin/env python3
"""Targeted follow-up queries to complete NYC, Milwaukee, Minneapolis, and San Diego audit details."""

import json
import ssl
import urllib.parse
import urllib.request
from pathlib import Path

OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)

def get_json(url: str, timeout: int = 25):
    req = urllib.request.Request(url, headers={"User-Agent": "GameDayEMSResearchAudit/1.0"})
    with OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))

def main():
    out = {}

    # 1. NYC exact earliest/latest using correct column name incident_id + yearly counts
    nyc = {}
    try:
        sel = urllib.parse.quote("incident_id,incident_datetime,initial_call_type,final_call_type,borough,zipcode")
        nyc["earliest"] = get_json(
            f"https://data.cityofnewyork.us/resource/76xm-jjuj.json?$select={sel}&$where="
            + urllib.parse.quote("incident_datetime < '2006-01-01T00:00:00'")
            + "&$order=incident_datetime%20ASC&$limit=3"
        )
    except Exception as e:
        nyc["earliest_err"] = str(e)
    try:
        nyc["latest"] = get_json(
            f"https://data.cityofnewyork.us/resource/76xm-jjuj.json?$select={sel}&$where="
            + urllib.parse.quote("incident_datetime >= '2026-01-01T00:00:00'")
            + "&$order=incident_datetime%20DESC&$limit=3"
        )
    except Exception as e:
        nyc["latest_err"] = str(e)
    try:
        nyc["by_year"] = get_json(
            "https://data.cityofnewyork.us/resource/76xm-jjuj.json?$select="
            + urllib.parse.quote("date_extract_y(incident_datetime) as yr, count(*) as n")
            + "&$group=yr&$order=yr%20ASC&$limit=50",
            timeout=35,
        )
    except Exception as e:
        nyc["by_year_err"] = str(e)
    out["nyc_followup"] = nyc

    # 2. Milwaukee stroke/arrest/cardiac/chest/intox/assault counts in 2023 & Current
    mil = {}
    try:
        rid_2023 = "9a333fe8-8358-4b45-a301-d72e9258299b"
        sql = urllib.parse.quote(
            f'SELECT "Final_Call_for_Service_Type", COUNT(*) AS n FROM "{rid_2023}" '
            f'WHERE LOWER("Final_Call_for_Service_Type") SIMILAR TO \'%(stroke|cva|arrest|card|chest|heart|intox|alcoh|assault|m.v.a|mva)%\' '
            f'GROUP BY "Final_Call_for_Service_Type" ORDER BY n DESC LIMIT 100'
        )
        mil["2023_targeted_codes"] = get_json(
            f"https://data.milwaukee.gov/api/3/action/datastore_search_sql?sql={sql}"
        ).get("result", {}).get("records", [])
    except Exception as e:
        mil["2023_err"] = str(e)
    out["milwaukee_followup"] = mil

    # 3. Minneapolis targeted medical/arrest/stroke/heart/intox/assault in Problem__Final_
    msp = {}
    try:
        layer = "https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/Incidents_Reported_911/FeatureServer/0"
        where = urllib.parse.quote("Agency_Type = 'FIRE'")
        stat = urllib.parse.quote(json.dumps([{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"}]))
        grp = urllib.parse.quote("Problem__Final_")
        res = get_json(f"{layer}/query?where={where}&groupByFieldsForStatistics={grp}&outStatistics={stat}&orderByFields=n%20DESC&f=json")
        msp["fire_problem_final"] = [ft["attributes"] for ft in res.get("features", [])]
    except Exception as e:
        msp["fire_err"] = str(e)
    out["minneapolis_followup"] = msp

    # 4. San Diego data.json catalog check for Fire/EMS
    sd = {}
    try:
        cat = get_json("https://data.sandiego.gov/data.json", timeout=25)
        ds_list = cat.get("dataset", [])
        sd["total_datasets"] = len(ds_list)
        sd["fire_matches"] = [
            {
                "title": item.get("title"),
                "landingPage": item.get("landingPage"),
                "modified": item.get("modified"),
                "distributions": [
                    {"title": dist.get("title"), "downloadURL": dist.get("downloadURL"), "format": dist.get("format")}
                    for dist in item.get("distribution", [])
                ],
            }
            for item in ds_list
            if any(w in (item.get("title") or "").lower() for w in ("fire", "ems", "medical", "911"))
        ]
    except Exception as e:
        sd["data_json_err"] = str(e)
    out["sandiego_followup"] = sd

    # 5. Cincinnati stroke/arrest/cardiac/chest/intox top codes in incident_type_desc
    cin = {}
    try:
        where = urllib.parse.quote(
            "cfd_incident_type_group LIKE '%STROKE%' OR cfd_incident_type_group LIKE '%HEART%' "
            "OR cfd_incident_type_group LIKE '%CHEST%' OR cfd_incident_type_group LIKE '%ARREST%'"
        )
        cin["cardiac_stroke_groups"] = get_json(
            "https://data.cincinnati-oh.gov/resource/vnsz-a3wp.json?$select="
            + urllib.parse.quote("cfd_incident_type_group,cfd_incident_type,count(*) as n")
            + f"&$where={where}&$group=cfd_incident_type_group,cfd_incident_type&$order=n%20DESC&$limit=100"
        )
    except Exception as e:
        cin["err"] = str(e)
    out["cincinnati_followup"] = cin

    p = Path(__file__).resolve().parent.parent / "data" / "audit_followup.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Wrote", p)

if __name__ == "__main__":
    main()

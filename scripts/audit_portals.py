#!/usr/bin/env python3
"""
Live audit of publicly accessible U.S. municipal EMS/CAD open-data portals.

Uses pure Python 3 standard library only. Queries metadata, schemas, date spans,
timestamp precision, approximate row counts, and cardiac/arrest/stroke/control
call-type codes without downloading full bulk datasets.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import ssl
import sys
import traceback
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "GameDayEMSResearchAudit/1.0"
TIMEOUT_SEC = 15

KEYWORDS = (
    "card",
    "chest",
    "arrest",
    "cva",
    "stroke",
    "tia",
    "neuro",
    "heart",
    "stemi",
    "acs",
    "ami",
    "intox",
    "alcoh",
    "etoh",
    "assault",
    "mvc",
    "mva",
    "motor",
    "traffic",
    "trauma",
    "injur",
    "sick",
    "medic",
    "aid",
    "uncon",
    "diffbr",
    "breath",
    "resp",
    "syncope",
)


def make_opener() -> urllib.request.OpenerDirector:
    ctx = ssl.create_default_context()
    handler = urllib.request.HTTPSHandler(context=ctx)
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), handler)


OPENER = make_opener()


def http_get_bytes(
    url: str,
    timeout: int = TIMEOUT_SEC,
    max_bytes: int | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/csv, */*"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    with OPENER.open(req, timeout=timeout) as resp:
        status = getattr(resp, "status", 200)
        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        if max_bytes is None:
            data = resp.read()
        else:
            data = resp.read(max_bytes)
        return status, resp_headers, data


def http_get_json(url: str, timeout: int = TIMEOUT_SEC) -> Any:
    _, _, data = http_get_bytes(url, timeout=timeout)
    return json.loads(data.decode("utf-8", errors="replace"))


def http_head(url: str, timeout: int = TIMEOUT_SEC) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT},
        method="HEAD",
    )
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return {
                "status": getattr(resp, "status", 200),
                "content_length": resp.headers.get("Content-Length"),
                "last_modified": resp.headers.get("Last-Modified"),
                "content_type": resp.headers.get("Content-Type"),
            }
    except Exception as exc:
        return {"error": str(exc)}


def matches_keywords(text: str | None) -> bool:
    if not text:
        return False
    low = text.lower()
    return any(kw in low for kw in KEYWORDS)


def filter_keyword_rows(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    matched = []
    for row in rows:
        val = str(row.get(key) or "")
        if matches_keywords(val):
            matched.append(row)
    return matched


def safe_run(fn) -> dict[str, Any]:
    try:
        return fn()
    except Exception as exc:
        return {
            "status": "error",
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(limit=4),
        }


def try_query(fn) -> tuple[Any, str | None]:
    try:
        return fn(), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def socrata_view_summary(domain: str, dataset_id: str) -> dict[str, Any]:
    url = f"https://{domain}/api/views/{dataset_id}.json"
    view = http_get_json(url)
    columns = [
        {
            "fieldName": c.get("fieldName"),
            "name": c.get("name"),
            "dataTypeName": c.get("dataTypeName"),
        }
        for c in view.get("columns", [])
    ]
    attachments = view.get("metadata", {}).get("attachments", [])
    rows_updated_at = view.get("rowsUpdatedAt")
    rows_updated_iso = (
        dt.datetime.fromtimestamp(rows_updated_at, tz=dt.timezone.utc).isoformat()
        if isinstance(rows_updated_at, (int, float))
        else None
    )
    return {
        "id": view.get("id"),
        "name": view.get("name"),
        "attribution": view.get("attribution"),
        "description": (view.get("description") or "")[:600],
        "rowsUpdatedAt": rows_updated_at,
        "rowsUpdatedAt_iso": rows_updated_iso,
        "downloadCount": view.get("downloadCount"),
        "attachments": [
            {"filename": a.get("filename"), "assetId": a.get("assetId")}
            for a in attachments
        ],
        "columns": columns,
        "cached_row_count_hint": view.get("columns", [{}])[0].get("cachedContents", {}).get("non_null")
        if view.get("columns")
        else None,
    }


def socrata_query(domain: str, dataset_id: str, params: dict[str, str], timeout: int = TIMEOUT_SEC) -> Any:
    qs = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    url = f"https://{domain}/resource/{dataset_id}.json?{qs}"
    return http_get_json(url, timeout=timeout)


def audit_nyc() -> dict[str, Any]:
    domain = "data.cityofnewyork.us"
    ds_id = "76xm-jjuj"
    out: dict[str, Any] = {
        "city": "New York City, NY",
        "agency": "FDNY",
        "platform": "Socrata",
        "dataset_id": ds_id,
        "domain": domain,
    }
    view, err = try_query(lambda: socrata_view_summary(domain, ds_id))
    if err:
        out["view_error"] = err
    else:
        out["view"] = view

    # Bounded earliest (< 2014) and latest (>= 2025) to avoid full-table sort timeout
    sel = "cad_incident_id,incident_datetime,initial_call_type,final_call_type,initial_severity_level_code,final_severity_level_code,incident_disposition_code,borough,zipcode"
    earliest, err = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {"$select": sel, "$where": "incident_datetime < '2014-01-01T00:00:00'", "$order": "incident_datetime ASC", "$limit": "3"},
            timeout=25,
        )
    )
    if err:
        earliest, err = try_query(
            lambda: socrata_query(domain, ds_id, {"$select": sel, "$order": "incident_datetime ASC", "$limit": "3"}, timeout=25)
        )
    out["earliest_rows"] = earliest
    if err:
        out["earliest_error"] = err

    latest, err = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {"$select": sel, "$where": "incident_datetime >= '2025-01-01T00:00:00'", "$order": "incident_datetime DESC", "$limit": "3"},
            timeout=25,
        )
    )
    if err:
        latest, err = try_query(
            lambda: socrata_query(domain, ds_id, {"$select": sel, "$order": "incident_datetime DESC", "$limit": "3"}, timeout=25)
        )
    out["latest_rows"] = latest
    if err:
        out["latest_error"] = err

    cnt, err = try_query(lambda: socrata_query(domain, ds_id, {"$select": "count(*)"}, timeout=25))
    if err:
        out["row_count_error"] = err
    else:
        out["row_count"] = cnt

    where_2024 = "incident_datetime >= '2024-01-01T00:00:00' AND incident_datetime < '2025-01-01T00:00:00'"
    cnt_2024, err = try_query(lambda: socrata_query(domain, ds_id, {"$select": "count(*)", "$where": where_2024}, timeout=25))
    if err:
        out["row_count_2024_error"] = err
    else:
        out["row_count_2024"] = cnt_2024

    init_2024, err = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {
                "$select": "initial_call_type,count(*) as n",
                "$where": where_2024,
                "$group": "initial_call_type",
                "$order": "count(*) DESC",
                "$limit": "200",
            },
            timeout=30,
        )
    )
    if err:
        out["init_2024_error"] = err
    else:
        out["initial_call_types_2024_count"] = len(init_2024)
        out["initial_call_types_2024_all"] = init_2024
        out["keyword_matched_initial_2024"] = filter_keyword_rows(init_2024, "initial_call_type")

    final_2024, err = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {
                "$select": "final_call_type,count(*) as n",
                "$where": where_2024,
                "$group": "final_call_type",
                "$order": "count(*) DESC",
                "$limit": "200",
            },
            timeout=30,
        )
    )
    if err:
        out["final_2024_error"] = err
    else:
        out["final_call_types_2024_count"] = len(final_2024)
        out["final_call_types_2024_all"] = final_2024
        out["keyword_matched_final_2024"] = filter_keyword_rows(final_2024, "final_call_type")

    disp_2024, err = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {
                "$select": "incident_disposition_code,count(*) as n",
                "$where": where_2024,
                "$group": "incident_disposition_code",
                "$order": "count(*) DESC",
                "$limit": "50",
            },
            timeout=25,
        )
    )
    if err:
        out["disposition_codes_2024_error"] = err
    else:
        out["disposition_codes_2024"] = disp_2024

    out["status"] = "ok" if ("view" in out or earliest or init_2024) else "error"
    return out


def audit_cincinnati() -> dict[str, Any]:
    domain = "data.cincinnati-oh.gov"
    cat_url = f"https://api.us.socrata.com/api/catalog/v1?domains={domain}&q=Cincinnati%20Fire%20Incidents"
    cat = http_get_json(cat_url)
    results = cat.get("results", [])
    candidates = [
        {
            "id": r.get("resource", {}).get("id"),
            "name": r.get("resource", {}).get("name"),
            "updatedAt": r.get("resource", {}).get("updatedAt"),
            "link": r.get("link"),
        }
        for r in results
    ]
    ds_id = None
    for c in candidates:
        if "fire incidents" in (c.get("name") or "").lower():
            ds_id = c.get("id")
            break
    if not ds_id and candidates:
        ds_id = candidates[0]["id"]

    out: dict[str, Any] = {
        "city": "Cincinnati, OH",
        "agency": "Cincinnati Fire Department (CFD)",
        "platform": "Socrata",
        "domain": domain,
        "catalog_candidates": candidates,
        "dataset_id": ds_id,
    }
    if not ds_id:
        out["status"] = "not_found"
        return out

    view = socrata_view_summary(domain, ds_id)
    out["view"] = view
    col_names = [c["fieldName"] for c in view["columns"]]

    ts_col = None
    for cand in ("create_time_incident", "incident_datetime", "dispatch_time_primary_unit", "create_time", "incident_date"):
        if cand in col_names:
            ts_col = cand
            break
    if not ts_col:
        for c in view["columns"]:
            if c.get("dataTypeName") == "calendar_date":
                ts_col = c["fieldName"]
                break
    out["timestamp_column"] = ts_col

    if ts_col:
        out["earliest_rows"], out["earliest_error"] = try_query(
            lambda: socrata_query(domain, ds_id, {"$where": f"{ts_col} IS NOT NULL", "$order": f"{ts_col} ASC", "$limit": "3"})
        )
        out["latest_rows"], out["latest_error"] = try_query(
            lambda: socrata_query(domain, ds_id, {"$where": f"{ts_col} IS NOT NULL", "$order": f"{ts_col} DESC", "$limit": "3"})
        )

    out["row_count"], out["row_count_error"] = try_query(
        lambda: socrata_query(domain, ds_id, {"$select": "count(*)"}, timeout=20)
    )

    for grp_col in ("cfd_incident_type_group", "cfd_incident_type", "incident_type_desc", "incident_type_id"):
        if grp_col in col_names:
            rows, err = try_query(
                lambda c=grp_col: socrata_query(
                    domain,
                    ds_id,
                    {"$select": f"{c},count(*) as n", "$group": c, "$order": "count(*) DESC", "$limit": "200"},
                    timeout=20,
                )
            )
            if err:
                out[f"dist_{grp_col}_error"] = err
            else:
                out[f"dist_{grp_col}_count"] = len(rows)
                out[f"dist_{grp_col}_top30"] = rows[:30]
                out[f"dist_{grp_col}_keyword_matches"] = filter_keyword_rows(rows, grp_col)

    out["status"] = "ok"
    return out


def audit_mesa() -> dict[str, Any]:
    out: dict[str, Any] = {"city": "Mesa, AZ", "agency": "Mesa Fire and Medical Department (MFMD)", "platform": "Socrata"}
    cat_entries = []
    for dom in ("citydata.mesaaz.gov", "data.mesaaz.gov"):
        cat, err = try_query(lambda d=dom: http_get_json(f"https://api.us.socrata.com/api/catalog/v1?domains={d}&q=Fire"))
        if err:
            cat_entries.append({"domain": dom, "error": err})
        else:
            for r in cat.get("results", []):
                cat_entries.append(
                    {
                        "domain": dom,
                        "id": r.get("resource", {}).get("id"),
                        "name": r.get("resource", {}).get("name"),
                        "updatedAt": r.get("resource", {}).get("updatedAt"),
                        "link": r.get("link"),
                    }
                )
    out["catalog_candidates"] = cat_entries

    targets = [("citydata.mesaaz.gov", "3wic-ufd2")]
    for c in cat_entries:
        if c.get("id") and (c.get("domain"), c.get("id")) not in targets:
            name_low = (c.get("name") or "").lower()
            if any(k in name_low for k in ("fire", "medical", "ems", "incident", "dispatch")):
                targets.append((c["domain"], c["id"]))

    audited = []
    for dom, ds_id in targets[:3]:
        item: dict[str, Any] = {"domain": dom, "dataset_id": ds_id}
        try:
            view = socrata_view_summary(dom, ds_id)
            item["view"] = view
            col_names = [c["fieldName"] for c in view["columns"]]
            ts_col = next((c["fieldName"] for c in view["columns"] if c.get("dataTypeName") == "calendar_date"), None)
            item["timestamp_column"] = ts_col
            item["row_count"], item["row_count_error"] = try_query(
                lambda: socrata_query(dom, ds_id, {"$select": "count(*)"}, timeout=20)
            )
            if ts_col:
                item["earliest_rows"], _ = try_query(
                    lambda: socrata_query(dom, ds_id, {"$where": f"{ts_col} IS NOT NULL", "$order": f"{ts_col} ASC", "$limit": "2"})
                )
                item["latest_rows"], _ = try_query(
                    lambda: socrata_query(dom, ds_id, {"$where": f"{ts_col} IS NOT NULL", "$order": f"{ts_col} DESC", "$limit": "2"})
                )
            else:
                item["sample_rows"], _ = try_query(lambda: socrata_query(dom, ds_id, {"$limit": "3"}))

            for col in col_names:
                if any(k in col.lower() for k in ("type", "reason", "nature", "categ", "desc", "problem", "incident", "priority", "code")):
                    if "date" in col.lower() or "time" in col.lower() or col.lower() == "id":
                        continue
                    dist, err = try_query(
                        lambda c=col: socrata_query(
                            dom,
                            ds_id,
                            {"$select": f"{c},count(*) as n", "$group": c, "$order": "count(*) DESC", "$limit": "150"},
                            timeout=18,
                        )
                    )
                    if err:
                        item[f"dist_{col}_error"] = err
                    else:
                        item[f"dist_{col}_count"] = len(dist)
                        item[f"dist_{col}_top25"] = dist[:25]
                        item[f"dist_{col}_keyword_matches"] = filter_keyword_rows(dist, col)
            item["status"] = "ok"
        except Exception as exc:
            item["status"] = "error"
            item["error"] = str(exc)
        audited.append(item)

    out["datasets"] = audited
    out["status"] = "ok" if any(d.get("status") == "ok" for d in audited) else "error"
    return out


def audit_milwaukee() -> dict[str, Any]:
    base = "https://data.milwaukee.gov/api/3/action"
    out: dict[str, Any] = {
        "city": "Milwaukee, WI",
        "agency": "Milwaukee Fire Department (MFD)",
        "platform": "CKAN",
        "portal": "https://data.milwaukee.gov",
    }
    packages_found: dict[str, Any] = {}
    for q in ("EMS+Calls+For+Service", "MFD"):
        res = http_get_json(f"{base}/package_search?q={q}&rows=20")
        for pkg in res.get("result", {}).get("results", []):
            packages_found[pkg["id"]] = pkg

    pkg_summaries = []
    for pkg in packages_found.values():
        p_info: dict[str, Any] = {
            "id": pkg.get("id"),
            "name": pkg.get("name"),
            "title": pkg.get("title"),
            "notes": (pkg.get("notes") or "")[:500],
            "resources": [],
        }
        for r in pkg.get("resources", []):
            rid = r.get("id")
            r_url = r.get("url")
            r_info: dict[str, Any] = {
                "id": rid,
                "name": r.get("name"),
                "format": r.get("format"),
                "url": r_url,
                "datastore_active": r.get("datastore_active"),
                "last_modified": r.get("last_modified"),
                "size": r.get("size"),
            }
            title_low = (pkg.get("title") or "").lower()
            if ("ems" in title_low or "calls for service" in title_low or "mfd" in title_low) and (
                r.get("format", "").upper() == "CSV" or r.get("datastore_active")
            ):
                if r.get("datastore_active"):
                    ds, err = try_query(lambda r_id=rid: http_get_json(f"{base}/datastore_search?resource_id={r_id}&limit=5"))
                    if err:
                        r_info["datastore_error"] = err
                    else:
                        result = ds.get("result", {})
                        r_info["datastore_total"] = result.get("total")
                        r_info["fields"] = result.get("fields")
                        r_info["sample_records"] = result.get("records")

                        field_ids = [f["id"] for f in result.get("fields", [])]
                        date_col = next((f for f in field_ids if "date" in f.lower() or "time" in f.lower()), None)
                        if date_col:
                            sql_minmax = f'SELECT MIN("{date_col}") AS min_dt, MAX("{date_col}") AS max_dt, COUNT(*) AS n FROM "{rid}"'
                            sq = urllib.parse.quote(sql_minmax)
                            mm, err_mm = try_query(lambda q_url=f"{base}/datastore_search_sql?sql={sq}": http_get_json(q_url))
                            if err_mm:
                                r_info["sql_minmax_error"] = err_mm
                            else:
                                r_info["sql_minmax"] = mm.get("result", {}).get("records")

                        for col in field_ids:
                            if any(k in col.lower() for k in ("type", "nature", "problem", "call")) and col != "_id":
                                sql_dist = f'SELECT "{col}", COUNT(*) AS n FROM "{rid}" GROUP BY "{col}" ORDER BY n DESC LIMIT 150'
                                sq2 = urllib.parse.quote(sql_dist)
                                d_res, d_err = try_query(lambda q_url=f"{base}/datastore_search_sql?sql={sq2}": http_get_json(q_url))
                                if d_err:
                                    r_info[f"dist_{col}_error"] = d_err
                                else:
                                    recs = d_res.get("result", {}).get("records", [])
                                    r_info[f"dist_{col}_count"] = len(recs)
                                    r_info[f"dist_{col}_top20"] = recs[:20]
                                    r_info[f"dist_{col}_keyword_matches"] = filter_keyword_rows(recs, col)
                elif r_url:
                    r_info["head"] = http_head(r_url)
                    chunk_res, c_err = try_query(lambda u=r_url: http_get_bytes(u, max_bytes=32768))
                    if c_err:
                        r_info["csv_preview_error"] = c_err
                    else:
                        r_info["csv_preview_lines"] = chunk_res[2].decode("utf-8", errors="replace").splitlines()[:8]
            p_info["resources"].append(r_info)
        pkg_summaries.append(p_info)

    out["packages"] = pkg_summaries
    out["status"] = "ok"
    return out


def audit_arcgis_layer(name: str, layer_url: str) -> dict[str, Any]:
    print(f"    [ArcGIS] auditing {name}: {layer_url}", flush=True)
    info: dict[str, Any] = {"name": name, "url": layer_url}
    meta = http_get_json(f"{layer_url}?f=json", timeout=15)
    fields = [{"name": f.get("name"), "type": f.get("type"), "alias": f.get("alias")} for f in meta.get("fields", [])]
    info["fields"] = fields
    info["maxRecordCount"] = meta.get("maxRecordCount")

    cnt, err = try_query(lambda: http_get_json(f"{layer_url}/query?where=1%3D1&returnCountOnly=true&f=json", timeout=15))
    info["count"] = cnt.get("count") if cnt else None
    if err:
        info["count_error"] = err

    date_field = next((f["name"] for f in fields if f["type"] == "esriFieldTypeDate"), None)
    info["date_field"] = date_field
    if date_field:
        stats_param = urllib.parse.quote(
            json.dumps(
                [
                    {"statisticType": "min", "onStatisticField": date_field, "outStatisticFieldName": "min_dt"},
                    {"statisticType": "max", "onStatisticField": date_field, "outStatisticFieldName": "max_dt"},
                ]
            )
        )
        st, err = try_query(lambda: http_get_json(f"{layer_url}/query?where=1%3D1&outStatistics={stats_param}&f=json", timeout=15))
        if err:
            info["date_range_error"] = err
        else:
            feats = st.get("features", [])
            if feats:
                attrs = feats[0].get("attributes", {})
                for k in ("min_dt", "max_dt"):
                    v = attrs.get(k)
                    if isinstance(v, (int, float)):
                        attrs[f"{k}_iso"] = dt.datetime.fromtimestamp(v / 1000.0, tz=dt.timezone.utc).isoformat()
                info["date_range"] = attrs

    samp, err = try_query(lambda: http_get_json(f"{layer_url}/query?where=1%3D1&outFields=*&resultRecordCount=5&f=json", timeout=15))
    if err:
        info["sample_error"] = err
    else:
        sample_attrs = []
        for f in samp.get("features", []):
            a = dict(f.get("attributes", {}))
            if date_field and isinstance(a.get(date_field), (int, float)):
                a[f"{date_field}_iso"] = dt.datetime.fromtimestamp(a[date_field] / 1000.0, tz=dt.timezone.utc).isoformat()
            sample_attrs.append(a)
        info["sample_records"] = sample_attrs

    oid_field = meta.get("objectIdField") or "OBJECTID"
    for f in fields:
        fn = f["name"]
        if any(k in fn.lower() for k in ("agency", "problem", "type", "call", "nature", "desc", "disp", "service")):
            stat = urllib.parse.quote(json.dumps([{"statisticType": "count", "onStatisticField": oid_field, "outStatisticFieldName": "n"}]))
            grp_url = (
                f"{layer_url}/query?where=1%3D1&groupByFieldsForStatistics={urllib.parse.quote(fn)}"
                f"&outStatistics={stat}&orderByFields={urllib.parse.quote('n DESC')}&f=json"
            )
            grp, err = try_query(lambda u=grp_url: http_get_json(u, timeout=15))
            if err:
                info[f"dist_{fn}_error"] = err
            else:
                rows = [ft.get("attributes", {}) for ft in grp.get("features", [])]
                info[f"dist_{fn}_count"] = len(rows)
                info[f"dist_{fn}_top30"] = rows[:30]
                info[f"dist_{fn}_keyword_matches"] = filter_keyword_rows(rows, fn)

    return info


def audit_minneapolis() -> dict[str, Any]:
    out: dict[str, Any] = {
        "city": "Minneapolis, MN",
        "agency": "Minneapolis 911 / MPD / MFD",
        "platform": "ArcGIS Hub / FeatureServer",
        "portal": "https://opendata.minneapolismn.gov",
    }
    hub_candidates = []
    for q in ("911", "Fire"):
        hub, err = try_query(lambda qq=q: http_get_json(f"https://opendata.minneapolismn.gov/api/v3/datasets?filter[q]={qq}", timeout=15))
        if err:
            out[f"hub_error_{q}"] = err
        else:
            for item in hub.get("data", []):
                attrs = item.get("attributes", {})
                hub_candidates.append(
                    {
                        "id": item.get("id"),
                        "name": attrs.get("name"),
                        "url": attrs.get("url"),
                        "recordCount": attrs.get("recordCount"),
                        "modified": attrs.get("modified"),
                        "source": attrs.get("source"),
                    }
                )

    agol, err = try_query(
        lambda: http_get_json(
            "https://www.arcgis.com/sharing/rest/search?q="
            + urllib.parse.quote('("Incidents Reported 911" OR "Fire Incidents") AND Minneapolis')
            + "&num=10&f=json",
            timeout=15,
        )
    )
    agol_candidates = []
    if err:
        out["agol_search_error"] = err
    else:
        for res in agol.get("results", []):
            agol_candidates.append(
                {
                    "id": res.get("id"),
                    "title": res.get("title"),
                    "owner": res.get("owner"),
                    "type": res.get("type"),
                    "url": res.get("url"),
                    "modified": res.get("modified"),
                }
            )

    out["hub_candidates"] = hub_candidates
    out["agol_candidates"] = agol_candidates

    # Prioritize "Incidents Reported 911" or Fire/EMS FeatureServer layers (max 3)
    layer_urls: list[tuple[str, str]] = []
    seen = set()
    for src in hub_candidates + agol_candidates:
        u = src.get("url")
        name = src.get("name") or src.get("title") or ""
        if u and ("FeatureServer" in u or "MapServer" in u) and u not in seen:
            seen.add(u)
            layer_urls.append((name, u))

    layer_urls.sort(key=lambda x: (0 if "911" in x[0].lower() else 1, 0 if "fire" in x[0].lower() or "ems" in x[0].lower() else 1))

    layers_audited = []
    for name, u in layer_urls[:3]:
        target_u = u.rstrip("/")
        meta, err = try_query(lambda tu=target_u: http_get_json(f"{tu}?f=json", timeout=15))
        if err:
            layers_audited.append({"name": name, "url": target_u, "error": err})
            continue
        if "layers" in meta and "fields" not in meta:
            for lyr in meta["layers"][:2]:
                sub_u = f"{target_u}/{lyr['id']}"
                res, l_err = try_query(lambda n=f"{name} / {lyr.get('name')}", su=sub_u: audit_arcgis_layer(n, su))
                layers_audited.append(res if not l_err else {"name": name, "url": sub_u, "error": l_err})
        else:
            res, l_err = try_query(lambda n=name, tu=target_u: audit_arcgis_layer(n, tu))
            layers_audited.append(res if not l_err else {"name": name, "url": target_u, "error": l_err})

    out["layers"] = layers_audited
    out["status"] = "ok" if layers_audited else "partial"
    return out


def audit_sandiego() -> dict[str, Any]:
    out: dict[str, Any] = {
        "city": "San Diego, CA",
        "agency": "San Diego Fire-Rescue Department (SDFD)",
        "platform": "San Diego Open Data / seshat.datasd.org CSV",
    }
    pages = [
        "https://data.sandiego.gov/datasets/fire-calls-for-service/",
        "https://data.sandiego.gov/datasets/fire-incident-problem-counts/",
    ]
    csv_urls: list[str] = []
    for p in pages:
        res, err = try_query(lambda pp=p: http_get_bytes(pp, timeout=15))
        if err:
            out[f"page_error_{p}"] = err
        else:
            html = res[2].decode("utf-8", errors="replace")
            found = re.findall(r"https?://seshat\.datasd\.org/[^\s\"'<>]+\.csv", html)
            out[f"page_links_{p.strip('/').split('/')[-1]}"] = sorted(set(found))
            csv_urls.extend(found)

    csv_urls = sorted(set(csv_urls))
    files_info = []
    for u in csv_urls:
        finfo: dict[str, Any] = {"url": u, "head": http_head(u)}
        is_dict = "dict" in u.lower()
        size_bytes = None
        cl = finfo["head"].get("content_length")
        if cl and cl.isdigit():
            size_bytes = int(cl)
            finfo["size_mb"] = round(size_bytes / (1024 * 1024), 2)

        if is_dict or (size_bytes is not None and size_bytes < 5 * 1024 * 1024):
            res, err = try_query(lambda uu=u: http_get_bytes(uu, timeout=25))
            if err:
                finfo["read_error"] = err
            else:
                text = res[2].decode("utf-8", errors="replace")
                lines = text.splitlines()
                finfo["line_count"] = len(lines)
                finfo["preview_lines"] = lines[:30]
                if "problem_counts" in u.lower() or "problem" in ",".join(lines[:1]).lower():
                    reader = csv.DictReader(io.StringIO(text))
                    prob_counts: dict[str, int] = {}
                    min_d, max_d = None, None
                    for row in reader:
                        p_val = row.get("problem") or row.get("PROBLEM") or row.get("call_category") or row.get("type")
                        if p_val:
                            cnt = 1
                            for ck in ("count", "COUNT", "incidents", "n"):
                                if row.get(ck) and row[ck].isdigit():
                                    cnt = int(row[ck])
                                    break
                            prob_counts[p_val] = prob_counts.get(p_val, 0) + cnt
                        for dk in ("date_response", "year_month", "month", "date", "response_date"):
                            dv = row.get(dk)
                            if dv:
                                if min_d is None or dv < min_d:
                                    min_d = dv
                                if max_d is None or dv > max_d:
                                    max_d = dv
                    sorted_probs = sorted(prob_counts.items(), key=lambda x: -x[1])
                    finfo["distinct_problem_count"] = len(sorted_probs)
                    finfo["top_problems"] = sorted_probs[:40]
                    finfo["keyword_matched_problems"] = [(k, v) for k, v in sorted_probs if matches_keywords(k)]
                    if min_d or max_d:
                        finfo["date_span_in_file"] = {"min": min_d, "max": max_d}
        else:
            res, err = try_query(lambda uu=u: http_get_bytes(uu, max_bytes=32768))
            if err:
                finfo["read_error"] = err
            else:
                finfo["preview_lines"] = res[2].decode("utf-8", errors="replace").splitlines()[:10]
                if size_bytes is not None and size_bytes < 25 * 1024 * 1024 and ("2024" in u or "2025" in u):
                    full_res, f_err = try_query(lambda uu=u: http_get_bytes(uu, timeout=30))
                    if f_err:
                        finfo["stream_error"] = f_err
                    else:
                        text = full_res[2].decode("utf-8", errors="replace")
                        reader = csv.DictReader(io.StringIO(text))
                        prob_counts = {}
                        min_dt, max_dt = None, None
                        total_rows = 0
                        for row in reader:
                            total_rows += 1
                            p_val = row.get("problem") or row.get("PROBLEM") or row.get("call_category")
                            if p_val:
                                prob_counts[p_val] = prob_counts.get(p_val, 0) + 1
                            dt_val = row.get("date_response") or row.get("call_date") or row.get("datetime")
                            if dt_val:
                                if min_dt is None or dt_val < min_dt:
                                    min_dt = dt_val
                                if max_dt is None or dt_val > max_dt:
                                    max_dt = dt_val
                        sorted_probs = sorted(prob_counts.items(), key=lambda x: -x[1])
                        finfo["streamed_total_rows"] = total_rows
                        finfo["streamed_date_span"] = {"min": min_dt, "max": max_dt}
                        finfo["distinct_problem_count"] = len(sorted_probs)
                        finfo["top_problems"] = sorted_probs[:40]
                        finfo["keyword_matched_problems"] = [(k, v) for k, v in sorted_probs if matches_keywords(k)]
        files_info.append(finfo)

    out["files"] = files_info
    out["status"] = "ok" if files_info else "error"
    return out


def audit_seattle() -> dict[str, Any]:
    domain = "data.seattle.gov"
    ds_id = "kzjm-xkqj"
    out: dict[str, Any] = {
        "city": "Seattle, WA",
        "agency": "Seattle Fire Department (SFD)",
        "platform": "Socrata",
        "dataset_id": ds_id,
        "tier": "Tier-2 Benchmark",
    }
    out["view"] = socrata_view_summary(domain, ds_id)
    out["earliest_rows"], _ = try_query(lambda: socrata_query(domain, ds_id, {"$where": "datetime IS NOT NULL", "$order": "datetime ASC", "$limit": "2"}))
    out["latest_rows"], _ = try_query(lambda: socrata_query(domain, ds_id, {"$where": "datetime IS NOT NULL", "$order": "datetime DESC", "$limit": "2"}))
    out["row_count"], out["row_count_error"] = try_query(lambda: socrata_query(domain, ds_id, {"$select": "count(*)"}, timeout=20))
    types, err = try_query(
        lambda: socrata_query(domain, ds_id, {"$select": "type,count(*) as n", "$group": "type", "$order": "count(*) DESC", "$limit": "50"}, timeout=20)
    )
    if err:
        out["types_error"] = err
    else:
        out["distinct_types_top50"] = types
        out["keyword_matched_types"] = filter_keyword_rows(types, "type")
    out["status"] = "ok"
    return out


def audit_sf() -> dict[str, Any]:
    domain = "data.sfgov.org"
    ds_id = "nuek-vuh3"
    out: dict[str, Any] = {
        "city": "San Francisco, CA",
        "agency": "SFFD",
        "platform": "Socrata",
        "dataset_id": ds_id,
        "tier": "Tier-2 Benchmark",
    }
    out["view"] = socrata_view_summary(domain, ds_id)
    out["earliest_rows"], _ = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {"$select": "call_number,call_type,call_type_group,received_dttm,final_priority,unit_type", "$where": "received_dttm < '2005-01-01T00:00:00'", "$order": "received_dttm ASC", "$limit": "2"},
        )
    )
    out["latest_rows"], _ = try_query(
        lambda: socrata_query(
            domain,
            ds_id,
            {"$select": "call_number,call_type,call_type_group,received_dttm,final_priority,unit_type", "$where": "received_dttm >= '2025-01-01T00:00:00'", "$order": "received_dttm DESC", "$limit": "2"},
        )
    )
    out["row_count"], out["row_count_error"] = try_query(lambda: socrata_query(domain, ds_id, {"$select": "count(*)"}, timeout=20))
    types, err = try_query(
        lambda: socrata_query(domain, ds_id, {"$select": "call_type,count(*) as n", "$group": "call_type", "$order": "count(*) DESC", "$limit": "30"}, timeout=25)
    )
    if err:
        out["types_error"] = err
    else:
        out["distinct_call_types_top30"] = types
        out["keyword_matched_types"] = filter_keyword_rows(types, "call_type")
    out["status"] = "ok"
    return out


def audit_bonus_socrata_catalog() -> dict[str, Any]:
    domains = [
        "data.kcmo.org",
        "dallasopendata.com",
        "data.montgomerycountymd.gov",
        "data.austintexas.gov",
    ]
    results = {}
    for dom in domains:
        try:
            url = f"https://api.us.socrata.com/api/catalog/v1?domains={dom}&q=" + urllib.parse.quote("EMS OR Fire incidents")
            cat = http_get_json(url, timeout=15)
            results[dom] = [
                {
                    "id": r.get("resource", {}).get("id"),
                    "name": r.get("resource", {}).get("name"),
                    "type": r.get("resource", {}).get("type"),
                    "updatedAt": r.get("resource", {}).get("updatedAt"),
                    "columns_field_name": r.get("resource", {}).get("columns_field_name", [])[:20],
                }
                for r in cat.get("results", [])[:6]
            ]
        except Exception as exc:
            results[dom] = {"error": str(exc)}
    return results


def write_report(out_path: Path, report: dict[str, Any]) -> None:
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "audit_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "audit_timestamp_utc": dt.datetime.now(tz=dt.timezone.utc).isoformat(),
        "tier1_candidates": {},
        "tier2_benchmarks": {},
        "bonus_socrata_catalog_scan": {},
    }

    tier1_tasks = [
        ("nyc", audit_nyc),
        ("cincinnati", audit_cincinnati),
        ("mesa", audit_mesa),
        ("milwaukee", audit_milwaukee),
        ("minneapolis", audit_minneapolis),
        ("sandiego", audit_sandiego),
    ]
    for key, fn in tier1_tasks:
        print(f"[AUDIT] Tier-1: {key}...", flush=True)
        res = safe_run(fn)
        report["tier1_candidates"][key] = res
        write_report(out_path, report)
        print(f"  -> status={res.get('status')}", flush=True)

    tier2_tasks = [
        ("seattle", audit_seattle),
        ("san_francisco", audit_sf),
    ]
    for key, fn in tier2_tasks:
        print(f"[AUDIT] Tier-2: {key}...", flush=True)
        res = safe_run(fn)
        report["tier2_benchmarks"][key] = res
        write_report(out_path, report)
        print(f"  -> status={res.get('status')}", flush=True)

    print("[AUDIT] Bonus Socrata catalog scan...", flush=True)
    report["bonus_socrata_catalog_scan"] = safe_run(audit_bonus_socrata_catalog)
    write_report(out_path, report)
    print(f"[DONE] Wrote {out_path} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

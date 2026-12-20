#!/usr/bin/env python3
"""Probe NYC FDNY 76xm-jjuj initial_call_type distributions in 2015, 2018, 2023, 2024."""

import json
import ssl
import urllib.parse
import urllib.request
from pathlib import Path

OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)

KEYWORDS = ("CARD", "CHEST", "ARREST", "CVA", "HEART", "DIFFBR", "RESP", "STROKE", "DOA")


def main() -> int:
    out = {}
    for yr in (2015, 2018, 2023, 2024):
        where = (
            f"incident_datetime >= '{yr}-01-01T00:00:00' AND incident_datetime < '{yr + 1}-01-01T00:00:00' "
            f"AND (transfer_indicator IS NULL OR transfer_indicator != 'Y') "
            f"AND (standby_indicator IS NULL OR standby_indicator != 'Y')"
        )
        params = urllib.parse.urlencode(
            {
                "$select": "initial_call_type, count(*) as n",
                "$where": where,
                "$group": "initial_call_type",
                "$order": "count(*) DESC",
                "$limit": "250",
            },
            quote_via=urllib.parse.quote,
        )
        url = f"https://data.cityofnewyork.us/resource/76xm-jjuj.json?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "GameDayEMSResearch/1.0"})
        with OPENER.open(req, timeout=45) as r:
            rows = json.loads(r.read().decode("utf-8", errors="replace"))
        kw_rows = [
            x for x in rows if any(k in (x.get("initial_call_type") or "").upper() for k in KEYWORDS)
        ]
        out[str(yr)] = {
            "distinct_count": len(rows),
            "top35": rows[:35],
            "cardiac_resp_stroke_codes": kw_rows,
        }
        print(f"NYC {yr}: {len(rows)} codes, matched={len(kw_rows)}")

    p = Path(__file__).resolve().parent.parent / "data" / "processed" / "nyc_coding_probe.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Wrote", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Municipal EMS Open-Data Portal Audit and Cross-City Codebook

*Audit executed live against municipal open-data APIs on `2026-12-18` (UTC) using [`scripts/audit_portals.py`](../scripts/audit_portals.py) and [`scripts/audit_followup.py`](../scripts/audit_followup.py). Raw structured outputs are stored in [`data/audit_results.json`](../data/audit_results.json) and [`data/audit_followup.json`](../data/audit_followup.json).*

---

## 1. Inclusion Criteria & Cohort Assignment

Each candidate municipal dataset was evaluated against four pre-specified criteria required for a multi-city, sub-daily time-stratified case-crossover analysis:
1. **Sub-daily temporal resolution:** Exact calendar date plus hour/minute/second timestamps in local or UTC time.
2. **Clinical complaint granularity:** Dispatch and/or final call-type codes distinguishing suspected acute cardiac/chest pain, cardiac arrest, and stroke/CVA from non-cardiac medical and trauma/intoxication calls.
3. **Multi-year historical span:** At least 3 full seasons of Big-4 professional sports schedules.
4. **Population-wide 911 EMS capture:** Citywide EMS/fire-EMS dispatch records rather than police-only or coarse aggregate summaries.

Based on live API verification, audited portals fall into four tiers:
* **Primary Pooled Cohort (3 cities; 14 Big-4 franchises + Super Bowl):** New York City (FDNY), Cincinnati (CFD), and Minneapolis (Minneapolis 911 / Fire-EMS co-response).
* **Secondary Daily Cohort (1 city; 2–3 Big-4/regional franchises + Super Bowl):** Milwaukee (MFD) — granular MPDS clinical codes, but date-only timestamps.
* **Tertiary Volume / Care-Deferral Sensitivity Cohort (3 cities; 9 Big-4 franchises + Super Bowl):** San Francisco (SFFD), Seattle (SFD), and Mesa/Phoenix Metro (MFMD) — sub-hour timestamps, but medical complaints are scrubbed/aggregated to `Medical Incident` or `ALS`/`BLS`.
* **Excluded / Unsuitable:** San Diego (`data.sandiego.gov` endpoints returned HTTP 404), bonus Socrata portals scanned (Kansas City, Dallas, Montgomery County, Austin), NEMSIS Public-Release Research Dataset, and other major U.S. cities with HIPAA scrubbing or aggregate-only releases.

---

## 2. Master Audit Comparison Table

| City | Agency | Platform & Dataset ID / Endpoint | Local / Regional Big-4 Franchises | Verified Date Span | Verified Row Count | Timestamp Precision | Cardiac / Arrest / Stroke Granularity | Location Granularity | Cohort Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **New York City, NY** | FDNY | Socrata `data.cityofnewyork.us` (`76xm-jjuj`) | Yankees, Mets, Giants, Jets, Knicks, Nets, Rangers, Islanders (8) | `2005-01-01T00:00:24` to `2026-09-30T23:59:50` | 30,389,767 | Second-level (`incident_datetime`) | **Full** (`CARD`, `CARDBR`, `ARREST`, `CVA`, `CVAC` in initial & final) | Borough, ZIP code, dispatch area, precinct | **Primary Pooled** |
| **Cincinnati, OH** | CFD | Socrata `data.cincinnati-oh.gov` (`vnsz-a3wp`) | Bengals (NFL), Reds (MLB) (2) | `2015-01-01T00:02:52` to `2026-12-13T23:55:06` | 1,075,324 | Second-level (`create_time_incident`) | **Full** (ProQA/MPDS `CHEST PAIN`, `HEART PROBLEM`, `ARREST`, `STROKE (CVA)`) | Block address, lat/lon, neighborhood, beat | **Primary Pooled** |
| **Minneapolis, MN** | MPD / MFD | ArcGIS `FeatureServer/0` (`Incidents_Reported_911`) | Vikings, Twins, Timberwolves, Wild (4) | `2020-12-18T00:02:23Z` to `2026-12-18T05:14:39Z` | 1,178,800 total (238,588 `FIRE`) | Second-level (`Response_Date`) | **Partial** (`Heart (FE)`, `Stroke (FE)`; no standalone arrest code) | Lat/lon (street/block), ward, neighborhood | **Primary Pooled** *(Cardiac, Stroke & Trauma/Intox only; Fire co-response caveat)* |
| **Milwaukee, WI** | MFD | CKAN `data.milwaukee.gov` (`calls-for-service`) | Bucks (NBA), Brewers (MLB); primary Packers TV market (2+1) | `2015-01-01` to `2023-12-31` *(historical CSVs)* | ~89,981–127,850/yr *(dedup needed for 2021–2023)* | **Date-only** (`Incident_Date`) | **Full MPDS** (Chest Pain 10, Heart 19, Resp Arrest 9E01, DOA 32D01, Stroke 28C) | ZIP code, Aldermanic district | **Secondary Daily** *(Daily/Next-Day Sensitivity)* |
| **San Francisco, CA** | SFFD | Socrata `data.sfgov.org` (`nuek-vuh3`) | 49ers (NFL), Giants (MLB), Warriors (NBA) (3) | `2000-04-12T21:00:29` to `2026-12-18T03:20:27` | 7,534,438 | Second-level (`received_dttm`) | **Coarse** (`Medical Incident` only; `final_priority`, `als_unit`) | Block address, ZIP code, neighborhood | **Tertiary Volume** *(Deferral / ALS Sensitivity)* |
| **Seattle, WA** | SFD | Socrata `data.seattle.gov` (`kzjm-xkqj`) | Seahawks (NFL), Mariners (MLB), Kraken (NHL) (3) | `2003-11-07T09:30:48` to `2026-12-18T07:31:00` | 2,236,286 | Second-level (`datetime`) | **Coarse** (`Medic Response` [ALS] vs. `Aid Response` [BLS]) | Block address, lat/lon | **Tertiary Volume** *(Deferral / ALS Sensitivity)* |
| **Mesa, AZ** *(Phoenix Metro)* | MFMD | Socrata `citydata.mesaaz.gov` (`3wic-ufd2` / `4f24-hh76`) | Cardinals (NFL), Diamondbacks (MLB), Suns (NBA) (3) | `2018-01-01T00:11:53` to `2026-12-17T02:19:59` | 620,639 | Second-level (`arrive_datetime`, `call_received_datetime`) | **Scrubbed** (`reason_code_listing_from_cad` is NULL for all 524,126 Medical rows; `Medical - ALS`/`BLS`/`Complex` only) | Street name/type, lat/lon | **Tertiary Volume** *(Reclassified from Tier-1)* |
| **San Diego, CA** | SDFD | `data.sandiego.gov` | Padres (MLB), Chargers (NFL through 2016) | Unverified (HTTP 404 on `/datasets/fire-calls-for-service/` & `/data.json`) | N/A | N/A | N/A | N/A | **Excluded** *(Dead/moved endpoints)* |

---

## 3. Per-City Technical Profiles & Data-Hygiene Findings

### 3.1 New York City, NY — FDNY EMS Incident Dispatch Data (`76xm-jjuj`)
* **Endpoint:** `https://data.cityofnewyork.us/resource/76xm-jjuj.json` (metadata: `/api/views/76xm-jjuj.json`, last updated `2026-10-07T14:42:18Z`).
* **Attachments:** `EMS_incident_dispatch_data_description.xlsx` (`assetId: 1f3c87df-ffa3-4bda-a63c-45aeac003a26`).
* **Schema Highlights:** 31 columns including `incident_id`, `incident_datetime`, `initial_call_type`, `initial_severity_level_code`, `final_call_type`, `final_severity_level_code`, `first_assignment_datetime`, `first_on_scene_datetime`, `first_to_hosp_datetime`, `first_hosp_arrival_datetime`, `incident_close_datetime`, `incident_disposition_code`, `borough`, `zipcode`, `special_event_indicator`, `standby_indicator`, `transfer_indicator`.
* **Annual Volume (2005–2026):** Steady growth from 1,140,849 (2005) to 1,533,251 (2019), a COVID-19 dip in 2020 (1,412,701), and rebound to 1,583,531 (2022), 1,617,839 (2023), 1,630,447 (2024), 1,612,273 (2025), and 1,204,552 partial-year (through `2026-09-30`).
* **2024 Call-Type Granularity:** 122 distinct `initial_call_type` codes and 136 distinct `final_call_type` codes. Key 2024 counts (`initial` / `final`): `CARDBR` (110,390 / 111,113), `CARD` (83,940 / 87,346), `ARREST` (22,634 / 26,606), `CVAC` (19,870 / 18,137), `CVA` (3,952 / 3,201), `SICK` (182,870 / 202,849), `INJURY` (196,368 / 186,413), `DRUG` (86,523 / 100,171), `MVAINJ` (44,579 / 43,026).
* **Data-Hygiene Note:** Exclude `transfer_indicator = 'Y'` and `standby_indicator = 'Y'` (or stadium standby codes `STNDBY` / `STNDBM` / `SPEVNT` / `T-*` interfacility transfer prefixes) in primary analyses to isolate unscheduled 911 activations. Note that the unique ID column is `incident_id` (not `cad_incident_id`).

### 3.2 Cincinnati, OH — CFD Fire & EMS Incidents (`vnsz-a3wp`)
* **Endpoint:** `https://data.cincinnati-oh.gov/resource/vnsz-a3wp.json` (last updated `2026-12-14T15:37:36Z`).
* **Attachments:** `Cincinnati Fire Incidents (CAD) Data Dictionary.pdf`, `Fire Disposition Codes.pdf`, `CFD Data Visualization Exclusions.pdf`, `Unify Mapping - Open Data Portal.xlsx`.
* **Schema Highlights:** 17 columns including `event_number`, `create_time_incident`, `dispatch_time_primary_unit`, `arrival_time_primary_unit`, `closed_time_incident`, `cfd_incident_type` (`ALS` 301,397; `BLS` 260,382; `FIRE` 117,060; `OTHE` 46,928; `NULL` 347,195), `cfd_incident_type_group` (145 distinct values), `incident_type_id`, `incident_type_desc`, `disposition_text`, `latitude_x`, `longitude_x`, `neighborhood`.
* **Data-Hygiene Findings (Critical):**
  1. **Formatting drift in `cfd_incident_type_group`:** Spacing variants exist across years and must be pooled: e.g., `CHEST PAIN / CHEST DISCOMFORT (NON-TRAUMATIC)` (33,933) + `CHEST PAIN/CHEST DISCOMFORT (NON-TRAUMATIC)` (1,396), and `CARDIAC OR RESPIRATORY ARREST / DEATH` (5,181) + `CARDIAC OR RESPIRATORY ARREST/DEATH` (8).
  2. **Schema migration (`NULL` group field):** 316,794 rows have `cfd_incident_type_group IS NULL` while carrying ProQA strings in `incident_type_id` (e.g., `CHESTPN - 10D4 CLAMMY`, `ARREST - 9E1 NOT BREATHING`, `SICK - 26A1`) or `incident_type_desc`. Full ingestion must parse both `cfd_incident_type_group` and `incident_type_id` / `incident_type_desc` using CFD's `Unify Mapping - Open Data Portal.xlsx` so post-migration years are not dropped.

### 3.3 Minneapolis, MN — Incidents Reported 911 (`Incidents_Reported_911/FeatureServer/0`)
* **Endpoint:** `https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/Incidents_Reported_911/FeatureServer/0` (`maxRecordCount: 16,000`).
* **Schema Highlights:** 21 fields including `Master_Incident_Number`, `Agency_Type`, `is_911_Call`, `Is_City_Call`, `Initial_Problem`, `Problem__Final_`, `Initial_Priority`, `Final_Priority`, `Response_Date` (UTC epoch ms), `Call_Disposition`, `Latitude`, `Longitude`, `Ward__GIS_`, `Neighborhood__GIS_`.
* **Verified Counts (`Problem__Final_`):** `Heart (FE)` (26,159), `Stroke (FE)` (4,170), `Shortness of Breath (FE)` (45,101), `Unconscious (FE)` (22,603), `Personal Injury Accident (FE)` (9,029) & `(PFE)` (8,148), `Assault in Progress (P)` (18,331), `Drunk/Intoxicated Person (P)` (2,844).
* **Data-Hygiene Findings (Critical):**
  1. **Fire Co-Response Scope & Agency Consistency:** `Agency_Type` breaks down as `POLICE` (925,700), `FIRE` (238,588), and `BCR` (30,112) — there is no standalone `EMS` agency because Hennepin Healthcare EMS operates ambulance transport separately. Minneapolis Fire responds as `(FE)` first responders to Priority/ALS-tier medical calls (`Heart (FE)`, `Stroke (FE)`), omitting BLS-only ambulance calls and lacking a dedicated adult cardiac-arrest code separate from `Heart (FE)` / `Unconscious (FE)`. To maintain denominator consistency across outcomes, all Minneapolis endpoints—including `trauma_intox_control`—are restricted strictly to `Agency_Type = 'FIRE'` (excluding `POLICE`-only calls).
  2. **Rolling 6-Year Window & Local-Time Epoch Encoding:** Data start `2020-12-18` (6-year rolling window relative to `2026-12-18`). Circadian verification of `Response_Date` confirmed ArcGIS stores local `America/Chicago` wall-clock timestamps encoded as UTC epoch milliseconds (peaking at 16:00–18:00 and troughing at 04:00–06:00 when read without timezone shift); timestamps are therefore parsed directly as local Minneapolis wall-clock time rather than shifted `-6h`/`-5h`.

### 3.4 Milwaukee, WI — MFD EMS Calls For Service (`calls-for-service`)
* **Endpoint:** CKAN portal `https://data.milwaukee.gov/api/3/action/package_show?id=calls-for-service`.
* **Schema Highlights:** Historical annual CSVs (2015–2023) with `Original_Call_for_Service_Type`, `Final_Call_for_Service_Type`, `Incident_Date`, `ZIP_Code`, `Aldermanic_District`. Uses text-label call types in `2015–2019` (e.g., `Chest Pain (Non-Traumatic)`, `Sick Person (Specific Diagnosis)`, `Traffic/Transportation Accidents`) and numbered MPDS 10/19/28/9/32 codes in `2020–2023` (e.g., `Chest Pain age over 35 (10C04)`, `Respiratory Arrest (9E01)`, `Possible DOA (32D01)`, `Stroke under 3 hours...` 28C*).
* **Data-Hygiene Findings (Critical):**
  1. **Date-only resolution:** `Incident_Date` contains calendar dates without hour/minute timestamps (e.g., `2023-01-01`), restricting Milwaukee to daily / next-day models.
  2. **Overlapping Resource Uploads (2021–2023) & Portal Tail Truncation:** Raw `2021` (`78,259` 2021 rows + `14,658` 2023 rows) and `2022` (`88,657` 2022 rows + `14,658` 2023 rows) files contained leaked 2023 rows, resolved by authoritative single-year slicing. Additionally, `2018` ends `2018-12-30` and `2019` ends `2019-12-19`; those 13 truncated tail dates are masked (`is_valid_day = 0`, blank outcomes).
  3. **Column/Coding Harmonization:** `2015–2019` uses space-delimited headers (`Incident Date`), `2020` uses `Final_Call_For_Service_Type` (capital `For`), and scheduled/non-911 entries (`Private Ambulance`, `Community Paramedic`) are excluded. To prevent a Protocol 32 coding discontinuity (`Possible DOA (32D01)` introduced in 2020), `cardiac_arrest` is restricted strictly to MPDS Protocol 9 (`9B/9D/9E`, `Respiratory Arrest`, `Cardiac or Respiratory Arrest`), while `low_acuity_control` and `trauma_intox_control` match both `2015–2019` text labels and `2020–2023` MPDS codes.
  4. **Current Table Empty:** `EMS Calls For Service Detail (Current)` (`mfdopendataems`) currently contains `0` rows.

### 3.5 Tier-2 Benchmarks (San Francisco, Seattle, Mesa) & Excluded Bonus Scan
* **San Francisco (`nuek-vuh3`):** 7,534,438 rows (`2000-04-12` to `2026-12-18`), second-level `received_dttm`, `final_priority`, `als_unit`, `call_type_group`. Collapses clinical complaints into `Medical Incident` (4,983,210) and `Traffic Collision` (295,512).
* **Seattle (`kzjm-xkqj`):** 2,236,286 rows (`2003-11-07` to `2026-12-18`), second-level `datetime`. Distinguishes `Aid Response` (1,087,597), `Medic Response` (351,888 + rule variants), `MVI - Motor Vehicle Incident` (30,586) / `Motor Vehicle Accident` (28,959), and `Low Acuity Response` (24,580), without cardiac/stroke tags.
* **Mesa (`3wic-ufd2` / `4f24-hh76`):** 620,639 rows (`2018-01-01` to `2026-12-17`). Live audit proved `reason_code_listing_from_cad` is `NULL` for all 524,126 Medical rows; `reason_subcategory` separates `Medical - ALS` (231,858), `Medical - BLS` (173,381), and `Medical - Complex` (149,935), with `MVA` (32,979) in `reason_category`. Reclassified to Tier-2.
* **Bonus Socrata Scan:** `data.kcmo.org`, `data.montgomerycountymd.gov`, and `data.austintexas.gov` returned zero matching granular EMS CAD datasets; `dallasopendata.com` returned HTTP 404 on the Socrata catalog endpoint.

---

## 4. Cross-City Harmonized Outcome Codebook

All primary analyses map native CAD fields into six standardized endpoints (`INITIAL` dispatch used where available; `FINAL` tested in sensitivity models):

| Standardized Outcome | NYC (`initial_call_type` / `final_call_type`, excluding `T-*` transfers) | Cincinnati (`cfd_incident_type_group` + mapped `incident_type_id`/`desc` prefix) | Minneapolis (`Agency_Type = 'FIRE'` only: `Initial_Problem` / `Problem__Final_`) | Milwaukee (`Final_Call_for_Service_Type` — Daily Cohort, excl. Private Amb / Comm Paramedic) |
| :--- | :--- | :--- | :--- | :--- |
| **`cardiac_chest_pain`** *(Suspected ACS / Cardiac)* | `CARD`, `CARDBR`, `CARDFC`, `CDBRFC`, `CARDRF`, `CARDFT` | `CHEST PAIN / CHEST DISCOMFORT (NON-TRAUMATIC)`, `CHEST PAIN/CHEST DISCOMFORT (NON-TRAUMATIC)`, `HEART PROBLEM / A.I.C.D`, `CHESTPN - 10*`, `HEARTPRB`, `10*`, `19*` | `Heart (FE)` | `Chest Pain*`, `Heart Problem*`, `Abnormal Heart Rate`, MPDS `10*` & `19*` |
| **`cardiac_arrest`** *(Suspected OHCA / Arrest)* | `ARREST`, `ARREFC`, `DOA`, `DDOA` | `CARDIAC OR RESPIRATORY ARREST / DEATH`, `CARDIAC OR RESPIRATORY ARREST/DEATH`, `ARREST - 9*` | *Excluded from standalone arrest model* *(no dedicated adult OHCA code)* | Strictly MPDS Protocol 9: `Respiratory Arrest`, `Cardiac or Respiratory Arrest`, `Cardiac Arrest`, `(9B`/`9D`/`9E` *(excludes `32D01 Possible DOA`)* |
| **`stroke_cva`** *(Suspected Stroke / TIA)* | `CVAC`, `CVA`, `CVACFC`, `CVAFC`, `CVACRF`, `CVARF`, `CVACFT` | `STROKE (CVA) / TRANSIENT ISCHEMIC ATTACK (TIA)`, `STROKE - 28*` | `Stroke (FE)` | `Stroke*`, MPDS `28A*` / `28C*` (`Stroke under/over 3 hours...`, `Possible stroke`) |
| **`trauma_intox_control`** *(Positive Behavioral Control)* | `INJURY`, `INJMAJ`, `INJMIN`, `MVAINJ`, `MVA`, `PEDSTR`, `TRAUMA`, `STAB`, `SHOT`, `DRUG`, `DRUGFC` | `ACCIDENT WITH INJURY`, `ASSAULT WITH INJURY`, `DOMESTIC VIOLENCE WITH INJURY`, `TRAUMATIC INJURIES (SPECIFIC)`, `TRAFFIC COLLISION/TRANSPORT INCIDENT`, `STAB / GUNSHOT / PENETRATING TRAUMA`, `ACCI`/`ASSLTI`/`OD`/`SHOOT` | `Personal Injury Accident` (`(FE)`/`(PFE)`), `PI Accident`, `Poss Personal Injury Acc`, `Assault`, `Drunk/Intoxicated`, `Injuries from a Fight` *(`FIRE` only)* | `Traffic/Transportation*`, `Accident*`, `M.V.A.*`, `Assault*`, `Overdose*`, `Narcotic/Opioid*`, `Shooting`, `Stabbing`, MPDS `29*`, `4*`, `23*`, `27*` |
| **`low_acuity_control`** *(Care-Deferral Control)* | `SICK`, `SICKFC`, `SICMIN`, `ABDPN`, `ABDPFC`, `HYPTN` | `SICK PERSON`, `SICK - 26A*`, `ABDOMINAL PAIN / PROBLEMS`, `NON-TRAUMATIC BACK PAIN`, `SICK`/`ABDOM`/`BACKPN`/`HEADACHE` | *Excluded* *(Fire co-response omits BLS-only low-acuity calls)* | `Sick Person*`, `Sick`, `Abdominal Pain`, `Back Pain`, MPDS `26A*`, `5A0*`, `1A0*` |
| **`all_ems`** *(Total 911 EMS)* | All non-standby, non-transfer 911 EMS dispatches | All `ALS` + `BLS` + `MEDI` + medical/injury CAD runs | All `Agency_Type = 'FIRE'` medical/accident `(FE)`/`(PFE)`/`(E)` runs | All non-alarm, non-administrative, non-Private-Ambulance MFD EMS runs |

---

## 5. Excluded National & Municipal Databases (Summary)

* **NEMSIS Public-Release Research Dataset:** Although NEMSIS contains national clinician-recorded ePCR primary impressions (STEMI, cardiac arrest, stroke), the public-release dataset strips state, county, and ZIP identifiers and masks exact calendar dates under HIPAA and state data-use agreements—preventing linkage to specific sports teams or game timestamps.
* **Other Major U.S. Cities (Boston, Los Angeles, Chicago, Philadelphia, Baltimore, Pittsburgh/Allegheny County, Detroit, New Orleans, Denver, Washington DC):** Public open-data releases either scrub medical complaints to generic categories under HIPAA, publish aggregate daily/quarterly summaries (e.g., Boston daily agency totals; Allegheny County quarterly census-tract bins), or expose police-only CAD logs without EMS dispatch codes.

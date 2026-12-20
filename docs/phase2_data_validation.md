# Phase 2 Data Ingestion, Linkage, and Validation Report

*Generated from live municipal EMS, Big-4 schedule, Open-Meteo weather, and federal holiday ingestion pipelines ([`scripts/fetch_schedules.py`](../scripts/fetch_schedules.py), [`scripts/fetch_ems.py`](../scripts/fetch_ems.py), [`scripts/build_panel.py`](../scripts/build_panel.py), [`scripts/validate_phase2.py`](../scripts/validate_phase2.py), [`scripts/probe_nyc_coding.py`](../scripts/probe_nyc_coding.py)). Verification outputs are stored in [`data/processed/ems_ingestion_qc.json`](../data/processed/ems_ingestion_qc.json), [`data/processed/nyc_coding_probe.json`](../data/processed/nyc_coding_probe.json), and [`data/processed/phase2_validation_summary.json`](../data/processed/phase2_validation_summary.json).*

---

## 1. Ingestion Completeness & Cohort Totals

Across all four cohort cities, Phase 2 assembled **18,461,317** harmonized 911 EMS activations, **15,837** game-team exposure rows (`2015–2025`), **4,018** daily weather observations per city (`0` missing `temp_mean_c` and `0` missing `temp_lag0_3_c` values), and **139** U.S. federal holiday dates (`us_holidays.csv`). Panel structural checks confirmed:
* **0 duplicate keys** (`(city, local_hour)` in [`data/processed/panel_hourly.csv.gz`](../data/processed/panel_hourly.csv.gz); `(city, date)` in [`data/processed/panel_daily.csv`](../data/processed/panel_daily.csv)).
* **0 nonexistent Spring-Forward `02:00:00` rows** (omitted via UTC-to-local DST grid; Fall-Back `01:00:00` hours properly carry `exposure_hours = 2.0`: `11` rows in NYC, `11` in Cincinnati, `5` in Minneapolis).
* **0 simultaneous `win_only_post_0_4h == 1 & loss_only_post_0_4h == 1` collisions.**
* **13 portal-truncated Milwaukee tail days** (`2018-12-31`, `2019-12-20`–`2019-12-31`) cleanly masked with `is_valid_day = 0` and blank outcomes.

### 1.1 Outcome Totals by City (All-City vs. Stadium-Excluded Sensitivity Scope)

| City | Time Span | Grid Size | `all_ems` | `cardiac_chest_pain` | `cardiac_arrest` | `stroke_cva` | `trauma_intox_control` | `low_acuity_control` | Stadium Share (`all_ems`) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **New York City, NY** *(FDNY `76xm-jjuj`, Initial)* | `2015-01-01` – `2025-12-31` | 96,421 hrs (4,018 days) | 16,690,785 | 1,482,324 | 229,362 | 249,315 | 4,584,229 | 3,097,331 | 3.92% *(654,288 calls in stadium ZIPs)* |
| **NYC** *(Stadium-Excluded)* | `2015-01-01` – `2025-12-31` | 96,421 hrs | 16,036,497 | 1,428,435 | 222,062 | 242,038 | 4,395,608 | 2,977,326 | — |
| **Cincinnati, OH** *(CFD `vnsz-a3wp`)* | `2015-01-01` – `2025-12-31` | 96,421 hrs (4,018 days) | 748,291 | 55,374 | 7,984 | 10,487 | 111,023 | 128,324 | 5.49% *(41,089 calls $\le 1\text{ km}$ / Downtown)* |
| **Cincinnati** *(Stadium-Excluded)* | `2015-01-01` – `2025-12-31` | 96,421 hrs | 707,202 | 52,599 | 7,699 | 10,210 | 104,682 | 122,268 | — |
| **Minneapolis, MN** *(911/Fire `FeatureServer/0`, `FIRE` only, Initial)* | `2021-01-01` – `2025-12-31` | 43,819 hrs (1,826 days) | 162,840 | 29,930 | *NA* | 4,811 | 14,214 | *NA* | 17.46% *(28,431 calls $\le 1\text{ km}$)* |
| **Minneapolis** *(Stadium-Excluded)* | `2021-01-01` – `2025-12-31` | 43,819 hrs | 134,409 | 24,970 | *NA* | 4,183 | 12,207 | *NA* | — |
| **Milwaukee, WI** *(MFD `calls-for-service`, Final MPDS)* | `2015-01-01` – `2023-12-31` | 3,274 valid days / 3,287 total | 859,401 | 62,263 | 10,619 | 8,422 | 105,722 | 155,534 | 2.11% *(18,174 calls in stadium ZIPs)* |
| **Milwaukee** *(Stadium-Excluded)* | `2015-01-01` – `2023-12-31` | 3,274 valid days | 841,227 | 60,709 | 10,374 | 8,258 | 103,590 | 152,616 | — |

---

## 2. Circadian Alignment, Continuity & Stratum Identifiability Checks

### 2.1 Verified Local Circadian Profiles (`panel_hourly.csv.gz`)
All three hourly cities exhibit physiologically and operationally realistic afternoon peaks and early-morning troughs, confirming exact local timezone alignment:
* **NYC (`America/New_York`):** Peak at **15:00** (`222.04` calls/hr); trough at **05:00** (`86.54` calls/hr); only `3` zero-call hours across 96,421 hours.
* **Cincinnati (`America/New_York`):** Peak at **15:00** (`10.20` calls/hr); trough at **05:00** (`3.85` calls/hr); `508` zero-call hours across 96,421 hours.
* **Minneapolis (`America/Chicago`):** Peak at **17:00** (`4.65` calls/hr); trough at **05:00** (`2.09` calls/hr); `1,870` zero-call hours across 43,819 hours (reflecting ArcGIS encoding local wall-clock time directly inside UTC epoch ms).

### 2.2 Stratum Identifiability (`city × year × month × dow × hour`)
Because conditional fixed-effects/quasi-Poisson models derive identification strictly from strata containing both exposed and unexposed hours (`0 < exposed < total_hours_in_stratum`):

| City | Total Strata | `any_in_game` Informative Strata | `nfl_in_game` Informative Strata | `playoff_in_game` Informative Strata |
| :--- | ---: | ---: | ---: | ---: |
| **NYC** | 22,176 | 5,379 (24.3%) *(1,562 all-exposed)* | 532 (2.4%) *(89 all-exposed)* | 724 (3.3%) *(5 all-exposed)* |
| **Cincinnati** | 22,176 | 3,137 (14.1%) *(368 all-exposed)* | 417 (1.9%) *(19 all-exposed)* | 46 (0.2%) *(0 all-exposed)* |
| **Minneapolis** | 10,080 | 2,499 (24.8%) *(259 all-exposed)* | 230 (2.3%) *(2 all-exposed)* | 190 (1.9%) *(0 all-exposed)* |

---

## 3. Data-Hygiene Issues Discovered and Resolved

1. **Minneapolis Local-Time Epoch Encoding & Fire-Only Agency Consistency:**
   * *Issue:* Initial audit revealed Minneapolis ArcGIS `Response_Date` encoded local Central time in UTC epoch ms (converting to `America/Chicago` shifted the circadian peak to 11:00 and trough to 23:00), and `trauma_intox_control` inadvertently included `39,401` `POLICE`-only calls.
   * *Resolution:* Parsed `Response_Date` directly as local Minneapolis wall-clock time (restoring the **17:00 peak / 05:00 trough**) and restricted `classify_minneapolis_problem()` strictly to `Agency_Type == 'FIRE'`, stabilizing `trauma_intox_control` (`14,214` total, `2,619–3,105`/yr across `2021–2025`).
2. **NYC FDNY Protocol Shifts & `*FC`/`*RF` COVID-Era Suffix Codes (`nyc_coding_probe.json`):**
   * *Issue:* Live probing of `2015`, `2018`, `2023`, and `2024` showed (a) `CARDBR` ("Cardiac / Breathing") did not exist in `2015–2016` and was introduced in `2017` (splitting calls from `DIFFBR`, increasing NYC `cardiac_chest_pain` from `44,667` [2016] to `96,086` [2017] and `125,351` [2018]), and (b) `2018–2023` featured fever/cough screening suffixes (`CDBRFC` `27,198` in 2023; `SICKFC` `11,437`; `ABDPFC` `5,530`; `CARDFC` `3,711`; `CVAFC` `238`).
   * *Resolution:* Added `*FC`/`*RF`/`*FT` variants to `NYC_OUTCOME_CODES` and re-fetched `2018–2023`, recovering `142,616` cardiac/chest pain calls and `102,878` low-acuity calls (`cardiac_chest_pain` rose from `147,826` to `175,114` in 2023). Added a pre-specified `2018–2025` stable-coding sensitivity check in [`docs/study_protocol.md`](study_protocol.md).
3. **Milwaukee MPDS Harmonization, Leaked 2023 Rows & Truncated Tail Dates:**
   * *Issue:* Raw `2021` (`78,259` 2021 + `14,658` 2023 rows) and `2022` (`88,657` 2022 + `14,658` 2023 rows) CKAN files contained leaked 2023 rows; `2020` used `Final_Call_For_Service_Type`; `Private Ambulance` / `Community Paramedic` skewed `all_ems`; `Possible DOA (32D01)` caused a 6× `cardiac_arrest` jump in 2020–2023; `2015–2019` text labels lacked `low_acuity_control` matches; and `2018-12-31` / `2019-12-20..31` were missing from portal CSVs.
   * *Resolution:* Authoritative single-year slicing, case-insensitive header normalization, exclusion of `Private Ambulance` / `Community Paramedic`, restricting `cardiac_arrest` strictly to MPDS Protocol 9 (`1,134–1,353`/yr across `2016–2023`), text-label + MPDS matching for `low_acuity_control` (`12,860–22,536`/yr across all 9 years) and `trauma_intox_control`, and masking the 13 truncated tail dates (`is_valid_day = 0`).
4. **Cincinnati Post-2023 CAD Migration (`cfd_incident_type_group` NULLs):**
   * Recovered `163,194` medical rows (`25,847` in 2023; `68,184` in 2024; `68,601` in 2025) via `=`-stripping and `incident_type_id`/`incident_type_desc` prefix mapping, leaving only `6,359` (`0.65%` of `979,415` raw rows) unmapped.

---

## 4. Schedule & Exposure Linkage Summary (`2015–2025`)

From [`data/raw/schedules/games_all.csv`](../data/raw/schedules/games_all.csv) (`15,837` total game-team rows):

| City / Market | League | Total Games | Regular | Playoff | Super Bowl | Home | Away | Won | Lost | Close | Overtime / Extra Inn. |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **New York City** *(8 teams)* | MLB (NYY, NYM) | 3,337 | 3,243 | 94 | 0 | 1,662 | 1,675 | 1,798 | 1,539 | 1,565 | 281 |
| **New York City** | NHL (NYR, NYI) | 1,896 | 1,736 | 160 | 0 | 943 | 953 | 982 | 914 | 836 | 425 |
| **New York City** | NBA (NYK, BKN) | 1,839 | 1,757 | 82 | 0 | 923 | 916 | 800 | 1,039 | 532 | 105 |
| **New York City** | NFL (NYG, NYJ) | 363 | 360 | 3 | 0 | 180 | 183 | 120 | 242 | 195 | 20 |
| **Cincinnati** *(2 teams)* | MLB (CIN) | 1,649 | 1,645 | 4 | 0 | 822 | 827 | 743 | 906 | 765 | 142 |
| **Cincinnati** | NFL (CIN) | 188 | 179 | 9 | 1 | 93 | 95 | 88 | 98 | 98 | 15 |
| **Minneapolis** *(4 teams)* | MLB (MIN) | 1,650 | 1,638 | 12 | 0 | 826 | 824 | 815 | 835 | 754 | 146 |
| **Minneapolis** | NBA (MIN) | 925 | 878 | 47 | 0 | 463 | 462 | 432 | 493 | 283 | 60 |
| **Minneapolis** | NHL (MIN) | 924 | 869 | 55 | 0 | 464 | 460 | 493 | 431 | 396 | 198 |
| **Minneapolis** | NFL (MIN) | 187 | 180 | 7 | 0 | 92 | 95 | 109 | 77 | 103 | 12 |
| **Milwaukee** *(2+1 teams)* | MLB (MIL) | 1,693 | 1,662 | 31 | 0 | 854 | 839 | 905 | 788 | 828 | 151 |
| **Milwaukee** | NBA (MIL) | 980 | 885 | 95 | 0 | 494 | 486 | 575 | 405 | 237 | 52 |
| **Milwaukee** | NFL (GB) | 195 | 180 | 15 | 0 | 96 | 99 | 116 | 77 | 106 | 13 |
| **National Broadcast** | NFL Super Bowl | 11 | 0 | 11 | 11 | 0 | 11 | 5 | 6 | 6 | 2 |

---

## 5. Unadjusted Descriptive Rate Ratios (Pre-Modeling Sanity Check Only)

> [!IMPORTANT]
> Crude unadjusted ratios compare raw mean hourly/daily counts without matching on **hour-of-day, day-of-week, month, year, lagged weather, or COVID-19 era**. Because evening games cluster during high-volume hours (`19:00–22:00`), `post_0_4h` falls overnight (`22:00–03:00`), and non-game days in 8-team NYC (`513` of `4,018` days) disproportionately fell during the Spring 2020 COVID-19 sports pause, adjusted conditional quasi-Poisson case-crossover modeling (Phase 3) is required before causal/associational interpretation.

### 5.1 Hourly Panel: Crude Unadjusted Rate Ratios (Mutually Exclusive `window_state` & `sb_national_in_game`)

| City | Window (`exposure_hours`) | `cardiac_chest_pain` | `cardiac_arrest` | `stroke_cva` | `trauma_intox_control` | `low_acuity_control` | `all_ems` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **NYC** | `in_game` (17,383.0) | 1.0870 | 1.0336 | 1.0005 | 1.3782 | 1.0588 | 1.2087 |
| **NYC** | `post_0_4h` (15,155.0) | 0.8494 | 0.6865 | 0.5848 | 1.0427 | 0.8442 | 0.9116 |
| **NYC** | `next_4_24h` (76,335.0) | 1.0126 | 0.9765 | 0.9848 | 1.1200 | 1.0209 | 1.0565 |
| **NYC** | `sb_national_in_game` (55.0) | 1.0020 | 0.8377 | 0.9119 | 1.2040 | 0.9846 | 1.0906 |
| **Cincinnati** | `in_game` (7,298.0) | 1.1137 | 1.1860 | 1.1135 | 1.4825 | 1.1461 | 1.2784 |
| **Cincinnati** | `post_0_4h` (7,207.0) | 0.9704 | 0.8739 | 0.7129 | 1.2078 | 0.9252 | 1.0386 |
| **Cincinnati** | `next_4_24h` (36,919.0) | 1.0203 | 1.0485 | 1.0366 | 1.1511 | 1.0499 | 1.0872 |
| **Cincinnati** | `sb_national_in_game` (55.0) | 1.1540 | 2.0090 | 1.0062 | 1.1211 | 1.0284 | 1.1023 |
| **Minneapolis** | `in_game` (5,749.0) | 1.1255 | *NA* | 1.1610 | 1.4990 | *NA* | 1.2519 |
| **Minneapolis** | `post_0_4h` (5,915.0) | 1.0215 | *NA* | 0.7455 | 1.1704 | *NA* | 1.0943 |
| **Minneapolis** | `next_4_24h` (29,876.0) | 1.0229 | *NA* | 1.0696 | 1.1298 | *NA* | 1.0536 |
| **Minneapolis** | `sb_national_in_game` (25.0) | 1.0246 | *NA* | 1.1047 | 0.5580 | *NA* | 1.0991 |

### 5.2 Daily Panel: Crude Unadjusted Rate Ratios (`game_day`, `next_day`, `sb_national_day`)

| City | Window (`n` valid days) | `cardiac_chest_pain` | `cardiac_arrest` | `stroke_cva` | `trauma_intox_control` | `low_acuity_control` | `all_ems` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **NYC** | `game_day` (3,505) | 0.8913 | 0.7702 | 0.9731 | 1.1777 | 1.0677 | 1.0531 |
| **NYC** | `next_day` (3,504) | 0.8932 | 0.7722 | 0.9755 | 1.1776 | 1.0696 | 1.0541 |
| **NYC** | `sb_national_day` (11) | 0.7856 | 0.7349 | 0.8467 | 1.0532 | 1.0234 | 0.9523 |
| **Cincinnati** | `game_day` (1,800) | 1.0053 | 1.0129 | 0.9921 | 1.1950 | 1.0384 | 1.0967 |
| **Cincinnati** | `next_day` (1,800) | 1.0169 | 1.0104 | 0.9898 | 1.1868 | 1.0479 | 1.0968 |
| **Cincinnati** | `sb_national_day` (11) | 0.9445 | 1.1047 | 0.9025 | 0.9629 | 0.9191 | 0.9295 |
| **Minneapolis** | `game_day` (1,425) | 0.9802 | *NA* | 1.0546 | 0.9166 | *NA* | 0.9993 |
| **Minneapolis** | `next_day` (1,424) | 0.9818 | *NA* | 1.0780 | 0.9226 | *NA* | 0.9995 |
| **Minneapolis** | `sb_national_day` (5) | 0.8661 | *NA* | 0.7258 | 0.6552 | *NA* | 0.8514 |
| **Milwaukee** | `game_day` (2,109) | 1.0220 | 0.9252 | 0.9330 | 1.0178 | 1.0950 | 1.0804 |
| **Milwaukee** | `next_day` (2,106) | 1.0219 | 0.9502 | 0.9346 | 1.0073 | 1.0951 | 1.0778 |
| **Milwaukee** | `sb_national_day` (9) | 1.0333 | 0.9747 | 0.7327 | 0.7343 | 0.9523 | 0.9920 |

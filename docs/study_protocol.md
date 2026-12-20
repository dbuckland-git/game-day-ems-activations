# Study Protocol: Professional Sporting Events and Prehospital Cardiac, Stroke, and Acute EMS Activations Across U.S. Cities

**Working Title:** *Acute Cardiovascular, Cerebrovascular, and Behavioral Emergency Medical Services Activations During Major U.S. Professional Sporting Events: A Multi-City Time-Stratified Case-Crossover Analysis*

---

## 1. Target Journal Fit & Regulatory Status

* **Target Publication Format:**
  * **Primary Target:** *JACEP Open* — **Brief Research Report** (concise structured abstract $\le 250$ words with *Objectives, Methods, Results, Conclusion*; strict cap of **1–2 display items** [Table 1 + Figure 1]; directly extends Antkowiak et al., *JACEP Open* 2021 from single-region tertiary ED volume to multi-city complaint-specific prehospital EMS activations).
  * **Secondary Target:** *Prehospital Emergency Care* — **Brief / Preliminary Report** (structured abstract; **STROBE** observational checklist compliance; explicit focus on prehospital dispatch reliability and operational EMS demand).
* **Ethics / IRB Status:** All datasets are publicly released, de-identified municipal Computer-Aided Dispatch (CAD) open-data archives containing no protected health information or personal identifiers. The study meets criteria for **non-human subjects / IRB-exempt** secondary research.

---

## 2. Study Objectives & Competing Hypotheses

1. **Primary Objective:** Quantify the relative incidence rate ratio (IRR) of 911 EMS activations for **suspected acute cardiac/chest pain**, **suspected out-of-hospital cardiac arrest (OHCA)**, and **suspected acute stroke/TIA** across pre-game, in-game, immediate post-game, and next-day windows surrounding local Big-4 professional sports games and the Super Bowl.
2. **Secondary Objective (Testing Competing Mechanisms):** Simultaneously evaluate **low-acuity medical EMS activations** (negative/deferral control) and **trauma/assault/intoxication EMS activations** (positive behavioral control) to distinguish three non-mutually exclusive mechanisms:
   * *In-game care deferral:* Drop in low-acuity (and potentially non-arrest cardiac/stroke) activations during broadcasts followed by a post-game rebound.
   * *Acute physiological triggering:* Spike in cardiac/chest pain, OHCA, and stroke activations during high-tension game windows or immediately after high-stakes losses/wins.
   * *Behavioral/alcohol co-triggering:* Post-game surge in trauma, motor vehicle accidents, assault, and intoxication calls.

---

## 3. Multi-City Cohort & Study Period

Cohort selection follows the live portal verification documented in [`docs/ems_database_audit.md`](ems_database_audit.md):

1. **Primary Pooled Cohort (Sub-Hourly Timestamps + Complaint Granularity; 3 Cities, 14 Big-4 Franchises):**
   * **New York City, NY (FDNY `76xm-jjuj`):** 8 franchises (Yankees, Mets, Giants, Jets, Knicks, Nets, Rangers, Islanders). Core analysis window: `2015-01-01` to `2025-12-31` (matching Cincinnati's start date, with `2005–2014` available for NYC-only historical Super Bowl and Red Sox/Yankees sensitivity checks).
   * **Cincinnati, OH (CFD `vnsz-a3wp`):** 2 franchises (Bengals, Reds — including Bengals' 2021–2022 playoff and Super Bowl LVI run). Core window: `2015-01-01` to `2025-12-31`.
   * **Minneapolis, MN (`Incidents_Reported_911` `FeatureServer/0`):** 4 franchises (Vikings, Twins, Timberwolves, Wild). Core window: `2021-01-01` to `2025-12-31` (starting after `2020-12-18` archive inception). Included in `cardiac_chest_pain` (`Heart (FE)`), `stroke_cva` (`Stroke (FE)`), and `trauma_intox_control` pooled estimates; excluded from standalone `cardiac_arrest` and `low_acuity_control` pooled models due to Fire co-response coding.
2. **Secondary Daily Cohort (Date-Only + MPDS Clinical Granularity):**
   * **Milwaukee, WI (MFD `calls-for-service`):** Bucks, Brewers, and regional Packers exposure (`2015-01-01` to `2023-12-31`, after deduplicating overlapping 2021–2023 CKAN CSV uploads). Pooled with Primary Cohort cities aggregated to calendar-day (`Game Day` and `Game Day + 1`) to replicate Kloner (2009, 2011) and Gebhard (2018).
3. **Tertiary Volume / Deferral Sensitivity Cohort (Sub-Hourly Timestamps, Coarse Medical / ALS-BLS Only):**
   * **San Francisco (`nuek-vuh3`, 2015–2025)**, **Seattle (`kzjm-xkqj`, 2015–2025)**, and **Mesa/Phoenix Metro (`3wic-ufd2`, 2018–2025)** (9 additional Big-4 franchises). Used to test whether overall medical and ALS-vs-BLS call-volume deferral replicates across West Coast and Southwest markets.
4. **COVID-19 Disruption Handling:** Because 2020–2021 featured altered hospital/EMS utilization, no-spectator games, and compressed/rescheduled seasons, primary pooled models will either adjust for pandemic-era month strata and include a pre-specified **sensitivity analysis excluding March 2020–December 2021**.

---

## 4. Exposure Definitions & Data Linkage

### 4.1 Sporting Event Exposures
* **Local Big-4 Games:** All regular-season and postseason games played by each city's MLB, NFL, NBA, and NHL franchises.
* **Super Bowl Exposure:** Evaluated separately across (a) **local-team Super Bowl appearances** (e.g., Cincinnati Bengals 2022; San Francisco 49ers 2020, 2024; Seattle Seahawks 2015 in Tertiary check) and (b) **national broadcast Sunday** across all audited cities regardless of local team participation.
* **Pre-Specified Effect Modifiers:**
  * *Stakes:* Regular season vs. playoffs vs. elimination/championship game.
  * *Location:* Home game (tests both TV viewing + local stadium/bar crowding) vs. away game (isolates broadcast/emotional stress without local stadium crowd).
  * *Outcome & Intensity:* Win vs. loss; close finish (decided by $\le 1$ score in NFL, $\le 2$ runs in MLB, $\le 5$ points in NBA, $\le 1$ goal in NHL, or overtime/extra innings) vs. non-close game.

### 4.2 Local-Timezone Exposure Windows & DST Handling
All game schedules are converted from UTC to each city's local timezone (`America/New_York` for NYC/Cincinnati; `America/Chicago` for Minneapolis/Milwaukee) using `zoneinfo` and mapped onto real elapsed UTC hours:
* **DST Normalization:** Nonexistent Spring-Forward `02:00` local hours are omitted from the hourly panel (avoiding artificial zero-count rows), while repeated Fall-Back `01:00` hours are aggregated with `log(exposure_hours)` offset (`exposure_hours = 2.0` vs. `1.0` normally) and flagged (`is_dst_transition = 1`).
* **Primary Mutually Exclusive Hourly Classification (`window_state`):** Relative to game start (`T0`) and estimated broadcast end (`Tend`, defaulting to `T0 + 3.5h` NFL, `T0 + 3.0h` MLB, `T0 + 2.5h` NBA/NHL plus overtime increments), each hour is assigned hierarchically (`in_game > post_0_4h > pre_2h > unexposed`) so pre-game, in-game, and immediate post-game indicators are non-overlapping in primary hourly regressions:
  1. **In-game (`in_game`):** `[T0, Tend)`
  2. **Immediate post-game (`post_0_4h`):** `[Tend, Tend + 4h)`
  3. **Pre-game (`pre_2h`):** `[T0 - 2h, T0)`
  4. **Unexposed reference:** All remaining hours outside `[T0 - 2h, Tend + 4h)`.
* **Daily Rebound Window (`Day +1`):** Next-day lag effects (`+4h to +24h`) are evaluated cleanly in the **calendar-day panel** (`Day 0` and `Day +1`) rather than as an overlapping hourly covariate alongside `in_game`/`post_0_4h`.
* **Mutually Exclusive Outcome & Derby Modifiers:** Post-game and daily win/loss exposures are coded as mutually exclusive indicators (`win_only`, `loss_only`, `mixed_outcome` when two local teams have opposite outcomes in the same hour/day), alongside `same_city_derby` flags when two local franchises play each other.
* **Fixed-Offset Sensitivity Windows:** Start-anchored `in_game_fixed_3h` (`[T0, T0 + 3h)`) and `post_fixed_3_7h` (`[T0 + 3h, T0 + 7h)`) test robustness against estimated broadcast duration noise.

### 4.3 Public Schedule & Covariate Sources
* **Game Schedules & Scores:** Public MLB Stats API (`statsapi.mlb.com`), `nflverse` public schedule/play-by-play releases, ESPN NBA schedule API, and NHL Web API (`api-web.nhle.com`) for `2015–2025`.
* **Meteorological & Calendar Covariates:** Open-Meteo Historical Archive daily weather per city (`temp_mean_c`, 4-day rolling mean `temp_lag0_3_c`, `precip_mm`, `snow_cm`) and U.S. federal holidays (`us_holidays.csv`) plus DST transition flags.

---

## 5. Outcomes & Endpoint Hierarchy

All outcomes use the harmonized cross-city CAD codebook defined in [`docs/ems_database_audit.md`](ems_database_audit.md). To control family-wise error across multiple tests:
1. **Co-Primary Clinical Endpoints:**
   * `cardiac_chest_pain`: Suspected acute coronary syndrome / cardiac / chest pain activations (NYC, Cincinnati, Minneapolis).
   * `cardiac_arrest`: Suspected out-of-hospital cardiac/respiratory arrest activations (NYC, Cincinnati).
   * `stroke_cva`: Suspected acute stroke / CVA / TIA activations (NYC, Cincinnati, Minneapolis).
2. **Mechanistic Control Endpoints:**
   * `trauma_intox_control`: Positive behavioral control (MVC with injury, assault, intoxication/overdose).
   * `low_acuity_control`: Negative/care-deferral control (non-emergent/low-priority sick calls in NYC and Cincinnati).
   * `all_ems`: Total unscheduled 911 EMS volume (Primary + Tertiary sensitivity).
3. **Multiplicity Control:** Secondary subgroup comparisons (sport-specific, win vs. loss, home vs. away, close finish) will report **Benjamini-Hochberg false discovery rate (FDR) $q$-values** ($q < 0.05$) alongside unadjusted 95% confidence intervals.

*Operational Filtering:* Interfacility transfers (`transfer_indicator = 'Y'` or `T-*` prefix in NYC), scheduled standby/special-event deployments (`standby_indicator = 'Y'`, `STNDBY`), Milwaukee `Private Ambulance`/`Community Paramedic` rows, and non-medical fire alarms are excluded from primary 911 incident counts.

---

## 6. Statistical Analysis Plan

### 6.1 Stage 1: City-Specific Time-Stratified Case-Crossover Models
Within each city, hourly EMS call counts are modeled via **conditional quasi-Poisson regression** (with `log(exposure_hours)` offset and overdispersion scaling $\phi$) stratified on:
$$\text{Stratum}_{c,y,m,d,h} = \text{City}_c \times \text{Year}_y \times \text{Month}_m \times \text{DayOfWeek}_d \times \text{HourOfDay}_h$$
* **Design rationale & autocorrelation:** Matching every game hour to the exact same hour, weekday, month, and year on non-game days within the same city controls for circadian rhythms, weekday/weekend cycles, seasonality, and secular EMS coding shifts. Because consecutive hourly residuals within the same calendar day are serially correlated, Stage-1 inference uses **calendar-day–clustered (`city × date`) Huber-White sandwich standard errors**.
* **Model covariates:** Mutually exclusive `window_state` indicators (`pre_2h`, `in_game`, `post_0_4h` vs. `unexposed`), federal holiday indicator (`is_holiday`), concurrent multi-team game count (`n_concurrent_games`), nonlinear 4-day rolling mean temperature (`temp_lag0_3_c`, natural cubic spline, 3 df), and daily precipitation (`precip_mm`).
* **Co-Primary Salience Tiers (Addressing Multi-Team NYC Stratum Saturation):** Because NYC's 8 franchises play on ~87% of calendar days, `any_in_game` has lower within-stratum contrast in NYC than in single/two-team cities. Primary inference therefore evaluates three pre-specified salience tiers: (1) **High-stakes Playoffs & Super Bowl**, (2) **NFL Games** (weekly, high-viewership single-day events), and (3) **All Big-4 Games**.

### 6.2 Stage 2: Small-$k$ Multi-City Synthesis
Because the Primary Cohort includes $k = 2$–$3$ cities per endpoint, relying solely on asymptotic REML random-effects $p$-values underestimates uncertainty when $k$ is small. Stage 2 therefore reports:
1. **City-specific IRRs (95% CIs)** side-by-side for NYC, Cincinnati, and Minneapolis (plus Milwaukee daily).
2. **Pooled fixed-strata conditional quasi-Poisson model** with city-specific `stratum_id` and `city × exposure` interaction Wald test for between-city heterogeneity.
3. **Two-stage random-effects meta-analysis sensitivity** using Paule-Mandel / REML with **Hartung-Knapp-Sidik-Jonkman (HKSJ)** small-sample $t$-distribution intervals and $I^2$ heterogeneity.

### 6.3 Pre-Specified Sensitivity Analyses
1. **NYC Stable-Coding Window (`2018–2025`):** Exclude `2015–2017` in NYC to verify insensitivity to FDNY's 2017 `CARDBR` EMD protocol expansion.
2. **Dispatch vs. Scene Reclassification:** Re-run NYC and Minneapolis models comparing `INITIAL` dispatch codes against `FINAL` scene/close codes (`final_*`).
3. **Stadium Exclusion (TV-Viewing Isolation):** Re-run using `nostad_*` (excluding stadium ZIPs in NYC/Milwaukee and 1-km stadium buffers in Cincinnati/Minneapolis).
4. **Pandemic & DST Exclusion:** Exclude `2020-03-01` through `2021-12-31`, and separately exclude DST transition Sundays (`is_dst_transition = 1`).
5. **Fixed-Offset Exposure Windows:** Replace estimated `Tend` with fixed `[T0, T0+3h)` and `[T0+3h, T0+7h)` windows.
6. **Daily / Next-Day Cohort Pooling:** Pool all 4 cities (`panel_daily.csv`, masking Milwaukee's 13 truncated tail days with `is_valid_day = 0`) to test `Day 0` and `Day +1` lag effects.
7. **Super Bowl Standalone Analysis:** Evaluate Super Bowl Sunday and Monday-after IRRs across all cohort cities.

---

## 7. Brief-Report Display Plan & Methodological Limitations

To adhere strictly to brief-report format limits (maximum 2 display items):
* **Table 1:** *Multi-City Cohort Characteristics, Pro Sports Exposure Counts, and Baseline Outcome Volumes* (city, dataset/years, franchises, total games, regular vs. playoff games, total EMS calls, and annual counts of cardiac/chest pain, arrest, stroke, and control calls).
* **Figure 1:** *Two-Panel Summary Plot* — **Panel A:** Pooled time-course trajectory of IRRs (95% CI) across pre-game, in-game, immediate post-game, and next-day windows comparing Cardiac/Arrest, Stroke, Low-Acuity Control, and Trauma/Intox Control; **Panel B:** City-specific and pooled forest plot stratified by game stakes (regular season vs. playoffs vs. Super Bowl) and win/loss outcome.

**Anticipated Limitations & Reviewer Mitigations:**
* *Dispatcher Impression vs. Confirmed Clinical Diagnosis:* CAD codes reflect caller/dispatcher triage (EMD/ProQA) rather than cath-lab–confirmed STEMI or neuroimaging-confirmed stroke; mitigated by transparent endpoint framing, `INITIAL` vs. `FINAL` sensitivity testing, and inclusion of `cardiac_arrest` as a high-specificity endpoint.
* *Ecological Viewership Exposure:* Municipal EMS data lack individual-level TV-viewing status; mitigated by home-vs-away stratification, stadium ZIP exclusion, and playoff/close-game dose-response testing.
* *Fire Co-Response Scope in Minneapolis:* Explicitly documented and excluded from `cardiac_arrest` and `low_acuity_control` pooled denominators.

---

## 8. Next-Phase Implementation Structure

The Phase 2 data-ingestion and modeling codebase will follow this layout inside `/storage/emulated/10/Documents/Game Day activations`:
* `scripts/fetch_schedules.py` — Pull Big-4 game schedules, scores, playoff flags, Super Bowls, NOAA daily weather, and federal holidays (`2005–2025`) into `data/raw/schedules/`.
* `scripts/fetch_ems.py` — Paginated Socrata/ArcGIS/CKAN ingestion of NYC, Cincinnati, Minneapolis, Milwaukee (deduplicated), and Tier-2 sensitivity cities into `data/raw/ems/`, applying the [`docs/ems_database_audit.md`](ems_database_audit.md) harmonized codebook into hourly city-stratum counts in `data/processed/`.
* `scripts/analyze.py` — Run Stage-1 conditional quasi-Poisson case-crossover models, Stage-2 REML random-effects meta-analysis, sensitivity runs, and export Table 1 + Figure 1 (`results/`).

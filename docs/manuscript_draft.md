# Acute Cardiovascular, Cerebrovascular, and Behavioral Emergency Medical Services Activations During Major U.S. Professional Sporting Events: A Multi-City Time-Stratified Case-Crossover Analysis

**Author:** Daniel M. Buckland (ORCID: [0000-0001-5274-3840](https://orcid.org/0000-0001-5274-3840))

**DOI:** [10.5281/zenodo.25467017](https://doi.org/10.5281/zenodo.25467017)

**Running Title:** Sporting Events and Multi-City Prehospital EMS Activations

**Format:** Brief Research Report

**Display Items:** 1 Table, 1 Figure

**Word Counts:** Abstract: 249 words ($\le 250$ limit); Main Text (Introduction through Artificial Intelligence Disclosure): 2,589 words.

**Ethics / IRB Statement:** All datasets are publicly released, de-identified municipal Computer-Aided Dispatch (CAD) archives containing no protected health information or personal identifiers. This secondary analysis meets criteria for non-human subjects, IRB-exempt research.

**Funding & Conflicts of Interest:** This investigation was conducted independently in a personal capacity with no external grant or commercial funding. The author declares no competing financial or non-financial interests.

**Data & Code Availability:** Primary municipal datasets are publicly hosted by New York City, Cincinnati, Minneapolis, and Milwaukee open-data portals. Reproducible ingestion, harmonization, modeling, and figure-generation code, together with analysis-ready aggregated panels and summary outputs, are publicly archived at https://github.com/dbuckland-git/game-day-ems-activations.

---

## Abstract

**Objectives:** Prior regional studies reported conflicting effects of televised sports on emergency department deferral and cardiovascular events. This study evaluated whether U.S. professional sporting events alter prehospital 911 emergency medical services (EMS) activations for cardiac, stroke, and behavioral emergencies across four U.S. cities.

**Methods:** A time-stratified case-crossover study of 18,461,317 EMS activations (2015–2025) across New York City, Cincinnati, and Minneapolis (236,661 hours, 17,601,916 calls) and Milwaukee (3,274 valid days, 859,401 calls) was linked to 15,826 Big-4 (NFL, MLB, NBA, NHL) team-games and 11 Super Bowls. Conditional quasi-Poisson models matched on city-year-month-weekday-hour (or day), adjusting for lagged temperature splines, precipitation, and holidays with calendar-day–clustered Huber-White standard errors, estimated incidence rate ratios (IRRs).

**Results:** During Big-4 broadcasts, activations fell modestly for cardiac or chest pain (IRR 0.973; 95% CI 0.965–0.981; $I^2 = 0.0\%$), out-of-hospital cardiac arrest (0.975; 95% CI 0.957–0.994), acute stroke (0.977; 95% CI 0.960–0.994), and low-acuity calls (0.990; 95% CI 0.982–0.997). Playoff games showed deeper cardiac arrest declines (0.939; 95% CI 0.897–0.983), with nominal post-game chest pain divergence between losses and wins (ratio 1.037; 95% CI 1.004–1.071; $p = 0.026$, FDR $q = 0.075$). During the 4 hours post–Super Bowl, trauma and intoxication calls surged 23.1% (IRR 1.231; 95% CI 1.167–1.297; $I^2 = 0.0\%$) and remained elevated on Super Bowl Monday (IRR 1.104; 95% CI 1.031–1.181), without cardiovascular surges.

**Conclusions:** Across 18.46 million EMS dispatches, sports broadcasts coincide with small in-game cardiac and stroke reductions consistent with care deferral, contrasted by a marked post–Super Bowl trauma and intoxication surge.

---

## Introduction

Emergency medical services (EMS) agencies routinely stage dedicated ambulances around major stadiums to manage game-day crowds and traffic. However, how televised professional sports affect emergency call demand across entire cities remains uncertain. Early emergency medicine research in Boston reported 5% to 15% reductions in overall emergency department (ED) visits during high-ratings 2004 Boston Red Sox postseason games, supporting a "waiting until after the game" deferral pattern [1]. A subsequent multi-center study of New England Patriots football games (2012–2019) observed smaller, non-significant overall ED volume dips across three tertiary centers [2].

In contrast, several cardiovascular epidemiology studies reported acute cardiac increases around high-stress contests. Los Angeles death-certificate analyses described higher ischemic cardiac mortality after a Super Bowl loss [3–5], and prospective center tracking in Munich found a 2.66-fold increase in acute coronary syndrome emergencies during 2006 FIFA World Cup matches involving Germany [8]. Additional studies documented higher myocardial infarction admissions after England's 1998 World Cup shootout loss [7], elevated heart rates among televised hockey viewers [10], and next-day ST-segment elevation myocardial infarction admissions after Montreal Canadiens games [11]. Conversely, large Italian national hospital discharge data showed null effects across three soccer tournaments [9], meta-analyses noted substantial heterogeneity across studies [12, 13], and U.S. crash analyses identified sharp post–Super Bowl increases in fatal motor vehicle trauma [6].

Existing U.S. investigations relied primarily on single-region ED arrival counts or death-certificate records rather than complaint-specific, sub-hourly 911 EMS dispatches. Consequently, those data could not distinguish in-game care deferral, acute physiological triggering, and post-game behavioral demand across multiple cities. The objective of this study was to determine whether U.S. professional sporting events alter prehospital 911 EMS activation rates for suspected cardiac, stroke, and behavioral emergencies across four U.S. metropolitan systems.

---

## Methods

### Study Design and Setting

A multi-city, time-stratified case-crossover analysis was performed and reported in accordance with the Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) guidelines. Because all municipal Computer-Aided Dispatch (CAD) archives are publicly released and de-identified, the analysis meets criteria for non-human subjects, IRB-exempt research. Following a systematic audit of U.S. municipal open-data portals, four metropolitan systems met inclusion criteria for continuous multi-year EMS archives with clinical call-type coding:

1. **Primary Hourly Cohort (236,661 real elapsed hours; 17,601,916 activations):** New York City, NY (FDNY Incident Dispatch Data, 2015–2025, eight Big-4 franchises), Cincinnati, OH (CFD Fire/EMS Incidents, 2015–2025, two franchises), and Minneapolis, MN (911 Fire/EMS Incidents, 2021–2025, four franchises).
2. **Secondary Daily Cohort (3,274 valid days; 859,401 activations):** Milwaukee, WI (MFD Calls for Service, 2015–2023, daily Medical Priority Dispatch System [MPDS] `FINAL` categorization; two local franchises plus regional Green Bay Packers exposure), pooled with daily aggregates from the three hourly cities to assess next-day lag effects.

### Outcome Harmonization and Operational Exclusions

Incident dispatch codes were mapped across cities into six harmonized endpoints using audited portal codebooks: (1) suspected cardiac or chest pain, (2) suspected out-of-hospital cardiac arrest, (3) suspected acute stroke or transient ischemic attack, (4) a positive behavioral control combining injury motor vehicle collisions, assault, and intoxication or overdose, (5) a negative care-deferral control comprising low-acuity or non-emergent sick calls, and (6) all unscheduled 911 EMS activations. Interfacility transfers, scheduled event standbys, private ambulance transports, and non-medical fire alarms were excluded prior to aggregation.

Three empirical data-quality audits shaped cohort scope before modeling. First, in Minneapolis, `Agency_Type = 'FIRE'` co-responds selectively to higher-acuity medical dispatches and groups cardiopulmonary arrests within broader medical codes. Minneapolis was therefore included for cardiac/chest pain, stroke, trauma/intoxication, and total Fire EMS calls, and excluded a priori from pooled cardiac arrest and low-acuity denominators. Second, auditing raw FDNY codes identified 2018–2023 COVID-era triage suffix variants (`*FC` and `*RF`, recovering 142,616 cardiac and 102,878 low-acuity calls) and a 2017 cardiac-breathing (`CARDBR`) dispatch protocol expansion, prompting a pre-specified 2018–2025 stable-coding New York City sensitivity analysis. Third, in Milwaukee, duplicate year-end CKAN uploads were removed, cardiac arrest was restricted strictly to MPDS Protocol 9 (excluding Protocol 32 possible dead-on-arrival entries), and 13 truncated year-end portal dates (December 31, 2018, and December 20–31, 2019) were masked (`is_valid_day = 0`).

### Exposure Windows, Weather Linkage, and Timezone Normalization

Schedules, scores, postseason flags, and overtime or close-margin indicators for 15,826 local MLB, NFL, NBA, and NHL team-games and 11 Super Bowls (2015–2025) were linked from official league APIs and `nflverse`. Local timestamps (`America/New_York` for New York City and Cincinnati; `America/Chicago` for Minneapolis and Milwaukee) were projected onto an exact UTC-to-local Daylight Saving Time (DST) hourly grid. Nonexistent Spring-Forward `02:00` local hours were omitted, and repeated Fall-Back `01:00` double-hours were aggregated using `exposure_hours = 2.0` as a logarithmic rate offset.

Each local hour was assigned to a mutually exclusive window state using hierarchical precedence (in-game > post-game > pre-game > unexposed): in-game hours ($[T_0, T_{\text{end}})$ derived from league-specific broadcast durations plus overtime), immediate post-game hours ($[T_{\text{end}}, T_{\text{end}} + 4\text{h})$), pre-game hours ($[T_0 - 2\text{h}, T_0)$), and unexposed reference hours. Because New York City's eight franchises play on 87.2% of calendar days, primary inference evaluated four pre-specified salience tiers: (1) all Big-4 games, (2) NFL games, (3) postseason playoff games, and (4) national Super Bowl broadcasts. Post-game win and loss exposures were encoded as mutually exclusive win-only, loss-only, and mixed-outcome indicators. Daily meteorological records from Open-Meteo were linked to compute 4-day rolling mean temperature (lags 0–3 days) and daily precipitation alongside U.S. federal holiday indicators.

### Statistical Analysis

Exact conditional fixed-effects quasi-Poisson models (mathematically equivalent to conditional multinomial maximum likelihood with stratum intercepts profiled out, verified against dummy-variable IRLS within $10^{-16}$) were fit within strata defined by city, year, month, day of week, and hour (or city, year, month, and day of week for daily models), with `log(exposure_hours)` offset. Models adjusted for a 3-degree-of-freedom natural cubic spline on 4-day rolling mean temperature, daily precipitation, federal holidays, and extra concurrent games (`max(0, concurrent games - 1)`). To account for serial correlation across adjacent hours within the same day, standard errors were computed from exact profile-score **calendar-day–clustered Huber-White sandwich covariances** (clustered by city-year-month in daily models).

For multi-city synthesis, eligible cities were pooled in fixed-strata models with city-interacted nuisance terms, paired with joint Wald tests of city-by-exposure heterogeneity ($p_{\text{het}}$) and two-stage Paule-Mandel random-effects meta-analyses using Hartung-Knapp-Sidik-Jonkman (HKSJ) $t$-distribution intervals and $I^2$. Multiplicity across the 54 primary salience-tier estimates and 144 secondary modifier comparisons was controlled separately using Benjamini-Hochberg false discovery rate (FDR) $q$-values. Seven pre-specified sensitivity analyses tested New York City 2018–2025 stable coding, `FINAL` scene codes, excluding stadium ZIP codes or 1-km buffers, excluding the COVID-19 period (March 2020–December 2021), excluding DST transition days, fixed 3-hour post-kickoff windows ($[T_0, T_0 + 3\text{h})$ and $[T_0 + 3\text{h}, T_0 + 7\text{h})$), and 4-city daily pooling. Additionally, a negative-control morning placebo check (`06:00–10:00` local, excluding COVID-19) tested game-day and playoff-day flags during unexposed morning hours for residual confounding. All analyses ran in Python 3.13.5 (`numpy 2.5.5`, `scipy 1.18.1`).

---

## Results

Across 2015–2025, the cohort included 18,461,317 EMS activations, comprising 1,629,891 cardiac or chest pain calls, 247,965 suspected cardiac arrests, 273,035 suspected strokes, 4,815,188 trauma or intoxication calls, and 3,381,189 low-acuity calls (**Table 1**). Overdispersion diagnostics in primary pooled models were close to Poisson expectations ($\hat{\phi} = 1.01$ for stroke, $1.03$ for cardiac arrest, $1.05$ for chest pain, $1.13$ for low-acuity calls, $1.33$ for trauma or intoxication, and $1.42$ for total EMS volume).

### Big-4 Broadcasts, NFL, and Playoff Salience Tiers

Across all Big-4 games (**Figure 1A–1B**), emergency activations declined slightly during broadcast hours across cardiovascular endpoints with zero detected between-city heterogeneity:
* **Cardiac or chest pain:** Pooled IRR was 0.973 (95% CI 0.965–0.981; $p < 0.0001$, BH $q < 0.0001$; $I^2 = 0.0\%$, $p_{\text{het}} = 0.52$; PM-HKSJ 0.973 [0.956–0.991]). Estimates were consistent in New York City (0.972 [0.964–0.981]) and Cincinnati (0.971 [0.928–1.017]), and null in Minneapolis (0.998 [0.953–1.046]).
* **Out-of-hospital cardiac arrest:** Pooled IRR was 0.975 (95% CI 0.957–0.994; $p = 0.0096$, $q = 0.032$; $I^2 = 0.0\%$) during games and 0.972 (95% CI 0.952–0.992; $q = 0.029$) during the 0–4 hour post-game window.
* **Acute stroke or TIA:** Pooled IRR was 0.977 (95% CI 0.960–0.994; $p = 0.0080$, $q = 0.029$; $I^2 = 0.0\%$) during games, returning to baseline post-game (0.989 [0.969–1.010]).
* **Controls and total volume:** Low-acuity calls decreased similarly during games (0.990 [0.982–0.997], $q = 0.029$), as did total EMS activations (0.989 [0.984–0.993], $q < 0.0001$; PM-HKSJ 0.988 [0.979–0.997]), while trauma and intoxication calls remained near baseline (0.993 [0.986–1.000], $q = 0.16$). Cincinnati exhibited a V-shaped pre-game increase, in-game dip, and post-game rebound for chest pain (1.033 → 0.971 → 1.022) and total EMS volume (1.017 → 0.985 → 1.018), whereas multi-team New York City showed mild suppression before and after games (chest pain 0.977 and 0.979).

During **postseason playoff games**, in-game reductions were larger for cardiac arrest (0.939 [0.897–0.983]; $p = 0.0076$, $q = 0.029$) and chest pain (0.971 [0.953–0.989]; $p = 0.0015$, $q = 0.009$), while stroke remained null (1.003 [0.958–1.050]). For **NFL games**, pooled in-game estimates were directionally similar for chest pain (0.977 [0.954–1.001]; Cincinnati 0.869 [0.778–0.971]) and null for cardiac arrest (1.000 [0.945–1.058]).

### Effect Modification by Game Outcome, Venue, Closeness, and League

Across all Big-4 games, post-game chest pain did not differ between wins (0.981 [0.971–0.991]) and losses (0.981 [0.971–0.991]; contrast $p = 0.98$, $q = 0.999$). However, in **playoff games**, post-game chest pain trended higher after playoff losses (1.018 [0.994–1.044]) than after playoff wins (0.982 [0.956–1.008]; contrast ratio 1.037 [1.004–1.071], unadjusted $p = 0.026$, BH $q = 0.075$). Neither close finishes nor overtime or extra innings modified cardiac or arrest IRRs relative to regulation or non-close games (all contrast $p > 0.24$). Home-only versus away-only games showed fewer stroke dispatches during home contests (0.959 [0.940–0.979] vs. 0.985 [0.965–1.006]; ratio 0.974, $p = 0.024$, $q = 0.071$). Across individual leagues, MLB (0.977), NBA (0.979), and NHL (0.983) each showed roughly 2% in-game chest pain declines.

### National Super Bowl Surge in Trauma/Intoxication vs. Cardiovascular Null

During the **11 National Super Bowl broadcasts**, in-game cardiac or chest pain fell (IRR 0.945 [0.894–0.999]; $p = 0.045$, $q = 0.14$) while trauma and intoxication calls were flat (1.010 [0.948–1.075]). Immediately **post–Super Bowl (0 to +4 hours)**, trauma and intoxication calls surged by 23.1% across all three hourly cities (IRR 1.231 [95% CI 1.167–1.297]; $p < 0.0001$, BH $q < 0.0001$; $I^2 = 0.0\%$; New York City 1.228, Cincinnati 1.339, Minneapolis 1.339; PM-HKSJ 1.231 [1.096–1.382]), raising total EMS volume by 10.8% (IRR 1.108 [1.075–1.142], $q < 0.0001$). Post–Super Bowl cardiac arrest was statistically null (1.122 [0.914–1.376], $q = 0.52$).

In **4-city daily models incorporating Milwaukee** (**Figure 1A–1B**), Super Bowl Monday remained elevated for **trauma and intoxication (IRR 1.104 [1.031–1.181]; $p = 0.0044$; Milwaukee 1.217 [1.054–1.406])** and total EMS volume (1.058 [1.022–1.096]; $p = 0.0014$), whereas chest pain (1.024 [0.976–1.076]), cardiac arrest (1.028 [0.963–1.097]), and stroke (1.020 [0.927–1.123]) remained null. By contrast, Cincinnati's single local Super Bowl appearance in February 2022 (4 hours) recorded 2 cardiac arrests against an evening baseline of 0.088 calls per hour (crude RR 5.71), showing how isolated single-game spikes can mislead without multi-city baselines.

### Sensitivity Analyses and Negative-Control Morning Placebo

Primary Big-4 in-game reductions in cardiac or chest pain were invariant across all seven pre-specified sensitivities: New York City 2018–2025 stable coding (0.973 [0.964–0.981]), `FINAL` scene codes in New York City and Minneapolis (0.971 [0.963–0.979]; stroke 0.966 [0.948–0.985]), excluding stadium ZIP codes or 1-km buffers (0.974 [0.966–0.982]), excluding COVID-19 (0.977 [0.969–0.986]; cardiac arrest 0.972 [0.953–0.992]), excluding DST transitions (0.973 [0.965–0.981]), and fixed 3-hour offset windows (0.973 [0.965–0.981]). When March 2020–December 2021 was excluded, low-acuity control calls moved completely to null (0.999 [0.993–1.006]), whereas cardiac/chest pain and arrest reductions persisted. In 4-city daily models, playoff-day cardiac arrest was lower (0.950 [0.919–0.981]; $p = 0.0020$) and next-day trauma and intoxication rose slightly (1.020 [1.006–1.033]; $p = 0.0037$). Negative-control morning placebo tests (`06:00–10:00` local, excluding COVID-19) were uniformly null across all six endpoints for both any game day (chest pain 0.989 [0.972–1.005], $p = 0.17$; arrest 1.017 [0.982–1.054], $p = 0.34$) and playoff days (chest pain 0.999 [0.979–1.020], $p = 0.95$; arrest 0.983 [0.939–1.029], $p = 0.46$).

---

## Discussion

Across 18.46 million EMS activations over 11 years in four U.S. cities, televised professional sporting events were not associated with population-wide surges in prehospital cardiovascular or cerebrovascular emergencies. Instead, dispatch rates for suspected cardiac/chest pain, out-of-hospital cardiac arrest, and acute stroke fell by 2% to 6% during broadcast hours, with zero between-city heterogeneity ($I^2 = 0.0\%$) and null morning placebo checks. Conversely, the National Super Bowl consistently produced a 23.1% surge in trauma, assault, and intoxication EMS activations during the 4 hours post-game and a 10.4% spillover on Super Bowl Monday.

These data help reconcile prior conflicting studies [1–13]. Specifically, the prehospital findings extend Boston Red Sox [1] and New England Patriots [2] ED deferral patterns to multi-city 911 systems and high-acuity complaints, showing that care deferral during major broadcasts extends to chest pain and stroke symptoms even outside the 2020–2021 pandemic period. While genuine deferral cannot explain witnessed cardiac collapse, the ~6% playoff reduction in cardiac arrest activations (0.939) could reflect delayed discovery of solitary victims until after broadcast end or reduced bystander recognition during play. Additionally, although nominal post-playoff-loss chest pain divergence (ratio 1.037, unadjusted $p = 0.026$, BH $q = 0.075$) points in the same direction as Super Bowl loss mortality [3–5] and World Cup loss reports [7, 8], the magnitude across modern multi-team U.S. populations is small compared with 25%–266% increases reported in single-tournament studies, aligning more closely with null Italian national results [9].

From an operational EMS standpoint, dispatch centers and EDs should allocate surge capacity for behavioral, alcohol-related, and trauma demand during the 4 hours following the Super Bowl (+23.1%) and on Super Bowl Monday (+10.4%) rather than anticipating routine game-day cardiac or stroke spikes. Public messaging campaigns should also discourage viewers from delaying 911 calls for chest pain or focal neurological symptoms until a game ends.

### Limitations

Limitations of this study include reliance on CAD dispatcher triage impressions rather than catheterization-confirmed myocardial infarction or neuroimaging-confirmed stroke. However, sensitivity analyses using `FINAL` scene close codes in New York City and Minneapolis yielded nearly identical estimates (chest pain 0.971; stroke 0.966), indicating that initial dispatch misclassification did not alter results. Second, municipal dispatch logs lack individual television-viewership status, which attenuates population-level exposure; however, invariance after removing stadium ZIP codes and 1-km buffers confirms that venue crowds do not drive the findings. Third, Minneapolis data reflect Fire co-response only (2021–2025), precluding arrest and low-acuity pooling there, and New York City's dense eight-franchise schedule creates within-stratum saturation on All Big-4 indicators (mitigated through high-salience NFL, playoff, Super Bowl, and single/two-team Cincinnati and Milwaukee comparisons). Finally, these findings reflect four urban municipal EMS systems and may differ in rural or private-ambulance-only networks.

---

## Artificial Intelligence Disclosure

An AI coding and research assistant (Antigravity / Gemini) supported literature verification, municipal open-data portal auditing, software engineering, statistical execution, and manuscript preparation under continuous human supervision. Specifically, the AI system executed automated PubMed/open-data portal audits; authored Python pipelines for schedule, meteorological, and EMS ingestion, DST-exact timezone alignment, and data-quality remediation (resolving Minneapolis local wall-clock timestamp shifts and Fire-only denominator filtering, recovering New York City COVID-era `*FC`/`*RF` triage suffixes, and restricting Milwaukee cardiac arrests to MPDS Protocol 9 while masking truncated year-end dates); implemented and self-tested the vectorized conditional fixed-effects quasi-Poisson solver; generated Table 1, Figure 1, the preprint PDF, and the standalone HTML webpage; and edited the manuscript prose according to the author's personal academic writing style guide. The human author defined the clinical research question, approved methodological design and sensitivity criteria, reviewed empirical anomaly remediations, and assumes full responsibility for verifying all underlying data, statistical outputs, interpretations, and final manuscript content.

---

## References

1. Reis BY, Brownstein JS, Mandl KD. Impact of televised sports events on emergency department utilization. *Ann Emerg Med*. 2005;46(4):330–334. doi:10.1016/j.annemergmed.2005.04.031. PMID: 16183403.
2. Antkowiak PS, Stenson BA, Strout TD, Stack CD, Joseph JW, Chiu DT, Sanchez LD. The impact of New England Patriots football games on emergency department volumes at three New England medical centers. *JACEP Open*. 2021;2(5):e12551. doi:10.1002/emp2.12551. PMID: 34590076.
3. Kloner RA, McDonald SA, Leeka J, Poole WK. Comparison of total and cardiovascular death rates in the same city during a losing versus winning Super Bowl championship. *Am J Cardiol*. 2009;103(12):1647–1650. PMID: 19398246.
4. Kloner RA. Watching sports and cardiovascular events. *Prog Cardiovasc Dis*. 2010;53(3):210–215. doi:10.1016/j.pcad.2010.07.004. PMID: 21035972.
5. Kloner RA, McDonald SA, Leeka J, Poole WK. Role of age, sex, and race on cardiac and total mortality associated with Super Bowl wins and losses. *Clin Cardiol*. 2011;34(2):102–107. PMID: 21283998.
6. Redelmeier DA, Stewart CL. Driving fatalities on Super Bowl Sunday. *N Engl J Med*. 2003;348(4):368–369. PMID: 12540660.
7. Carroll D, Ebrahim S, Tilling K, Macleod J, Smith GD. Admissions for myocardial infarction and World Cup football: database survey. *BMJ*. 2002;325(7378):1439–1442. PMID: 12493655.
8. Wilbert-Lampen U, Leistner D, Greven S, et al. Cardiovascular events during World Cup soccer. *N Engl J Med*. 2008;358(5):475–483. PMID: 18234752.
9. Barone-Adesi F, Vizzini L, Merletti F, Richiardi L. It is just a game: lack of association between watching football matches and the risk of acute cardiovascular events. *Int J Epidemiol*. 2010;39(4):1006–1013. PMID: 20211850.
10. Khairy LT, Barin R, Demoniere F, Khairy P. Spectator heart rate during professional ice hockey games. *Can J Cardiol*. 2017;33(10):1325–1328. doi:10.1016/j.cjca.2017.08.002. PMID: 28987521.
11. Gebhard CE, Gebhard C, Maafi F, et al. Watching hockey and the risk of acute ST-segment elevation myocardial infarction. *Can J Cardiol*. 2018;34(3):272–278. doi:10.1016/j.cjca.2017.12.028. PMID: 29605461.
12. Lin LL, Gu HY, Yao YY, et al. Watching football matches and risk of acute cardiovascular events: a meta-analysis. *J Sports Sci*. 2019;37(24):2777–2784. PMID: 31502497.
13. Wang H, Liang L, Cai P, et al. Cardiovascular mortality and morbidity associated with major football tournaments: a systematic review and meta-analysis. *Medicine (Baltimore)*. 2020;99(11):e19481. PMID: 32195956.

---

## Table 1. Multi-City Cohort Characteristics, Professional Sports Exposure Counts, and EMS Activation Volumes (2015–2025)

| City | Period | Source & Resolution | Franchises | Analyzed Units | Big-4 Games (Reg / Playoff) | NFL Games | All EMS Calls | Cardiac / Chest Pain | Cardiac Arrest | Stroke / CVA | Trauma / Intox Control | Low-Acuity Control | Stadium Buffer Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| New York City, NY | 2015–2025 | Hourly (FDNY) | 8 (NYG, NYJ, NYY, NYM, NYK, BKN, NYR, NYI) | 96,421 hrs | 7,435 (7,096 / 339) | 363 | 16,690,785 | 1,482,324 | 229,362 | 249,315 | 4,584,229 | 3,097,331 | 3.92% |
| Cincinnati, OH | 2015–2025 | Hourly (CFD) | 2 (CIN Bengals, CIN Reds) | 96,421 hrs | 1,837 (1,824 / 13) | 188 | 748,291 | 55,374 | 7,984 | 10,487 | 111,023 | 128,324 | 5.49% |
| Minneapolis, MN | 2021–2025 | Hourly (MFD Fire) | 4 (MIN Vikings, Twins, Wolves, Wild) | 43,819 hrs | 3,686 (3,565 / 121) | 187 | 162,840 | 29,930 | NA (Fire) | 4,811 | 14,214 | NA (Fire) | 17.46% |
| Milwaukee, WI | 2015–2023 | Daily (MFD Final) | 2 local + regional NFL (MIL Bucks, Brewers, GB) | 3,274 / 3,287 days | 2,868 (2,727 / 141) | 195 | 859,401 | 62,263 | 10,619 | 8,422 | 105,722 | 155,534 | 2.11% |
| Total / Combined | 2015–2025 | 3 Hourly + 1 Daily | 16+ local + 11 National SBs | 236,661 hrs + 3,274 Milw. days | 15,826 (15,212 / 614) | 933 | 18,461,317 | 1,629,891 | 247,965 | 273,035 | 4,815,188 | 3,381,189 | 2.11%–17.46% |

*Notes:* Minneapolis is limited to `Agency_Type == 'FIRE'` co-response calls (cardiac arrest and low-acuity sick calls excluded from pooled denominators). Milwaukee reflects `Final` MPDS categorization (`2015–2023`, excluding 13 truncated year-end portal dates). National Super Bowl exposures cover all 11 championship Sundays (`2015–2025`).

---

## Figure 1 Caption

**Figure 1. Time-Course and Stratified Incidence Rate Ratios (IRRs) for Emergency Medical Services Activations During U.S. Professional Sporting Events (2015–2025; N = 18.46 Million Calls).**  
**Panel A** shows pooled IRRs (95% confidence intervals [CIs]) across mutually exclusive Big-4 hourly game windows (Pre-game `-2h to 0h`, In-game, and Post-game `0 to +4h` across New York City, Cincinnati, and Minneapolis) and Next Day (Day +1; 4-city daily pooling including Milwaukee) for cardiac/chest pain, cardiac arrest (NYC + Cincinnati), stroke/CVA, low-acuity control (NYC + Cincinnati), and trauma/intoxication control. **Panel B** shows pooled IRRs (95% CIs on a logarithmic scale) stratified by broadcast salience (All Big-4, NFL, Playoffs, and National Super Bowl in-game, immediate post-game, and next-day windows) and mutually exclusive post-game outcome (Win Only vs. Loss Only). Models are stratified by city-year-month-weekday-hour (or calendar-day strata for Next Day) and adjusted for 4-day lagged nonlinear temperature splines, precipitation, federal holidays, and extra concurrent games using calendar-day–clustered Huber-White sandwich standard errors.

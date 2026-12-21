# Acute Cardiovascular, Cerebrovascular, and Behavioral EMS Activations During Major U.S. Professional Sporting Events

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25467017.svg)](https://doi.org/10.5281/zenodo.25467017)

**Author:** Daniel M. Buckland (ORCID: [0000-0001-5274-3840](https://orcid.org/0000-0001-5274-3840))

* **DOI:** https://doi.org/10.5281/zenodo.25467017
* **Interactive Web Preprint:** https://dbuckland-git.github.io/game-day-ems-activations/
* **Preprint PDF:** [docs/manuscript_preprint.pdf](docs/manuscript_preprint.pdf) (live once published: https://dbuckland-git.github.io/game-day-ems-activations/manuscript_preprint.pdf)
* **Standalone HTML:** [docs/index.html](docs/index.html)

---

## Summary of Findings

This time-stratified case-crossover study analyzes **18,461,317** unscheduled 911 EMS activations (2015–2025) across **New York City**, **Cincinnati**, and **Minneapolis** (236,661 hourly intervals; 17,601,916 calls) and **Milwaukee** (3,274 valid days; 859,401 calls), linked to **15,826** local Big-4 (NFL, MLB, NBA, NHL) team-games and **11** Super Bowls:

* **In-game broadcast deferral ($I^2 = 0.0\%$):** During Big-4 broadcasts, activations declined modestly for cardiac/chest pain (IRR **0.973**, 95% CI 0.965–0.981), out-of-hospital cardiac arrest (**0.975**, 95% CI 0.957–0.994), acute stroke (**0.977**, 95% CI 0.960–0.994), and low-acuity calls (**0.990**, 95% CI 0.982–0.997).
* **Playoff games:** Deeper in-game cardiac arrest reduction (**0.939**, 95% CI 0.897–0.983), with nominal post-game chest pain divergence between losses and wins (ratio **1.037**, 95% CI 1.004–1.071; *p* = 0.026, FDR *q* = 0.075).
* **Post–Super Bowl behavioral surge:** In the 4 hours after the Super Bowl, trauma and intoxication calls rose **23.1%** (IRR **1.231**, 95% CI 1.167–1.297; $I^2 = 0.0\%$) and stayed elevated on Super Bowl Monday across four cities (**1.104**, 95% CI 1.031–1.181), without sustained cardiovascular surges.
* **Negative-control morning placebo (`06:00–10:00` local, non-COVID):** Uniformly null across all six endpoints.

![Figure 1: Time-course and stratified incidence rate ratios for EMS activations during U.S. professional sporting events (2015-2025)](results/figure1.png)

---

## Repository Structure

```text
├── docs/
│   ├── index.html                  # Self-contained responsive webpage (base64 Figure 1)
│   ├── manuscript_preprint.pdf     # Preprint-ready PDF (inline Table 1 & Figure 1)
│   ├── manuscript_draft.md         # Canonical manuscript source
│   ├── strobe_checklist.md         # 22-item STROBE checklist
│   ├── study_protocol.md           # Pre-specified analysis protocol
│   ├── ems_database_audit.md       # Municipal portal audit & harmonized codebook
│   ├── literature_review.md        # Verified PubMed evidence table (13 PMIDs)
│   └── phase2_data_validation.md   # Ingestion & remediation validation log
├── data/
│   ├── processed/
│   │   ├── panel_hourly.csv.gz     # Analysis-ready hourly panel (NYC, Cincinnati, Minneapolis)
│   │   ├── panel_daily.csv         # Analysis-ready daily panel (4 cities incl. Milwaukee)
│   │   └── *.json                  # Validation, coding probe, and QC summaries
│   └── raw/
│       ├── schedules/games_all.csv # Big-4 + Super Bowl schedules (2015–2025)
│       └── weather/                # Open-Meteo daily weather & U.S. federal holidays
├── results/
│   ├── table1_cohort.{csv,md}      # Table 1 cohort & outcome counts
│   ├── figure1.{png,pdf}           # Publication Figure 1
│   ├── model_results.json          # Full primary, modifier, daily & sensitivity outputs
│   ├── placebo_check.json          # Morning negative-control placebo outputs
│   └── results_summary.md          # Formatted results tables
├── scripts/
│   ├── audit_portals.py            # Municipal open-data portal audits
│   ├── fetch_schedules.py          # Schedules, weather, and federal holidays ingestion
│   ├── fetch_ems.py                # Paginated municipal EMS ingestion & harmonization
│   ├── build_panel.py              # DST-exact hourly & daily panel builder
│   ├── validate_phase2.py          # Pre-modeling integrity checks
│   ├── analyze.py                  # Conditional quasi-Poisson solver + self-test
│   ├── run_placebo_and_polish.py   # Morning placebo check & summary polish
│   ├── make_figures.py             # Figure 1 generator
│   ├── build_manuscript_pdf.py     # Preprint PDF generator (ReportLab)
│   └── build_manuscript_html.py    # Standalone HTML generator
├── CITATION.cff
└── LICENSE
```

---

## Reproducing the Analysis

Raw downloaded municipal CAD archives (`data/raw/ems/`, ~325 MB) and intermediate hourly exports (`data/processed/ems_hourly_counts.csv`, 41 MB) are excluded via `.gitignore` because they can be regenerated directly from public portals. The compact analysis-ready panels (`panel_hourly.csv.gz` and `panel_daily.csv`) are committed so the statistical models, Table 1, Figure 1, PDF, and HTML reproduce immediately without re-downloading raw portals:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy scipy matplotlib reportlab pymupdf

# 1. Verify exact conditional Poisson solver equivalence (< 1e-7 vs. unconditional IRLS)
python scripts/analyze.py --self-test

# 2. Run all primary, modifier, daily, and sensitivity models + Table 1
python scripts/analyze.py

# 3. Run negative-control morning placebo check
python scripts/run_placebo_and_polish.py

# 4. Regenerate Figure 1, preprint PDF, and standalone HTML webpage
python scripts/make_figures.py
python scripts/build_manuscript_pdf.py
python scripts/build_manuscript_html.py
```

---

## How to Cite

> Buckland DM. *Acute Cardiovascular, Cerebrovascular, and Behavioral Emergency Medical Services Activations During Major U.S. Professional Sporting Events: A Multi-City Time-Stratified Case-Crossover Analysis.* Zenodo. 2026. doi: [10.5281/zenodo.25467017](https://doi.org/10.5281/zenodo.25467017).

Machine-readable citation metadata is provided in [CITATION.cff](CITATION.cff).

---

## Artificial Intelligence Disclosure

An AI coding and research assistant (Antigravity / Gemini) assisted with literature verification, municipal portal auditing, Python ingestion and analysis pipelines, anomaly remediation, figure/PDF/HTML generation, and prose editing under human supervision. See the **Artificial Intelligence Disclosure** section of the manuscript for full details.

## License

* **Code & Scripts:** MIT License (see [LICENSE](LICENSE)).
* **Manuscript Text & Figures:** Released by the author for public preprint review (CC BY 4.0 recommended if archiving via Zenodo).
* **Underlying Municipal Data:** Publicly released open-data archives governed by each city's respective open-data terms.

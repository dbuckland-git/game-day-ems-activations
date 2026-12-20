# Phase 3 Statistical Modeling Results Summary

*Generated:* `2026-12-18T17:14:04.980320+00:00`  
*Convergence / finiteness warnings:* `1`

---

## 1. Co-Primary Salience Tiers (Primary Hourly Cohort: NYC + Cincinnati + Minneapolis)

### All Big-4 Games (`window_state`: Pre-game `-2h`, In-game, Post-game `0–4h`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | phi | NYC IRR | Cincy IRR | Mpls IRR | Het p | I² | PM-HKSJ RE IRR (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cardiac_chest_pain` | `pre_2h` | 0.980 (0.971–0.989) | 0.0000 | 0.0001 | 1.05 | 0.977 (0.968–0.987) | 1.033 (0.981–1.087) | 1.014 (0.960–1.071) | 0.0858 | 65.7% | 0.999 (0.929–1.074) |
| `cardiac_chest_pain` | `in_game` | 0.973 (0.965–0.981) | 0.0000 | 0.0000 | 1.05 | 0.972 (0.964–0.981) | 0.971 (0.928–1.017) | 0.998 (0.953–1.046) | 0.5197 | 0.0% | 0.973 (0.956–0.991) |
| `cardiac_chest_pain` | `post_0_4h` | 0.981 (0.973–0.989) | 0.0000 | 0.0001 | 1.05 | 0.979 (0.971–0.988) | 1.022 (0.975–1.070) | 1.007 (0.962–1.054) | 0.1745 | 53.7% | 0.993 (0.941–1.048) |
| `cardiac_arrest` | `pre_2h` | 0.990 (0.969–1.011) | 0.3511 | 0.5925 | 1.03 | 0.991 (0.970–1.012) | 0.963 (0.837–1.109) | NA | 0.6285 | 0.0% | 0.990 (0.862–1.137) |
| `cardiac_arrest` | `in_game` | 0.975 (0.957–0.994) | 0.0096 | 0.0324 | 1.03 | 0.975 (0.956–0.994) | 0.994 (0.881–1.122) | NA | 0.6151 | 0.0% | 0.975 (0.862–1.103) |
| `cardiac_arrest` | `post_0_4h` | 0.972 (0.952–0.992) | 0.0068 | 0.0287 | 1.03 | 0.972 (0.952–0.993) | 0.960 (0.838–1.100) | NA | 0.7978 | 0.0% | 0.972 (0.851–1.110) |
| `stroke_cva` | `pre_2h` | 0.982 (0.963–1.001) | 0.0630 | 0.1582 | 1.01 | 0.978 (0.958–0.998) | 0.978 (0.873–1.095) | 1.166 (1.027–1.324) | 0.0448 | 72.1% | 1.026 (0.808–1.302) |
| `stroke_cva` | `in_game` | 0.977 (0.960–0.994) | 0.0080 | 0.0287 | 1.01 | 0.976 (0.959–0.993) | 0.950 (0.854–1.056) | 1.040 (0.924–1.169) | 0.7378 | 0.0% | 0.976 (0.940–1.014) |
| `stroke_cva` | `post_0_4h` | 0.989 (0.969–1.010) | 0.3015 | 0.5427 | 1.01 | 0.987 (0.966–1.008) | 1.021 (0.903–1.156) | 1.036 (0.910–1.179) | 0.7549 | 0.0% | 0.989 (0.945–1.035) |
| `trauma_intox_control` | `pre_2h` | 0.998 (0.991–1.004) | 0.5088 | 0.7118 | 1.33 | 0.997 (0.991–1.004) | 1.035 (0.997–1.076) | 0.947 (0.880–1.019) | 0.0906 | 64.0% | 1.000 (0.907–1.102) |
| `trauma_intox_control` | `in_game` | 0.993 (0.986–1.000) | 0.0604 | 0.1582 | 1.33 | 0.993 (0.986–1.000) | 1.001 (0.969–1.034) | 0.955 (0.895–1.019) | 0.3217 | 0.0% | 0.993 (0.978–1.008) |
| `trauma_intox_control` | `post_0_4h` | 0.995 (0.987–1.002) | 0.1754 | 0.3642 | 1.33 | 0.994 (0.986–1.002) | 1.018 (0.983–1.054) | 1.052 (0.982–1.128) | 0.0499 | 51.8% | 1.008 (0.951–1.067) |
| `low_acuity_control` | `pre_2h` | 0.989 (0.981–0.997) | 0.0047 | 0.0230 | 1.13 | 0.988 (0.980–0.996) | 1.028 (0.994–1.063) | NA | 0.0097 | 81.0% | 1.004 (0.781–1.292) |
| `low_acuity_control` | `in_game` | 0.990 (0.982–0.997) | 0.0080 | 0.0287 | 1.13 | 0.990 (0.982–0.998) | 0.980 (0.952–1.008) | NA | 0.1927 | 0.0% | 0.989 (0.941–1.039) |
| `low_acuity_control` | `post_0_4h` | 0.993 (0.986–1.001) | 0.0677 | 0.1588 | 1.13 | 0.993 (0.986–1.001) | 0.992 (0.961–1.024) | NA | 0.9707 | 0.0% | 0.993 (0.947–1.042) |
| `all_ems` | `pre_2h` | 0.991 (0.987–0.995) | 0.0000 | 0.0001 | 1.42 | 0.990 (0.986–0.994) | 1.017 (1.002–1.032) | 1.002 (0.978–1.026) | 0.0025 | 83.3% | 1.001 (0.967–1.037) |
| `all_ems` | `in_game` | 0.989 (0.984–0.993) | 0.0000 | 0.0000 | 1.42 | 0.989 (0.984–0.993) | 0.985 (0.973–0.998) | 0.992 (0.972–1.012) | 0.0456 | 0.0% | 0.988 (0.979–0.997) |
| `all_ems` | `post_0_4h` | 0.992 (0.987–0.996) | 0.0003 | 0.0019 | 1.42 | 0.991 (0.986–0.996) | 1.018 (1.004–1.032) | 0.994 (0.974–1.015) | 0.0006 | 84.5% | 1.001 (0.964–1.038) |

### NFL Games (`nfl_in_game`, `nfl_post_only`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | phi | NYC IRR | Cincy IRR | Mpls IRR | Het p | I² | PM-HKSJ RE IRR (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cardiac_chest_pain` | `nfl_in_game` | 0.977 (0.954–1.001) | 0.0644 | 0.1582 | 1.05 | 0.980 (0.956–1.005) | 0.869 (0.778–0.971) | 0.988 (0.850–1.148) | 0.0473 | 54.1% | 0.951 (0.808–1.120) |
| `cardiac_chest_pain` | `nfl_post_only` | 0.996 (0.969–1.023) | 0.7719 | 0.9244 | 1.05 | 0.991 (0.964–1.020) | 1.099 (0.984–1.227) | 1.056 (0.910–1.225) | 0.1234 | 45.7% | 1.022 (0.896–1.166) |
| `cardiac_arrest` | `nfl_in_game` | 1.000 (0.945–1.058) | 0.9992 | 0.9992 | 1.03 | 0.993 (0.938–1.052) | 1.224 (0.898–1.667) | NA | 0.1794 | 40.8% | 1.041 (0.345–3.141) |
| `cardiac_arrest` | `nfl_post_only` | 1.001 (0.944–1.061) | 0.9813 | 0.9992 | 1.03 | 1.000 (0.941–1.061) | 1.005 (0.747–1.353) | NA | 0.8795 | 0.0% | 1.000 (0.683–1.463) |
| `stroke_cva` | `nfl_in_game` | 0.974 (0.927–1.023) | 0.2971 | 0.5427 | 1.01 | 0.975 (0.926–1.026) | 0.774 (0.601–0.997) | 1.346 (0.988–1.833) | 0.0587 | 72.9% | 0.993 (0.518–1.904) |
| `stroke_cva` | `nfl_post_only` | 0.996 (0.939–1.057) | 0.8975 | 0.9548 | 1.01 | 0.999 (0.939–1.061) | 0.827 (0.608–1.125) | 1.177 (0.871–1.590) | 0.5357 | 22.5% | 0.995 (0.728–1.361) |
| `trauma_intox_control` | `nfl_in_game` | 0.988 (0.970–1.006) | 0.1835 | 0.3669 | 1.33 | 0.987 (0.969–1.006) | 1.017 (0.923–1.121) | 0.738 (0.578–0.942) | 0.0491 | 65.7% | 0.933 (0.629–1.384) |
| `trauma_intox_control` | `nfl_post_only` | 1.003 (0.982–1.024) | 0.8022 | 0.9244 | 1.33 | 0.999 (0.978–1.020) | 1.162 (1.048–1.289) | 1.132 (0.925–1.386) | 0.0071 | 78.4% | 1.072 (0.861–1.335) |
| `low_acuity_control` | `nfl_in_game` | 1.009 (0.988–1.032) | 0.4013 | 0.6371 | 1.13 | 1.010 (0.987–1.033) | 0.999 (0.931–1.072) | NA | 0.7615 | 0.0% | 1.009 (0.877–1.160) |
| `low_acuity_control` | `nfl_post_only` | 1.004 (0.985–1.024) | 0.6551 | 0.8446 | 1.13 | 1.005 (0.985–1.025) | 0.996 (0.917–1.081) | NA | 0.8468 | 0.0% | 1.004 (0.884–1.141) |
| `all_ems` | `nfl_in_game` | 0.994 (0.983–1.006) | 0.3450 | 0.5925 | 1.42 | 0.994 (0.982–1.006) | 1.008 (0.973–1.044) | 0.914 (0.849–0.985) | 0.0466 | 63.4% | 0.980 (0.871–1.102) |
| `all_ems` | `nfl_post_only` | 1.005 (0.993–1.017) | 0.4503 | 0.6572 | 1.42 | 1.002 (0.989–1.015) | 1.059 (1.021–1.099) | 1.038 (0.970–1.111) | 0.0197 | 76.3% | 1.027 (0.951–1.109) |

### Postseason / Playoff Games (`playoff_in_game`, `playoff_post_only`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | phi | NYC IRR | Cincy IRR | Mpls IRR | Het p | I² | PM-HKSJ RE IRR (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cardiac_chest_pain` | `playoff_in_game` | 0.971 (0.953–0.989) | 0.0015 | 0.0092 | 1.05 | 0.970 (0.952–0.988) | 1.026 (0.761–1.383) | 1.027 (0.882–1.194) | 0.8178 | 0.0% | 0.971 (0.932–1.010) |
| `cardiac_chest_pain` | `playoff_post_only` | 0.998 (0.980–1.015) | 0.8006 | 0.9244 | 1.05 | 0.999 (0.981–1.016) | 0.995 (0.661–1.497) | 0.862 (0.722–1.029) | 0.1737 | 24.1% | 0.980 (0.845–1.137) |
| `cardiac_arrest` | `playoff_in_game` | 0.939 (0.897–0.983) | 0.0076 | 0.0287 | 1.03 | 0.938 (0.896–0.983) | 1.671 (0.567–4.928) | NA | 0.2956 | 8.4% | 0.962 (0.216–4.288) |
| `cardiac_arrest` | `playoff_post_only` | 0.951 (0.905–1.000) | 0.0478 | 0.1362 | 1.03 | 0.951 (0.905–1.000) | 0.750 (0.284–1.979) | NA | 0.6309 | 0.0% | 0.951 (0.689–1.313) |
| `stroke_cva` | `playoff_in_game` | 1.003 (0.958–1.050) | 0.8953 | 0.9548 | 1.01 | 0.999 (0.954–1.047) | 1.176 (0.576–2.404) | 1.245 (0.839–1.846) | 0.6515 | 0.0% | 1.003 (0.907–1.109) |
| `stroke_cva` | `playoff_post_only` | 0.997 (0.947–1.050) | 0.9017 | 0.9548 | 1.01 | 0.996 (0.946–1.050) | 0.940 (0.422–2.094) | 0.965 (0.603–1.544) | 0.9414 | 0.0% | 0.996 (0.889–1.115) |
| `trauma_intox_control` | `playoff_in_game` | 0.987 (0.973–1.000) | 0.0479 | 0.1362 | 1.33 | 0.986 (0.973–1.000) | 0.973 (0.758–1.250) | 1.101 (0.878–1.380) | 0.5775 | 0.0% | 0.987 (0.958–1.016) |
| `trauma_intox_control` | `playoff_post_only` | 1.006 (0.992–1.020) | 0.4247 | 0.6371 | 1.33 | 1.005 (0.991–1.019) | 1.249 (0.930–1.677) | 0.965 (0.755–1.233) | 0.3090 | 8.7% | 1.014 (0.868–1.185) |
| `low_acuity_control` | `playoff_in_game` | 1.002 (0.987–1.016) | 0.8217 | 0.9244 | 1.13 | 1.002 (0.987–1.017) | 0.963 (0.739–1.256) | NA | 0.7655 | 0.0% | 1.002 (0.911–1.102) |
| `low_acuity_control` | `playoff_post_only` | 0.999 (0.985–1.014) | 0.9432 | 0.9795 | 1.13 | 0.999 (0.985–1.014) | 1.016 (0.763–1.353) | NA | 0.9050 | 0.0% | 0.999 (0.910–1.098) |
| `all_ems` | `playoff_in_game` | 0.988 (0.980–0.996) | 0.0035 | 0.0190 | 1.42 | 0.987 (0.979–0.996) | 1.038 (0.934–1.154) | 1.014 (0.946–1.087) | 0.5688 | 0.0% | 0.988 (0.970–1.006) |
| `all_ems` | `playoff_post_only` | 0.998 (0.989–1.007) | 0.6569 | 0.8446 | 1.42 | 0.998 (0.989–1.007) | 1.164 (1.050–1.289) | 0.918 (0.860–0.979) | 0.0004 | 86.8% | 1.016 (0.760–1.358) |

### National Super Bowl Broadcast (`sb_national_in_game`, `sb_national_post_only`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | phi | NYC IRR | Cincy IRR | Mpls IRR | Het p | I² | PM-HKSJ RE IRR (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cardiac_chest_pain` | `sb_national_in_game` | 0.945 (0.894–0.999) | 0.0452 | 0.1362 | 1.05 | 0.945 (0.893–1.001) | 1.042 (0.815–1.333) | 0.771 (0.531–1.122) | 0.3995 | 0.0% | 0.946 (0.838–1.067) |
| `cardiac_chest_pain` | `sb_national_post_only` | 0.990 (0.911–1.075) | 0.8070 | 0.9244 | 1.05 | 0.973 (0.893–1.061) | 1.307 (0.899–1.900) | 1.206 (0.814–1.788) | 0.2132 | 37.7% | 1.054 (0.730–1.521) |
| `cardiac_arrest` | `sb_national_in_game` | 0.922 (0.771–1.102) | 0.3709 | 0.6069 | 1.03 | 0.873 (0.728–1.047) | 2.997 (1.503–5.974) | NA | 0.0007 | 91.3% | 1.544 (0.001–3815.540) |
| `cardiac_arrest` | `sb_national_post_only` | 1.122 (0.914–1.376) | 0.2701 | 0.5209 | 1.03 | 1.146 (0.933–1.406) | 0.439 (0.063–3.049) | NA | 0.3343 | 0.0% | 1.134 (0.303–4.244) |
| `stroke_cva` | `sb_national_in_game` | 0.941 (0.785–1.129) | 0.5141 | 0.7118 | 1.01 | 0.950 (0.787–1.148) | 0.752 (0.340–1.665) | 1.041 (0.286–3.793) | 0.8508 | 0.0% | 0.940 (0.631–1.402) |
| `stroke_cva` | `sb_national_post_only` | 0.931 (0.730–1.187) | 0.5644 | 0.7620 | 1.01 | 0.973 (0.759–1.247) | 0.552 (0.154–1.980) | NE (0 events) | — | 0.0% | 0.953 (0.196–4.637) |
| `trauma_intox_control` | `sb_national_in_game` | 1.010 (0.948–1.075) | 0.7617 | 0.9244 | 1.33 | 1.006 (0.944–1.072) | 1.340 (0.933–1.926) | 0.360 (0.189–0.685) | 0.0031 | 83.6% | 0.822 (0.157–4.297) |
| `trauma_intox_control` | `sb_national_post_only` | 1.231 (1.167–1.297) | 0.0000 | 0.0000 | 1.33 | 1.228 (1.164–1.296) | 1.339 (0.941–1.906) | 1.362 (0.507–3.659) | 0.8815 | 0.0% | 1.231 (1.096–1.382) |
| `low_acuity_control` | `sb_national_in_game` | 0.952 (0.901–1.006) | 0.0831 | 0.1870 | 1.13 | 0.946 (0.893–1.001) | 1.140 (0.917–1.417) | NA | 0.1042 | 62.1% | 1.007 (0.329–3.081) |
| `low_acuity_control` | `sb_national_post_only` | 1.054 (0.988–1.124) | 0.1102 | 0.2380 | 1.13 | 1.052 (0.986–1.124) | 1.098 (0.783–1.539) | NA | 0.8105 | 0.0% | 1.054 (0.694–1.600) |
| `all_ems` | `sb_national_in_game` | 0.986 (0.952–1.021) | 0.4189 | 0.6371 | 1.42 | 0.982 (0.947–1.019) | 1.100 (1.002–1.208) | 0.855 (0.756–0.966) | 0.0044 | 81.2% | 0.978 (0.722–1.325) |
| `all_ems` | `sb_national_post_only` | 1.108 (1.075–1.142) | 0.0000 | 0.0000 | 1.42 | 1.107 (1.072–1.142) | 1.139 (0.996–1.303) | 1.107 (0.878–1.395) | 0.9205 | 0.0% | 1.108 (1.037–1.184) |

---

## 2. Pre-Specified Effect Modifiers (Pooled Hourly Models + Contrast Wald Tests)

### Post-Game Outcome (`win_only` vs `loss_only` vs `mixed`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |
|---|---|---:|---:|---:|---|
| `cardiac_chest_pain` | `win_only_post_0_4h` | 0.981 (0.971–0.991) | 0.0002 | 0.0015 | 1.000 (0.989–1.011; p=0.9781, q=0.9987) |
| `cardiac_chest_pain` | `loss_only_post_0_4h` | 0.981 (0.971–0.991) | 0.0003 | 0.0019 |  |
| `cardiac_chest_pain` | `mixed_outcome_post_0_4h` | 0.981 (0.969–0.992) | 0.0013 | 0.0070 |  |
| `cardiac_arrest` | `win_only_post_0_4h` | 0.965 (0.941–0.990) | 0.0060 | 0.0221 | 1.012 (0.983–1.041; p=0.4297, q=0.5602) |
| `cardiac_arrest` | `loss_only_post_0_4h` | 0.976 (0.951–1.002) | 0.0666 | 0.1522 |  |
| `cardiac_arrest` | `mixed_outcome_post_0_4h` | 0.977 (0.948–1.007) | 0.1375 | 0.2605 |  |
| `stroke_cva` | `win_only_post_0_4h` | 0.988 (0.963–1.015) | 0.3791 | 0.5055 | 0.998 (0.969–1.028; p=0.9027, q=0.9694) |
| `stroke_cva` | `loss_only_post_0_4h` | 0.986 (0.961–1.013) | 0.3097 | 0.4416 |  |
| `stroke_cva` | `mixed_outcome_post_0_4h` | 0.996 (0.965–1.028) | 0.8117 | 0.9061 |  |
| `trauma_intox_control` | `win_only_post_0_4h` | 1.000 (0.991–1.009) | 0.9564 | 0.9936 | 0.990 (0.980–0.999; p=0.0263, q=0.0747) |
| `trauma_intox_control` | `loss_only_post_0_4h` | 0.990 (0.981–0.999) | 0.0283 | 0.0769 |  |
| `trauma_intox_control` | `mixed_outcome_post_0_4h` | 0.994 (0.984–1.004) | 0.2625 | 0.3897 |  |
| `low_acuity_control` | `win_only_post_0_4h` | 0.995 (0.987–1.003) | 0.2476 | 0.3747 | 0.994 (0.986–1.003; p=0.1847, q=0.3093) |
| `low_acuity_control` | `loss_only_post_0_4h` | 0.990 (0.981–0.998) | 0.0215 | 0.0673 |  |
| `low_acuity_control` | `mixed_outcome_post_0_4h` | 0.996 (0.986–1.006) | 0.4294 | 0.5602 |  |
| `all_ems` | `win_only_post_0_4h` | 0.994 (0.989–1.000) | 0.0361 | 0.0945 | 0.994 (0.989–1.000; p=0.0346, q=0.0923) |
| `all_ems` | `loss_only_post_0_4h` | 0.989 (0.984–0.994) | 0.0000 | 0.0003 |  |
| `all_ems` | `mixed_outcome_post_0_4h` | 0.992 (0.986–0.998) | 0.0128 | 0.0409 |  |

### Playoff Post-Game Outcome (`playoff_win` vs `playoff_loss`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |
|---|---|---:|---:|---:|---|
| `cardiac_chest_pain` | `playoff_win_only_post_0_4h` | 0.982 (0.956–1.008) | 0.1746 | 0.3029 | 1.037 (1.004–1.071; p=0.0262, q=0.0747) |
| `cardiac_chest_pain` | `playoff_loss_only_post_0_4h` | 1.018 (0.994–1.044) | 0.1475 | 0.2689 |  |
| `cardiac_arrest` | `playoff_win_only_post_0_4h` | 0.930 (0.856–1.010) | 0.0858 | 0.1764 | 1.031 (0.934–1.137; p=0.5467, q=0.6786) |
| `cardiac_arrest` | `playoff_loss_only_post_0_4h` | 0.959 (0.893–1.030) | 0.2469 | 0.3747 |  |
| `stroke_cva` | `playoff_win_only_post_0_4h` | 1.028 (0.947–1.116) | 0.5065 | 0.6342 | 0.916 (0.826–1.016; p=0.0976, q=0.1926) |
| `stroke_cva` | `playoff_loss_only_post_0_4h` | 0.942 (0.872–1.017) | 0.1285 | 0.2466 |  |
| `trauma_intox_control` | `playoff_win_only_post_0_4h` | 1.009 (0.989–1.030) | 0.3730 | 0.5020 | 1.001 (0.976–1.027; p=0.9312, q=0.9788) |
| `trauma_intox_control` | `playoff_loss_only_post_0_4h` | 1.010 (0.989–1.032) | 0.3427 | 0.4726 |  |
| `low_acuity_control` | `playoff_win_only_post_0_4h` | 1.008 (0.987–1.029) | 0.4549 | 0.5840 | 0.981 (0.954–1.009; p=0.1779, q=0.3049) |
| `low_acuity_control` | `playoff_loss_only_post_0_4h` | 0.989 (0.966–1.011) | 0.3231 | 0.4517 |  |
| `all_ems` | `playoff_win_only_post_0_4h` | 0.999 (0.988–1.010) | 0.7953 | 0.9017 | 1.000 (0.985–1.016; p=0.9989, q=0.9989) |
| `all_ems` | `playoff_loss_only_post_0_4h` | 0.999 (0.985–1.012) | 0.8342 | 0.9198 |  |

### Game Location (`home_only` vs `away_only` in-game)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |
|---|---|---:|---:|---:|---|
| `cardiac_chest_pain` | `home_only_in_game` | 0.969 (0.959–0.978) | 0.0000 | 0.0000 | 0.991 (0.982–1.000; p=0.0452, q=0.1122) |
| `cardiac_chest_pain` | `away_only_in_game` | 0.978 (0.969–0.987) | 0.0000 | 0.0000 |  |
| `cardiac_chest_pain` | `both_home_away_in_game` | 0.966 (0.955–0.976) | 0.0000 | 0.0000 |  |
| `cardiac_arrest` | `home_only_in_game` | 0.980 (0.958–1.002) | 0.0756 | 0.1650 | 1.011 (0.988–1.035; p=0.3565, q=0.4843) |
| `cardiac_arrest` | `away_only_in_game` | 0.969 (0.948–0.991) | 0.0062 | 0.0224 |  |
| `cardiac_arrest` | `both_home_away_in_game` | 0.960 (0.935–0.985) | 0.0022 | 0.0114 |  |
| `stroke_cva` | `home_only_in_game` | 0.959 (0.940–0.979) | 0.0001 | 0.0006 | 0.974 (0.952–0.996; p=0.0237, q=0.0710) |
| `stroke_cva` | `away_only_in_game` | 0.985 (0.965–1.006) | 0.1650 | 0.2897 |  |
| `stroke_cva` | `both_home_away_in_game` | 0.995 (0.970–1.020) | 0.6826 | 0.8124 |  |
| `trauma_intox_control` | `home_only_in_game` | 0.994 (0.987–1.002) | 0.1558 | 0.2804 | 1.001 (0.994–1.008; p=0.7771, q=0.8882) |
| `trauma_intox_control` | `away_only_in_game` | 0.994 (0.986–1.001) | 0.0976 | 0.1926 |  |
| `trauma_intox_control` | `both_home_away_in_game` | 0.999 (0.991–1.008) | 0.8826 | 0.9629 |  |
| `low_acuity_control` | `home_only_in_game` | 0.992 (0.983–1.001) | 0.0847 | 0.1764 | 1.004 (0.996–1.012; p=0.3024, q=0.4355) |
| `low_acuity_control` | `away_only_in_game` | 0.988 (0.980–0.996) | 0.0036 | 0.0154 |  |
| `low_acuity_control` | `both_home_away_in_game` | 0.985 (0.975–0.994) | 0.0018 | 0.0095 |  |
| `all_ems` | `home_only_in_game` | 0.989 (0.984–0.994) | 0.0000 | 0.0001 | 1.001 (0.997–1.005; p=0.7519, q=0.8792) |
| `all_ems` | `away_only_in_game` | 0.988 (0.984–0.993) | 0.0000 | 0.0000 |  |
| `all_ems` | `both_home_away_in_game` | 0.990 (0.985–0.995) | 0.0002 | 0.0015 |  |

### Game Closeness (`close` vs `nonclose`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |
|---|---|---:|---:|---:|---|
| `cardiac_chest_pain` | `close_in_game` | 0.972 (0.963–0.981) | 0.0000 | 0.0000 | 1.000 (0.992–1.008; p=0.9756, q=0.9987) |
| `cardiac_chest_pain` | `nonclose_in_game` | 0.972 (0.963–0.981) | 0.0000 | 0.0000 |  |
| `cardiac_chest_pain` | `close_post_only` | 0.977 (0.968–0.986) | 0.0000 | 0.0000 |  |
| `cardiac_chest_pain` | `nonclose_post_only` | 0.985 (0.976–0.995) | 0.0029 | 0.0134 |  |
| `cardiac_arrest` | `close_in_game` | 0.971 (0.950–0.991) | 0.0053 | 0.0199 | 0.998 (0.979–1.017; p=0.8368, q=0.9198) |
| `cardiac_arrest` | `nonclose_in_game` | 0.972 (0.952–0.993) | 0.0087 | 0.0295 |  |
| `cardiac_arrest` | `close_post_only` | 0.966 (0.944–0.989) | 0.0036 | 0.0154 |  |
| `cardiac_arrest` | `nonclose_post_only` | 0.978 (0.954–1.003) | 0.0794 | 0.1707 |  |
| `stroke_cva` | `close_in_game` | 0.981 (0.962–1.001) | 0.0604 | 0.1449 | 1.010 (0.992–1.030; p=0.2827, q=0.4154) |
| `stroke_cva` | `nonclose_in_game` | 0.971 (0.953–0.990) | 0.0032 | 0.0142 |  |
| `stroke_cva` | `close_post_only` | 0.993 (0.969–1.017) | 0.5585 | 0.6820 |  |
| `stroke_cva` | `nonclose_post_only` | 0.985 (0.961–1.010) | 0.2366 | 0.3664 |  |
| `trauma_intox_control` | `close_in_game` | 0.993 (0.986–1.001) | 0.0741 | 0.1641 | 0.997 (0.991–1.002; p=0.2498, q=0.3747) |
| `trauma_intox_control` | `nonclose_in_game` | 0.996 (0.989–1.004) | 0.3446 | 0.4726 |  |
| `trauma_intox_control` | `close_post_only` | 0.995 (0.986–1.003) | 0.1997 | 0.3305 |  |
| `trauma_intox_control` | `nonclose_post_only` | 0.995 (0.986–1.004) | 0.2911 | 0.4234 |  |
| `low_acuity_control` | `close_in_game` | 0.989 (0.981–0.997) | 0.0088 | 0.0295 | 1.000 (0.993–1.006; p=0.9848, q=0.9987) |
| `low_acuity_control` | `nonclose_in_game` | 0.989 (0.981–0.997) | 0.0082 | 0.0288 |  |
| `low_acuity_control` | `close_post_only` | 0.993 (0.985–1.001) | 0.1035 | 0.2015 |  |
| `low_acuity_control` | `nonclose_post_only` | 0.993 (0.985–1.001) | 0.0940 | 0.1907 |  |
| `all_ems` | `close_in_game` | 0.987 (0.983–0.992) | 0.0000 | 0.0000 | 0.997 (0.993–1.000; p=0.0843, q=0.1764) |
| `all_ems` | `nonclose_in_game` | 0.990 (0.986–0.995) | 0.0000 | 0.0003 |  |
| `all_ems` | `close_post_only` | 0.991 (0.986–0.996) | 0.0004 | 0.0026 |  |
| `all_ems` | `nonclose_post_only` | 0.992 (0.987–0.998) | 0.0046 | 0.0177 |  |

### Overtime / Extra Innings (`ot_in_game` vs `non_ot_in_game`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |
|---|---|---:|---:|---:|---|
| `cardiac_chest_pain` | `ot_in_game` | 0.973 (0.961–0.985) | 0.0000 | 0.0001 | 1.001 (0.990–1.011; p=0.9002, q=0.9694) |
| `cardiac_chest_pain` | `non_ot_in_game` | 0.972 (0.964–0.980) | 0.0000 | 0.0000 |  |
| `cardiac_arrest` | `ot_in_game` | 0.972 (0.944–1.001) | 0.0596 | 0.1449 | 1.001 (0.975–1.027; p=0.9591, q=0.9936) |
| `cardiac_arrest` | `non_ot_in_game` | 0.972 (0.953–0.990) | 0.0029 | 0.0134 |  |
| `stroke_cva` | `ot_in_game` | 0.968 (0.942–0.996) | 0.0227 | 0.0695 | 0.991 (0.966–1.016; p=0.4738, q=0.5985) |
| `stroke_cva` | `non_ot_in_game` | 0.978 (0.961–0.995) | 0.0104 | 0.0341 |  |
| `trauma_intox_control` | `ot_in_game` | 0.994 (0.985–1.003) | 0.2082 | 0.3406 | 0.999 (0.991–1.006; p=0.7576, q=0.8792) |
| `trauma_intox_control` | `non_ot_in_game` | 0.995 (0.988–1.002) | 0.1614 | 0.2870 |  |
| `low_acuity_control` | `ot_in_game` | 0.989 (0.978–1.001) | 0.0628 | 0.1482 | 1.001 (0.992–1.009; p=0.9088, q=0.9694) |
| `low_acuity_control` | `non_ot_in_game` | 0.989 (0.981–0.996) | 0.0038 | 0.0156 |  |
| `all_ems` | `ot_in_game` | 0.987 (0.981–0.992) | 0.0000 | 0.0001 | 0.997 (0.993–1.002; p=0.2315, q=0.3623) |
| `all_ems` | `non_ot_in_game` | 0.989 (0.985–0.994) | 0.0000 | 0.0000 |  |

### Individual League In-Game (`NFL`, `MLB`, `NBA`, `NHL`)

| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |
|---|---|---:|---:|---:|---|
| `cardiac_chest_pain` | `nfl_in_game` | 0.986 (0.965–1.009) | 0.2267 | 0.3622 | — |
| `cardiac_chest_pain` | `mlb_in_game` | 0.977 (0.969–0.986) | 0.0000 | 0.0000 |  |
| `cardiac_chest_pain` | `nba_in_game` | 0.979 (0.969–0.989) | 0.0001 | 0.0005 |  |
| `cardiac_chest_pain` | `nhl_in_game` | 0.983 (0.973–0.993) | 0.0006 | 0.0035 |  |
| `cardiac_arrest` | `nfl_in_game` | 1.007 (0.954–1.062) | 0.8017 | 0.9019 | — |
| `cardiac_arrest` | `mlb_in_game` | 0.976 (0.954–0.997) | 0.0270 | 0.0747 |  |
| `cardiac_arrest` | `nba_in_game` | 0.972 (0.949–0.997) | 0.0265 | 0.0747 |  |
| `cardiac_arrest` | `nhl_in_game` | 0.976 (0.953–0.999) | 0.0447 | 0.1122 |  |
| `stroke_cva` | `nfl_in_game` | 0.983 (0.938–1.029) | 0.4583 | 0.5840 | — |
| `stroke_cva` | `mlb_in_game` | 0.987 (0.968–1.008) | 0.2205 | 0.3567 |  |
| `stroke_cva` | `nba_in_game` | 0.963 (0.940–0.987) | 0.0024 | 0.0119 |  |
| `stroke_cva` | `nhl_in_game` | 0.991 (0.969–1.014) | 0.4318 | 0.5602 |  |
| `trauma_intox_control` | `nfl_in_game` | 0.988 (0.972–1.004) | 0.1474 | 0.2689 | — |
| `trauma_intox_control` | `mlb_in_game` | 0.995 (0.988–1.002) | 0.1413 | 0.2642 |  |
| `trauma_intox_control` | `nba_in_game` | 0.999 (0.991–1.006) | 0.7111 | 0.8393 |  |
| `trauma_intox_control` | `nhl_in_game` | 1.001 (0.994–1.009) | 0.7632 | 0.8792 |  |
| `low_acuity_control` | `nfl_in_game` | 1.013 (0.992–1.033) | 0.2289 | 0.3622 | — |
| `low_acuity_control` | `mlb_in_game` | 0.993 (0.986–1.000) | 0.0653 | 0.1517 |  |
| `low_acuity_control` | `nba_in_game` | 0.986 (0.976–0.996) | 0.0046 | 0.0177 |  |
| `low_acuity_control` | `nhl_in_game` | 0.994 (0.985–1.003) | 0.1846 | 0.3093 |  |
| `all_ems` | `nfl_in_game` | 0.997 (0.987–1.007) | 0.5636 | 0.6820 | — |
| `all_ems` | `mlb_in_game` | 0.993 (0.988–0.997) | 0.0009 | 0.0053 |  |
| `all_ems` | `nba_in_game` | 0.990 (0.985–0.995) | 0.0000 | 0.0004 |  |
| `all_ems` | `nhl_in_game` | 0.995 (0.991–1.000) | 0.0415 | 0.1066 |  |

---

## 3. 4-City Daily Cohort Results (NYC + Cincinnati + Minneapolis + Milwaukee)

### `daily_all_big4`

| Outcome | Term | Pooled IRR (95% CI) | p | Milwaukee IRR | Het p |
|---|---|---:|---:|---:|---:|
| `cardiac_chest_pain` | `any_game_day` | 0.988 (0.972–1.004) | 0.1347 | 0.997 (0.973–1.022) | 0.7655 |
| `cardiac_chest_pain` | `any_next_day` | 0.989 (0.970–1.008) | 0.2658 | 0.974 (0.935–1.015) | 0.8422 |
| `cardiac_arrest` | `any_game_day` | 0.972 (0.947–0.997) | 0.0301 | 0.974 (0.928–1.022) | 0.8226 |
| `cardiac_arrest` | `any_next_day` | 1.014 (0.985–1.043) | 0.3493 | 1.058 (0.992–1.127) | 0.3599 |
| `stroke_cva` | `any_game_day` | 0.991 (0.974–1.008) | 0.2907 | 0.980 (0.920–1.044) | 0.8908 |
| `stroke_cva` | `any_next_day` | 0.999 (0.982–1.017) | 0.9310 | 0.977 (0.913–1.044) | 0.0367 |
| `trauma_intox_control` | `any_game_day` | 1.008 (0.997–1.020) | 0.1624 | 1.021 (0.997–1.046) | 0.2413 |
| `trauma_intox_control` | `any_next_day` | 1.020 (1.006–1.033) | 0.0037 | 0.995 (0.960–1.031) | 0.4766 |
| `low_acuity_control` | `any_game_day` | 0.989 (0.963–1.015) | 0.4108 | 1.001 (0.978–1.025) | 0.4588 |
| `low_acuity_control` | `any_next_day` | 0.983 (0.953–1.014) | 0.2842 | 0.980 (0.945–1.015) | 0.9233 |
| `all_ems` | `any_game_day` | 0.998 (0.988–1.007) | 0.5945 | 1.005 (0.993–1.018) | 0.5281 |
| `all_ems` | `any_next_day` | 0.999 (0.989–1.010) | 0.9056 | 0.985 (0.957–1.013) | 0.7162 |

### `daily_nfl`

| Outcome | Term | Pooled IRR (95% CI) | p | Milwaukee IRR | Het p |
|---|---|---:|---:|---:|---:|
| `cardiac_chest_pain` | `nfl_day` | 0.996 (0.972–1.019) | 0.7124 | 0.979 (0.918–1.044) | 0.1685 |
| `cardiac_chest_pain` | `nfl_next_day` | 1.001 (0.979–1.024) | 0.9462 | 0.984 (0.928–1.043) | 0.9041 |
| `cardiac_arrest` | `nfl_day` | 0.992 (0.953–1.031) | 0.6722 | 0.974 (0.856–1.108) | 0.8894 |
| `cardiac_arrest` | `nfl_next_day` | 1.012 (0.975–1.050) | 0.5345 | 1.103 (0.955–1.274) | 0.5655 |
| `stroke_cva` | `nfl_day` | 0.990 (0.959–1.022) | 0.5377 | 0.932 (0.783–1.110) | 0.3383 |
| `stroke_cva` | `nfl_next_day` | 1.007 (0.974–1.041) | 0.6720 | 1.052 (0.910–1.217) | 0.6424 |
| `trauma_intox_control` | `nfl_day` | 1.009 (0.988–1.030) | 0.4141 | 1.053 (0.992–1.117) | 0.1731 |
| `trauma_intox_control` | `nfl_next_day` | 1.017 (0.994–1.041) | 0.1396 | 0.980 (0.921–1.042) | 0.1680 |
| `low_acuity_control` | `nfl_day` | 1.003 (0.972–1.035) | 0.8439 | 0.993 (0.952–1.037) | 0.4357 |
| `low_acuity_control` | `nfl_next_day` | 0.985 (0.957–1.014) | 0.3167 | 1.022 (0.977–1.070) | 0.0950 |
| `all_ems` | `nfl_day` | 1.004 (0.990–1.019) | 0.5658 | 1.006 (0.984–1.028) | 0.9640 |
| `all_ems` | `nfl_next_day` | 1.003 (0.989–1.017) | 0.6601 | 1.006 (0.981–1.031) | 0.6989 |

### `daily_playoffs`

| Outcome | Term | Pooled IRR (95% CI) | p | Milwaukee IRR | Het p |
|---|---|---:|---:|---:|---:|
| `cardiac_chest_pain` | `playoff_day` | 0.982 (0.963–1.002) | 0.0725 | 1.000 (0.951–1.052) | 0.5687 |
| `cardiac_chest_pain` | `playoff_next_day` | 0.994 (0.973–1.015) | 0.5858 | 0.965 (0.909–1.025) | 0.5130 |
| `cardiac_arrest` | `playoff_day` | 0.950 (0.919–0.981) | 0.0020 | 0.917 (0.821–1.024) | 0.6808 |
| `cardiac_arrest` | `playoff_next_day` | 1.015 (0.983–1.049) | 0.3591 | 1.046 (0.904–1.210) | 0.6538 |
| `stroke_cva` | `playoff_day` | 0.983 (0.960–1.008) | 0.1793 | 0.991 (0.841–1.169) | 0.6110 |
| `stroke_cva` | `playoff_next_day` | 0.997 (0.974–1.020) | 0.7753 | 0.876 (0.738–1.041) | 0.3974 |
| `trauma_intox_control` | `playoff_day` | 1.007 (0.991–1.024) | 0.3874 | 1.007 (0.950–1.068) | 0.7558 |
| `trauma_intox_control` | `playoff_next_day` | 1.019 (1.004–1.036) | 0.0164 | 0.987 (0.932–1.044) | 0.0504 |
| `low_acuity_control` | `playoff_day` | 0.988 (0.962–1.016) | 0.3979 | 1.002 (0.964–1.041) | 0.9079 |
| `low_acuity_control` | `playoff_next_day` | 0.980 (0.951–1.009) | 0.1787 | 0.952 (0.902–1.005) | 0.0501 |
| `all_ems` | `playoff_day` | 0.994 (0.982–1.006) | 0.3053 | 0.993 (0.971–1.016) | 0.8758 |
| `all_ems` | `playoff_next_day` | 0.998 (0.986–1.010) | 0.7375 | 0.969 (0.943–0.997) | 0.0950 |

### `daily_super_bowl`

| Outcome | Term | Pooled IRR (95% CI) | p | Milwaukee IRR | Het p |
|---|---|---:|---:|---:|---:|
| `cardiac_chest_pain` | `sb_national_day` | 0.989 (0.948–1.031) | 0.5960 | 1.074 (0.815–1.414) | 0.9155 |
| `cardiac_chest_pain` | `sb_national_next_day` | 1.024 (0.976–1.076) | 0.3335 | 0.940 (0.820–1.079) | 0.3903 |
| `cardiac_arrest` | `sb_national_day` | 0.952 (0.833–1.087) | 0.4661 | 0.847 (0.580–1.238) | 0.7067 |
| `cardiac_arrest` | `sb_national_next_day` | 1.028 (0.963–1.097) | 0.4122 | 0.873 (0.539–1.412) | 0.3557 |
| `stroke_cva` | `sb_national_day` | 0.949 (0.878–1.025) | 0.1839 | 0.678 (0.367–1.253) | 0.3131 |
| `stroke_cva` | `sb_national_next_day` | 1.020 (0.927–1.123) | 0.6838 | 0.914 (0.657–1.271) | 0.4480 |
| `trauma_intox_control` | `sb_national_day` | 1.029 (0.995–1.065) | 0.0973 | 0.857 (0.790–0.928) | 0.0002 |
| `trauma_intox_control` | `sb_national_next_day` | 1.104 (1.031–1.181) | 0.0044 | 1.217 (1.054–1.406) | 0.3014 |
| `low_acuity_control` | `sb_national_day` | 1.007 (0.972–1.044) | 0.6937 | 0.905 (0.748–1.095) | 0.2780 |
| `low_acuity_control` | `sb_national_next_day` | 1.034 (0.992–1.078) | 0.1117 | 0.963 (0.857–1.082) | 0.3522 |
| `all_ems` | `sb_national_day` | 1.007 (0.985–1.029) | 0.5313 | 0.997 (0.899–1.105) | 0.2776 |
| `all_ems` | `sb_national_next_day` | 1.058 (1.022–1.096) | 0.0014 | 1.075 (1.000–1.156) | 0.1344 |

### `daily_win_loss`

| Outcome | Term | Pooled IRR (95% CI) | p | Milwaukee IRR | Het p |
|---|---|---:|---:|---:|---:|
| `cardiac_chest_pain` | `win_only_day` | 0.986 (0.969–1.003) | 0.1149 | 1.006 (0.975–1.038) | 0.1195 |
| `cardiac_chest_pain` | `loss_only_day` | 0.988 (0.971–1.005) | 0.1696 | 0.988 (0.963–1.015) | 0.1022 |
| `cardiac_chest_pain` | `win_only_next_day` | 0.988 (0.970–1.007) | 0.2090 | 0.969 (0.926–1.014) | 0.5874 |
| `cardiac_chest_pain` | `loss_only_next_day` | 0.992 (0.973–1.011) | 0.3841 | 0.981 (0.944–1.019) | 0.8338 |
| `cardiac_arrest` | `win_only_day` | 0.976 (0.950–1.004) | 0.0915 | 0.981 (0.927–1.037) | 0.8700 |
| `cardiac_arrest` | `loss_only_day` | 0.971 (0.943–0.999) | 0.0431 | 0.964 (0.905–1.028) | 0.5655 |
| `cardiac_arrest` | `win_only_next_day` | 1.019 (0.990–1.048) | 0.2092 | 1.060 (0.990–1.136) | 0.4849 |
| `cardiac_arrest` | `loss_only_next_day` | 1.010 (0.980–1.039) | 0.5246 | 1.058 (0.985–1.136) | 0.6214 |
| `stroke_cva` | `win_only_day` | 0.978 (0.961–0.996) | 0.0154 | 0.967 (0.899–1.040) | 0.7877 |
| `stroke_cva` | `loss_only_day` | 0.989 (0.971–1.008) | 0.2545 | 0.996 (0.930–1.067) | 0.5924 |
| `stroke_cva` | `win_only_next_day` | 1.010 (0.991–1.030) | 0.2853 | 0.985 (0.914–1.061) | 0.5480 |
| `stroke_cva` | `loss_only_next_day` | 0.993 (0.974–1.012) | 0.4588 | 0.963 (0.890–1.041) | 0.3301 |
| `trauma_intox_control` | `win_only_day` | 1.013 (1.001–1.025) | 0.0410 | 1.016 (0.988–1.045) | 0.0906 |
| `trauma_intox_control` | `loss_only_day` | 1.006 (0.993–1.018) | 0.3610 | 1.022 (0.999–1.046) | 0.3588 |
| `trauma_intox_control` | `win_only_next_day` | 1.021 (1.007–1.035) | 0.0033 | 0.985 (0.947–1.024) | 0.1022 |
| `trauma_intox_control` | `loss_only_next_day` | 1.018 (1.004–1.032) | 0.0099 | 1.007 (0.974–1.041) | 0.3812 |
| `low_acuity_control` | `win_only_day` | 0.988 (0.962–1.015) | 0.3952 | 1.006 (0.976–1.037) | 0.0268 |
| `low_acuity_control` | `loss_only_day` | 0.986 (0.959–1.014) | 0.3100 | 0.996 (0.975–1.017) | 0.1614 |
| `low_acuity_control` | `win_only_next_day` | 0.987 (0.958–1.017) | 0.3869 | 0.973 (0.937–1.011) | 0.2417 |
| `low_acuity_control` | `loss_only_next_day` | 0.981 (0.951–1.012) | 0.2264 | 0.988 (0.956–1.022) | 0.3453 |
| `all_ems` | `win_only_day` | 0.999 (0.989–1.009) | 0.8161 | 1.008 (0.990–1.027) | 0.0773 |
| `all_ems` | `loss_only_day` | 0.996 (0.986–1.005) | 0.3772 | 1.001 (0.991–1.010) | 0.1629 |
| `all_ems` | `win_only_next_day` | 1.001 (0.991–1.011) | 0.8177 | 0.981 (0.950–1.012) | 0.0813 |
| `all_ems` | `loss_only_next_day` | 0.998 (0.988–1.009) | 0.7155 | 0.991 (0.966–1.016) | 0.6376 |

---

## 4. Sensitivity Comparison Across Core Endpoints (`in_game` / `post_0_4h` Estimates)

| Sensitivity | Endpoint | Exposure | Pooled IRR (95% CI) | p |
|---|---|---|---:|---:|
| Primary (`tier_all_big4`) | `cardiac_chest_pain` | `in_game` | 0.973 (0.965–0.981) | 0.0000 |
| Primary (`tier_all_big4`) | `cardiac_chest_pain` | `post_0_4h` | 0.981 (0.973–0.989) | 0.0000 |
| Primary (`tier_all_big4`) | `cardiac_arrest` | `in_game` | 0.975 (0.957–0.994) | 0.0096 |
| Primary (`tier_all_big4`) | `cardiac_arrest` | `post_0_4h` | 0.972 (0.952–0.992) | 0.0068 |
| Primary (`tier_all_big4`) | `stroke_cva` | `in_game` | 0.977 (0.960–0.994) | 0.0080 |
| Primary (`tier_all_big4`) | `stroke_cva` | `post_0_4h` | 0.989 (0.969–1.010) | 0.3015 |
| Primary (`tier_all_big4`) | `trauma_intox_control` | `in_game` | 0.993 (0.986–1.000) | 0.0604 |
| Primary (`tier_all_big4`) | `trauma_intox_control` | `post_0_4h` | 0.995 (0.987–1.002) | 0.1754 |
| Primary (`tier_all_big4`) | `low_acuity_control` | `in_game` | 0.990 (0.982–0.997) | 0.0080 |
| Primary (`tier_all_big4`) | `low_acuity_control` | `post_0_4h` | 0.993 (0.986–1.001) | 0.0677 |
| NYC 2018–2025 (`tier_all_big4`) | `cardiac_chest_pain` | `in_game` | 0.973 (0.964–0.981) | 0.0000 |
| NYC 2018–2025 (`tier_all_big4`) | `cardiac_chest_pain` | `post_0_4h` | 0.984 (0.975–0.992) | 0.0003 |
| NYC 2018–2025 (`tier_all_big4`) | `cardiac_arrest` | `in_game` | 0.976 (0.955–0.998) | 0.0306 |
| NYC 2018–2025 (`tier_all_big4`) | `cardiac_arrest` | `post_0_4h` | 0.981 (0.958–1.005) | 0.1182 |
| NYC 2018–2025 (`tier_all_big4`) | `stroke_cva` | `in_game` | 0.984 (0.966–1.004) | 0.1148 |
| NYC 2018–2025 (`tier_all_big4`) | `stroke_cva` | `post_0_4h` | 0.997 (0.974–1.020) | 0.7887 |
| NYC 2018–2025 (`tier_all_big4`) | `trauma_intox_control` | `in_game` | 0.995 (0.988–1.003) | 0.2508 |
| NYC 2018–2025 (`tier_all_big4`) | `trauma_intox_control` | `post_0_4h` | 0.998 (0.990–1.006) | 0.5700 |
| NYC 2018–2025 (`tier_all_big4`) | `low_acuity_control` | `in_game` | 0.987 (0.978–0.997) | 0.0074 |
| NYC 2018–2025 (`tier_all_big4`) | `low_acuity_control` | `post_0_4h` | 0.993 (0.984–1.002) | 0.1173 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `cardiac_chest_pain` | `in_game` | 0.971 (0.963–0.979) | 0.0000 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `cardiac_chest_pain` | `post_0_4h` | 0.979 (0.970–0.987) | 0.0000 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `cardiac_arrest` | `in_game` | 0.987 (0.971–1.005) | 0.1478 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `cardiac_arrest` | `post_0_4h` | 0.969 (0.951–0.987) | 0.0009 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `stroke_cva` | `in_game` | 0.966 (0.948–0.985) | 0.0004 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `stroke_cva` | `post_0_4h` | 0.980 (0.958–1.002) | 0.0760 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `trauma_intox_control` | `in_game` | 0.993 (0.986–1.000) | 0.0569 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `trauma_intox_control` | `post_0_4h` | 0.994 (0.987–1.002) | 0.1376 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `low_acuity_control` | `in_game` | 0.993 (0.986–1.001) | 0.0705 |
| FINAL Codes (`tier_all_big4`, NYC+Mpls) | `low_acuity_control` | `post_0_4h` | 0.996 (0.989–1.003) | 0.3038 |
| No-Stadium (`tier_all_big4`) | `cardiac_chest_pain` | `in_game` | 0.974 (0.966–0.982) | 0.0000 |
| No-Stadium (`tier_all_big4`) | `cardiac_chest_pain` | `post_0_4h` | 0.982 (0.974–0.991) | 0.0000 |
| No-Stadium (`tier_all_big4`) | `cardiac_arrest` | `in_game` | 0.973 (0.955–0.992) | 0.0059 |
| No-Stadium (`tier_all_big4`) | `cardiac_arrest` | `post_0_4h` | 0.971 (0.951–0.992) | 0.0058 |
| No-Stadium (`tier_all_big4`) | `stroke_cva` | `in_game` | 0.978 (0.961–0.995) | 0.0131 |
| No-Stadium (`tier_all_big4`) | `stroke_cva` | `post_0_4h` | 0.991 (0.970–1.012) | 0.3831 |
| No-Stadium (`tier_all_big4`) | `trauma_intox_control` | `in_game` | 0.993 (0.986–1.000) | 0.0462 |
| No-Stadium (`tier_all_big4`) | `trauma_intox_control` | `post_0_4h` | 0.994 (0.986–1.002) | 0.1209 |
| No-Stadium (`tier_all_big4`) | `low_acuity_control` | `in_game` | 0.990 (0.982–0.997) | 0.0094 |
| No-Stadium (`tier_all_big4`) | `low_acuity_control` | `post_0_4h` | 0.993 (0.986–1.001) | 0.0791 |
| Non-COVID (`tier_all_big4`) | `cardiac_chest_pain` | `in_game` | 0.977 (0.969–0.986) | 0.0000 |
| Non-COVID (`tier_all_big4`) | `cardiac_chest_pain` | `post_0_4h` | 0.984 (0.976–0.993) | 0.0004 |
| Non-COVID (`tier_all_big4`) | `cardiac_arrest` | `in_game` | 0.972 (0.953–0.992) | 0.0068 |
| Non-COVID (`tier_all_big4`) | `cardiac_arrest` | `post_0_4h` | 0.974 (0.953–0.995) | 0.0162 |
| Non-COVID (`tier_all_big4`) | `stroke_cva` | `in_game` | 0.979 (0.961–0.998) | 0.0297 |
| Non-COVID (`tier_all_big4`) | `stroke_cva` | `post_0_4h` | 0.990 (0.968–1.013) | 0.3927 |
| Non-COVID (`tier_all_big4`) | `trauma_intox_control` | `in_game` | 0.992 (0.985–1.000) | 0.0373 |
| Non-COVID (`tier_all_big4`) | `trauma_intox_control` | `post_0_4h` | 0.994 (0.986–1.002) | 0.1681 |
| Non-COVID (`tier_all_big4`) | `low_acuity_control` | `in_game` | 0.999 (0.993–1.006) | 0.8441 |
| Non-COVID (`tier_all_big4`) | `low_acuity_control` | `post_0_4h` | 1.001 (0.995–1.008) | 0.6705 |
| No-DST (`tier_all_big4`) | `cardiac_chest_pain` | `in_game` | 0.973 (0.965–0.981) | 0.0000 |
| No-DST (`tier_all_big4`) | `cardiac_chest_pain` | `post_0_4h` | 0.982 (0.974–0.990) | 0.0000 |
| No-DST (`tier_all_big4`) | `cardiac_arrest` | `in_game` | 0.974 (0.956–0.993) | 0.0068 |
| No-DST (`tier_all_big4`) | `cardiac_arrest` | `post_0_4h` | 0.974 (0.954–0.994) | 0.0107 |
| No-DST (`tier_all_big4`) | `stroke_cva` | `in_game` | 0.977 (0.960–0.994) | 0.0084 |
| No-DST (`tier_all_big4`) | `stroke_cva` | `post_0_4h` | 0.987 (0.967–1.008) | 0.2345 |
| No-DST (`tier_all_big4`) | `trauma_intox_control` | `in_game` | 0.993 (0.986–0.999) | 0.0346 |
| No-DST (`tier_all_big4`) | `trauma_intox_control` | `post_0_4h` | 0.994 (0.986–1.002) | 0.1226 |
| No-DST (`tier_all_big4`) | `low_acuity_control` | `in_game` | 0.990 (0.982–0.998) | 0.0100 |
| No-DST (`tier_all_big4`) | `low_acuity_control` | `post_0_4h` | 0.994 (0.986–1.001) | 0.1070 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `cardiac_chest_pain` | `in_game_fixed_3h` | 0.973 (0.965–0.981) | 0.0000 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `cardiac_chest_pain` | `post_fixed_only` | 0.982 (0.973–0.990) | 0.0000 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `cardiac_arrest` | `in_game_fixed_3h` | 0.975 (0.957–0.994) | 0.0104 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `cardiac_arrest` | `post_fixed_only` | 0.971 (0.951–0.991) | 0.0046 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `stroke_cva` | `in_game_fixed_3h` | 0.980 (0.963–0.997) | 0.0208 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `stroke_cva` | `post_fixed_only` | 0.980 (0.960–1.001) | 0.0594 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `trauma_intox_control` | `in_game_fixed_3h` | 0.992 (0.985–0.999) | 0.0323 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `trauma_intox_control` | `post_fixed_only` | 0.994 (0.986–1.002) | 0.1663 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `low_acuity_control` | `in_game_fixed_3h` | 0.989 (0.981–0.997) | 0.0051 |
| Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)` | `low_acuity_control` | `post_fixed_only` | 0.994 (0.987–1.001) | 0.1156 |
| NFL Primary (`tier_nfl`) | `cardiac_chest_pain` | `nfl_in_game` | 0.977 (0.954–1.001) | 0.0644 |
| NFL Primary (`tier_nfl`) | `cardiac_chest_pain` | `nfl_post_only` | 0.996 (0.969–1.023) | 0.7719 |
| NFL Primary (`tier_nfl`) | `cardiac_arrest` | `nfl_in_game` | 1.000 (0.945–1.058) | 0.9992 |
| NFL Primary (`tier_nfl`) | `cardiac_arrest` | `nfl_post_only` | 1.001 (0.944–1.061) | 0.9813 |
| NFL Primary (`tier_nfl`) | `stroke_cva` | `nfl_in_game` | 0.974 (0.927–1.023) | 0.2971 |
| NFL Primary (`tier_nfl`) | `stroke_cva` | `nfl_post_only` | 0.996 (0.939–1.057) | 0.8975 |
| NFL Primary (`tier_nfl`) | `trauma_intox_control` | `nfl_in_game` | 0.988 (0.970–1.006) | 0.1835 |
| NFL Primary (`tier_nfl`) | `trauma_intox_control` | `nfl_post_only` | 1.003 (0.982–1.024) | 0.8022 |
| NFL Primary (`tier_nfl`) | `low_acuity_control` | `nfl_in_game` | 1.009 (0.988–1.032) | 0.4013 |
| NFL Primary (`tier_nfl`) | `low_acuity_control` | `nfl_post_only` | 1.004 (0.985–1.024) | 0.6551 |
| NFL NYC 2018–2025 | `cardiac_chest_pain` | `nfl_in_game` | 0.976 (0.951–1.002) | 0.0703 |
| NFL NYC 2018–2025 | `cardiac_chest_pain` | `nfl_post_only` | 0.989 (0.960–1.019) | 0.4613 |
| NFL NYC 2018–2025 | `cardiac_arrest` | `nfl_in_game` | 0.993 (0.931–1.060) | 0.8405 |
| NFL NYC 2018–2025 | `cardiac_arrest` | `nfl_post_only` | 0.999 (0.937–1.064) | 0.9643 |
| NFL NYC 2018–2025 | `stroke_cva` | `nfl_in_game` | 1.006 (0.951–1.066) | 0.8239 |
| NFL NYC 2018–2025 | `stroke_cva` | `nfl_post_only` | 0.994 (0.930–1.062) | 0.8518 |
| NFL NYC 2018–2025 | `trauma_intox_control` | `nfl_in_game` | 0.981 (0.960–1.003) | 0.0948 |
| NFL NYC 2018–2025 | `trauma_intox_control` | `nfl_post_only` | 1.006 (0.981–1.031) | 0.6607 |
| NFL NYC 2018–2025 | `low_acuity_control` | `nfl_in_game` | 1.012 (0.987–1.038) | 0.3546 |
| NFL NYC 2018–2025 | `low_acuity_control` | `nfl_post_only` | 1.001 (0.978–1.025) | 0.9421 |
| NFL No-Stadium | `cardiac_chest_pain` | `nfl_in_game` | 0.980 (0.957–1.004) | 0.1067 |
| NFL No-Stadium | `cardiac_chest_pain` | `nfl_post_only` | 0.996 (0.968–1.024) | 0.7517 |
| NFL No-Stadium | `cardiac_arrest` | `nfl_in_game` | 0.989 (0.935–1.046) | 0.6943 |
| NFL No-Stadium | `cardiac_arrest` | `nfl_post_only` | 0.995 (0.937–1.056) | 0.8575 |
| NFL No-Stadium | `stroke_cva` | `nfl_in_game` | 0.977 (0.929–1.026) | 0.3513 |
| NFL No-Stadium | `stroke_cva` | `nfl_post_only` | 0.999 (0.941–1.061) | 0.9748 |
| NFL No-Stadium | `trauma_intox_control` | `nfl_in_game` | 0.988 (0.970–1.006) | 0.1858 |
| NFL No-Stadium | `trauma_intox_control` | `nfl_post_only` | 1.000 (0.980–1.021) | 0.9911 |
| NFL No-Stadium | `low_acuity_control` | `nfl_in_game` | 1.009 (0.987–1.031) | 0.4465 |
| NFL No-Stadium | `low_acuity_control` | `nfl_post_only` | 1.005 (0.985–1.025) | 0.6371 |
| Playoffs Primary (`tier_playoffs`) | `cardiac_chest_pain` | `playoff_in_game` | 0.971 (0.953–0.989) | 0.0015 |
| Playoffs Primary (`tier_playoffs`) | `cardiac_chest_pain` | `playoff_post_only` | 0.998 (0.980–1.015) | 0.8006 |
| Playoffs Primary (`tier_playoffs`) | `cardiac_arrest` | `playoff_in_game` | 0.939 (0.897–0.983) | 0.0076 |
| Playoffs Primary (`tier_playoffs`) | `cardiac_arrest` | `playoff_post_only` | 0.951 (0.905–1.000) | 0.0478 |
| Playoffs Primary (`tier_playoffs`) | `stroke_cva` | `playoff_in_game` | 1.003 (0.958–1.050) | 0.8953 |
| Playoffs Primary (`tier_playoffs`) | `stroke_cva` | `playoff_post_only` | 0.997 (0.947–1.050) | 0.9017 |
| Playoffs Primary (`tier_playoffs`) | `trauma_intox_control` | `playoff_in_game` | 0.987 (0.973–1.000) | 0.0479 |
| Playoffs Primary (`tier_playoffs`) | `trauma_intox_control` | `playoff_post_only` | 1.006 (0.992–1.020) | 0.4247 |
| Playoffs Primary (`tier_playoffs`) | `low_acuity_control` | `playoff_in_game` | 1.002 (0.987–1.016) | 0.8217 |
| Playoffs Primary (`tier_playoffs`) | `low_acuity_control` | `playoff_post_only` | 0.999 (0.985–1.014) | 0.9432 |
| Playoffs No-Stadium | `cardiac_chest_pain` | `playoff_in_game` | 0.969 (0.951–0.988) | 0.0012 |
| Playoffs No-Stadium | `cardiac_chest_pain` | `playoff_post_only` | 0.999 (0.982–1.017) | 0.9366 |
| Playoffs No-Stadium | `cardiac_arrest` | `playoff_in_game` | 0.932 (0.889–0.976) | 0.0031 |
| Playoffs No-Stadium | `cardiac_arrest` | `playoff_post_only` | 0.943 (0.896–0.992) | 0.0235 |
| Playoffs No-Stadium | `stroke_cva` | `playoff_in_game` | 1.002 (0.957–1.050) | 0.9228 |
| Playoffs No-Stadium | `stroke_cva` | `playoff_post_only` | 1.002 (0.951–1.056) | 0.9409 |
| Playoffs No-Stadium | `trauma_intox_control` | `playoff_in_game` | 0.986 (0.973–0.999) | 0.0370 |
| Playoffs No-Stadium | `trauma_intox_control` | `playoff_post_only` | 1.005 (0.991–1.019) | 0.4609 |
| Playoffs No-Stadium | `low_acuity_control` | `playoff_in_game` | 1.002 (0.987–1.017) | 0.7631 |
| Playoffs No-Stadium | `low_acuity_control` | `playoff_post_only` | 1.001 (0.987–1.016) | 0.8631 |

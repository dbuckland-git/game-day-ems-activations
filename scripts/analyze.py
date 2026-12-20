#!/usr/bin/env python3
"""
Phase 3 statistical modeling pipeline for:
Acute Cardiovascular, Cerebrovascular, and Behavioral EMS Activations
During Major U.S. Professional Sporting Events.

Implements:
  - Vectorized exact conditional fixed-effects Poisson / quasi-Poisson solver
    with exact profile-score cluster Huber-White sandwich covariance.
  - Built-in self-test verifying conditional MLE, naive SE, and cluster
    sandwich SE against explicit unconditional Poisson dummy-variable IRLS.
  - Stage 1 city-specific models & Stage 2 pooled fixed-strata + interaction
    Wald tests + Paule-Mandel / HKSJ random-effects meta-analysis.
  - Full pre-specified salience tiers, effect modifiers (with BH-FDR q-values),
    and 7 sensitivity analyses (NYC 2018-2025, FINAL codes, No-Stadium,
    Non-COVID, Non-DST, Fixed-Offset 3h, and 4-city Daily incl. Milwaukee).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
HOURLY_PATH = ROOT / "data" / "processed" / "panel_hourly.csv.gz"
DAILY_PATH = ROOT / "data" / "processed" / "panel_daily.csv"
VAL_SUMMARY_PATH = ROOT / "data" / "processed" / "phase2_validation_summary.json"
OUT_RESULTS_JSON = ROOT / "results" / "model_results.json"
OUT_TABLE1_CSV = ROOT / "results" / "table1_cohort.csv"
OUT_TABLE1_MD = ROOT / "results" / "table1_cohort.md"
OUT_SUMMARY_MD = ROOT / "results" / "results_summary.md"

OUTCOMES = [
    "cardiac_chest_pain",
    "cardiac_arrest",
    "stroke_cva",
    "trauma_intox_control",
    "low_acuity_control",
    "all_ems",
]

ELIGIBLE_HOURLY = {
    "cardiac_chest_pain": ["nyc", "cincinnati", "minneapolis"],
    "cardiac_arrest": ["nyc", "cincinnati"],
    "stroke_cva": ["nyc", "cincinnati", "minneapolis"],
    "trauma_intox_control": ["nyc", "cincinnati", "minneapolis"],
    "low_acuity_control": ["nyc", "cincinnati"],
    "all_ems": ["nyc", "cincinnati", "minneapolis"],
}

ELIGIBLE_DAILY = {
    "cardiac_chest_pain": ["nyc", "cincinnati", "minneapolis", "milwaukee"],
    "cardiac_arrest": ["nyc", "cincinnati", "milwaukee"],
    "stroke_cva": ["nyc", "cincinnati", "minneapolis", "milwaukee"],
    "trauma_intox_control": ["nyc", "cincinnati", "minneapolis", "milwaukee"],
    "low_acuity_control": ["nyc", "cincinnati", "milwaukee"],
    "all_ems": ["nyc", "cincinnati", "minneapolis", "milwaukee"],
}


def rcs_basis(x: np.ndarray, knots: tuple[float, float, float, float] | None = None) -> np.ndarray:
    """
    Harrell's 4-knot restricted (natural) cubic spline -> 3 columns:
    [x_std, d1_std, d2_std]. Knots default to 1st, 33.33rd, 66.67th, 99th pctls.
    """
    x = np.asarray(x, dtype=np.float64)
    if knots is None:
        t1, t2, t3, t4 = np.percentile(x, [1.0, 33.333333, 66.666667, 99.0])
    else:
        t1, t2, t3, t4 = knots
    denom = (t4 - t1) ** 2
    denom34 = max(t4 - t3, 1e-8)

    def _pos3(v: np.ndarray) -> np.ndarray:
        return np.maximum(0.0, v) ** 3

    d1 = (_pos3(x - t1) - ((t4 - t1) / denom34) * _pos3(x - t3) + ((t3 - t1) / denom34) * _pos3(x - t4)) / max(denom, 1e-8)
    d2 = (_pos3(x - t2) - ((t4 - t2) / denom34) * _pos3(x - t3) + ((t3 - t2) / denom34) * _pos3(x - t4)) / max(denom, 1e-8)
    mat = np.column_stack([x, d1, d2])
    mu = mat.mean(axis=0)
    sd = np.where(mat.std(axis=0) > 1e-12, mat.std(axis=0), 1.0)
    return (mat - mu) / sd


def _logsumexp_grouped(eta: np.ndarray, starts: np.ndarray, counts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return per-observation shifted exp, and per-stratum logsumexp."""
    s_max = np.maximum.reduceat(eta, starts)
    eta_shift = np.clip(eta - np.repeat(s_max, counts), -500.0, 0.0)
    exp_eta = np.exp(eta_shift)
    sum_exp = np.add.reduceat(exp_eta, starts)
    p = exp_eta / np.repeat(sum_exp, counts)
    lse = s_max + np.log(sum_exp)
    return p, lse


def fit_conditional_poisson(
    strata_ids: np.ndarray,
    y: np.ndarray,
    X: np.ndarray,
    col_names: list[str],
    log_offset: np.ndarray,
    cluster_ids: np.ndarray,
    max_iter: int = 40,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """
    Exact conditional fixed-effects Poisson / quasi-Poisson MLE with exact
    profile-score cluster Huber-White sandwich covariance.
    """
    strata_ids = np.asarray(strata_ids, dtype=np.int64)
    y = np.asarray(y, dtype=np.float64)
    X = np.asarray(X, dtype=np.float64)
    log_offset = np.asarray(log_offset, dtype=np.float64)
    cluster_ids = np.asarray(cluster_ids, dtype=np.int64)

    if len(strata_ids) <= 1 or bool(np.all(strata_ids[:-1] <= strata_ids[1:])):
        s_sorted = strata_ids
        y_sorted = y
        X_sorted = X
        off_sorted = log_offset
        cl_sorted = cluster_ids
    else:
        order = np.argsort(strata_ids, kind="mergesort")
        s_sorted = strata_ids[order]
        y_sorted = y[order]
        X_sorted = X[order]
        off_sorted = log_offset[order]
        cl_sorted = cluster_ids[order]

    # Identify stratum boundaries
    is_new = np.empty(len(s_sorted), dtype=bool)
    is_new[0] = True
    is_new[1:] = s_sorted[1:] != s_sorted[:-1]
    starts_all = np.flatnonzero(is_new)
    counts_all = np.diff(np.append(starts_all, len(s_sorted)))
    N_s_all = np.add.reduceat(y_sorted, starts_all)

    active_strata_mask = (N_s_all > 0.0) & (counts_all >= 2)
    n_strata_active = int(active_strata_mask.sum())
    if n_strata_active == 0:
        return {
            "converged": False,
            "reason": "no_active_strata",
            "dropped_cols": list(col_names),
            "terms": {},
            "n_obs_active": 0,
            "n_strata_active": 0,
            "n_clusters": 0,
            "total_events": 0,
        }

    obs_keep = np.repeat(active_strata_mask, counts_all)
    s_act = s_sorted[obs_keep]
    y_act = y_sorted[obs_keep]
    X_act_full = X_sorted[obs_keep]
    off_act = off_sorted[obs_keep]
    cl_act_raw = cl_sorted[obs_keep]

    # Recompute stratum boundaries on active sample
    is_new_act = np.empty(len(s_act), dtype=bool)
    is_new_act[0] = True
    is_new_act[1:] = s_act[1:] != s_act[:-1]
    starts = np.flatnonzero(is_new_act)
    counts = np.diff(np.append(starts, len(s_act)))
    N_s = np.add.reduceat(y_act, starts)
    N_s_obs = np.repeat(N_s, counts)

    # Drop columns with zero within-stratum variation
    s_min = np.minimum.reduceat(X_act_full, starts, axis=0)
    s_max = np.maximum.reduceat(X_act_full, starts, axis=0)
    has_var = np.max(s_max - s_min, axis=0) > 1e-10

    kept_idx = [i for i, keep in enumerate(has_var) if keep]
    dropped_cols = [col_names[i] for i, keep in enumerate(has_var) if not keep]

    if not kept_idx:
        return {
            "converged": False,
            "reason": "all_cols_dropped",
            "dropped_cols": dropped_cols,
            "terms": {},
            "n_obs_active": int(len(y_act)),
            "n_strata_active": n_strata_active,
            "n_clusters": 0,
            "total_events": int(round(float(y_act.sum()))),
        }

    X_act = X_act_full[:, kept_idx]
    kept_names = [col_names[i] for i in kept_idx]
    P = len(kept_names)

    # Re-index active clusters 0..G-1
    _, cl_act = np.unique(cl_act_raw, return_inverse=True)
    n_clusters = int(cl_act.max() + 1)

    # Standardize continuous nuisance columns only for numerical conditioning during NR
    scales = np.ones(P, dtype=np.float64)
    for j, nm in enumerate(kept_names):
        if ("rcs_" in nm) or ("precip_mm" in nm):
            sd = float(X_act[:, j].std())
            if sd > 1e-8:
                scales[j] = sd
    X_work = X_act / scales[None, :]

    def _eval(b_work: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        eta = off_act + X_work @ b_work
        p, lse = _logsumexp_grouped(eta, starts, counts)
        ll = float(np.sum(y_act * eta) - np.sum(N_s * lse))
        mu = N_s_obs * p
        r = y_act - mu
        # Stratum weighted average of X_work
        pX = p[:, None] * X_work
        xbar = np.add.reduceat(pX, starts, axis=0)
        X_tilde = X_work - np.repeat(xbar, counts, axis=0)
        score = X_tilde.T @ r
        info = X_tilde.T @ (mu[:, None] * X_tilde)
        return ll, score, info, mu, r, X_tilde

    beta_work = np.zeros(P, dtype=np.float64)
    ll_cur, score, info, mu, r, _ = _eval(beta_work)
    converged = False
    near_singular = False

    for _ in range(max_iter):
        cond = float(np.linalg.cond(info))
        if not np.isfinite(cond) or cond > 1e12:
            near_singular = True
            info_reg = info + 1e-10 * np.eye(P)
            step = np.linalg.solve(info_reg, score)
        else:
            try:
                step = np.linalg.solve(info, score)
            except np.linalg.LinAlgError:
                near_singular = True
                step = np.linalg.solve(info + 1e-8 * np.eye(P), score)

        if float(np.max(np.abs(step))) > 15.0:
            step = step * (15.0 / float(np.max(np.abs(step))))

        alpha = 1.0
        accepted = False
        for _ls in range(25):
            cand = beta_work + alpha * step
            ll_cand, _, _, _, _, _ = _eval(cand)
            if np.isfinite(ll_cand) and ll_cand >= ll_cur - 1e-12:
                beta_work = cand
                ll_cur, score, info, mu, r, _ = _eval(beta_work)
                accepted = True
                break
            alpha *= 0.5

        if not accepted:
            break

        if float(np.max(np.abs(alpha * step))) < tol and float(np.max(np.abs(score))) < 1e-7:
            converged = True
            break

    # Final check on convergence even if last tiny step stopped
    beta = beta_work / scales
    # Recompute exact quantities in original coordinates
    eta = off_act + X_act @ beta
    p, lse = _logsumexp_grouped(eta, starts, counts)
    mu = N_s_obs * p
    r = y_act - mu
    pX = p[:, None] * X_act
    xbar = np.add.reduceat(pX, starts, axis=0)
    X_tilde = X_act - np.repeat(xbar, counts, axis=0)
    score_orig = X_tilde.T @ r
    max_score_abs = float(np.max(np.abs(score_orig)))
    if not converged and max_score_abs < 1e-6:
        converged = True

    info_orig = X_tilde.T @ (mu[:, None] * X_tilde)
    cond_orig = float(np.linalg.cond(info_orig))
    if not np.isfinite(cond_orig) or cond_orig > 1e12:
        near_singular = True
        V_naive = np.linalg.pinv(info_orig + 1e-10 * np.eye(P))
    else:
        try:
            V_naive = np.linalg.inv(info_orig)
        except np.linalg.LinAlgError:
            near_singular = True
            V_naive = np.linalg.pinv(info_orig + 1e-8 * np.eye(P))

    df_resid = max(1, int(len(y_act)) - n_strata_active - P)
    # Safe Pearson chi-square avoiding div-by-zero if numerical tiny mu
    mu_safe = np.maximum(mu, 1e-15)
    phi = float(np.sum(((y_act - mu) ** 2) / mu_safe) / df_resid)
    V_qp = max(1.0, phi) * V_naive

    # Exact profile-score cluster Huber-White sandwich covariance
    obs_scores = r[:, None] * X_tilde
    G_mat = np.zeros((n_clusters, P), dtype=np.float64)
    np.add.at(G_mat, cl_act, obs_scores)
    meat = G_mat.T @ G_mat
    scale_cl = float(n_clusters) / float(max(1, n_clusters - 1))
    V_cluster = scale_cl * (V_naive @ meat @ V_naive)

    # Diagonal SEs
    se_naive = np.sqrt(np.maximum(np.diag(V_naive), 0.0))
    se_qp = np.sqrt(np.maximum(np.diag(V_qp), 0.0))
    se_cluster = np.sqrt(np.maximum(np.diag(V_cluster), 0.0))

    terms: dict[str, Any] = {}
    for j, nm in enumerate(kept_names):
        b = float(beta[j])
        sec = float(se_cluster[j])
        seq = float(se_qp[j])
        sen = float(se_naive[j])
        # Clip exp for safe JSON serialization if separated
        irr = float(math.exp(max(-20.0, min(20.0, b))))
        lo = float(math.exp(max(-20.0, min(20.0, b - 1.959963984540054 * sec))))
        hi = float(math.exp(max(-20.0, min(20.0, b + 1.959963984540054 * sec))))
        z = b / sec if sec > 1e-12 else 0.0
        pval = float(2.0 * stats.norm.sf(abs(z))) if sec > 1e-12 else 1.0
        terms[nm] = {
            "estimable": True,
            "beta": b,
            "se_cluster": sec,
            "se_qp": seq,
            "se_naive": sen,
            "irr": irr,
            "ci_low": lo,
            "ci_high": hi,
            "z": float(z),
            "p_value": pval,
            "exposed_hours": int(np.sum(X_act[:, j] > 0.5)),
            "exposed_events": int(round(float(np.sum(y_act[X_act[:, j] > 0.5])))),
        }

    for nm in dropped_cols:
        terms[nm] = {"estimable": False, "reason": "no_within_stratum_variation"}

    return {
        "converged": bool(converged),
        "near_singular": bool(near_singular),
        "max_score_abs": max_score_abs,
        "phi": phi,
        "n_obs_active": int(len(y_act)),
        "n_strata_active": n_strata_active,
        "n_clusters": n_clusters,
        "total_events": int(round(float(y_act.sum()))),
        "dropped_cols": dropped_cols,
        "kept_names": kept_names,
        "beta_vec": beta,
        "vcov_cluster": V_cluster,
        "terms": terms,
    }


def wald_contrast(fit: dict[str, Any], term_a: str, term_b: str | None = None) -> dict[str, Any] | None:
    """
    Compute 1-df Wald contrast:
      - If term_b is given: beta[term_a] - beta[term_b] (ratio IRR_a / IRR_b)
      - If term_b is None: single term vs 0
    """
    if not fit.get("converged"):
        return None
    names = fit.get("kept_names", [])
    if term_a not in names or (term_b is not None and term_b not in names):
        return None
    beta = fit["beta_vec"]
    V = fit["vcov_cluster"]
    ia = names.index(term_a)
    c = np.zeros(len(names), dtype=np.float64)
    c[ia] = 1.0
    if term_b is not None:
        ib = names.index(term_b)
        c[ib] = -1.0
    diff = float(c @ beta)
    var = float(c @ V @ c)
    if var <= 1e-18:
        return None
    se = math.sqrt(var)
    z = diff / se
    p = float(2.0 * stats.norm.sf(abs(z)))
    return {
        "contrast": f"{term_a} - {term_b}" if term_b else term_a,
        "diff_log": diff,
        "se": se,
        "ratio_irr": math.exp(max(-20.0, min(20.0, diff))),
        "ci_low": math.exp(max(-20.0, min(20.0, diff - 1.959963984540054 * se))),
        "ci_high": math.exp(max(-20.0, min(20.0, diff + 1.959963984540054 * se))),
        "z": z,
        "p_value": p,
    }


def wald_joint_zero(fit: dict[str, Any], term_list: list[str]) -> dict[str, Any] | None:
    """Joint k-df Wald chi-square test that all named interaction slopes equal 0."""
    if not fit.get("converged"):
        return None
    names = fit.get("kept_names", [])
    idx = [names.index(t) for t in term_list if t in names]
    if not idx:
        return None
    b_sub = fit["beta_vec"][idx]
    V_sub = fit["vcov_cluster"][np.ix_(idx, idx)]
    try:
        chi2 = float(b_sub.T @ np.linalg.solve(V_sub, b_sub))
    except np.linalg.LinAlgError:
        chi2 = float(b_sub.T @ np.linalg.pinv(V_sub) @ b_sub)
    df = len(idx)
    p = float(stats.chi2.sf(max(0.0, chi2), df))
    return {"chi2": chi2, "df": df, "p_value": p}


def meta_pm_hksj(y_vals: list[float], se_vals: list[float]) -> dict[str, Any] | None:
    """
    Two-stage Paule-Mandel random-effects meta-analysis with truncated
    Hartung-Knapp-Sidik-Jonkman (HKSJ) t_{k-1} confidence intervals.
    """
    k = len(y_vals)
    if k < 2:
        return None
    y = np.asarray(y_vals, dtype=np.float64)
    v = np.asarray([max(s * s, 1e-16) for s in se_vals], dtype=np.float64)

    w_fe = 1.0 / v
    mu_fe = float(np.sum(w_fe * y) / np.sum(w_fe))
    Q = float(np.sum(w_fe * ((y - mu_fe) ** 2)))
    I2 = max(0.0, (Q - (k - 1)) / Q) if Q > 1e-12 else 0.0

    # Paule-Mandel estimating equation: sum w(tau2)*(y - mu(tau2))^2 = k - 1
    def _pm_eq(tau2: float) -> float:
        w = 1.0 / (v + tau2)
        mu = float(np.sum(w * y) / np.sum(w))
        return float(np.sum(w * ((y - mu) ** 2))) - (k - 1)

    if _pm_eq(0.0) <= 0.0:
        tau2 = 0.0
    else:
        lo, hi = 0.0, max(1.0, float(np.var(y) * 10.0 + np.max(v) * 10.0))
        while _pm_eq(hi) > 0.0 and hi < 1e6:
            hi *= 2.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if _pm_eq(mid) > 0.0:
                lo = mid
            else:
                hi = mid
        tau2 = 0.5 * (lo + hi)

    w_re = 1.0 / (v + tau2)
    sum_w = float(np.sum(w_re))
    mu_re = float(np.sum(w_re * y) / sum_w)
    var_wald = 1.0 / sum_w
    se_wald = math.sqrt(var_wald)

    q_hk = float(np.sum(w_re * ((y - mu_re) ** 2)) / (k - 1))
    q_hk_trunc = max(1.0, q_hk)
    se_hksj = math.sqrt(q_hk_trunc * var_wald)
    t_crit = float(stats.t.ppf(0.975, df=k - 1))
    t_stat = mu_re / se_hksj if se_hksj > 1e-12 else 0.0
    p_hksj = float(2.0 * stats.t.sf(abs(t_stat), df=k - 1))

    return {
        "k": k,
        "tau2": float(tau2),
        "Q": Q,
        "I2": I2,
        "irr_re": math.exp(max(-20.0, min(20.0, mu_re))),
        "ci_low_wald": math.exp(max(-20.0, min(20.0, mu_re - 1.959963984540054 * se_wald))),
        "ci_high_wald": math.exp(max(-20.0, min(20.0, mu_re + 1.959963984540054 * se_wald))),
        "ci_low_hksj": math.exp(max(-20.0, min(20.0, mu_re - t_crit * se_hksj))),
        "ci_high_hksj": math.exp(max(-20.0, min(20.0, mu_re + t_crit * se_hksj))),
        "p_hksj": p_hksj,
        "q_hk_raw": q_hk,
    }


def bh_fdr(p_values: list[float]) -> list[float]:
    """Benjamini-Hochberg adjusted q-values preserving original order."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    q_sorted = [1.0] * m
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        orig_i, p = indexed[rank_idx]
        rank = rank_idx + 1
        val = min(prev, p * m / rank)
        q_sorted[orig_i] = min(1.0, val)
        prev = q_sorted[orig_i]
    return q_sorted


def run_self_test() -> None:
    """
    Compare fit_conditional_poisson against explicit unconditional Poisson
    dummy-variable IRLS (S=40 strata, varying exposure_hours, 20 clusters).
    Asserts max(|diff|) < 1e-7 for beta, naive SE, and cluster sandwich SE.
    """
    rng = np.random.default_rng(20261218)
    S = 40
    strata_list = []
    cluster_list = []
    exp_list = []
    x_rows = []
    alpha_true = rng.normal(0.5, 0.7, size=S)
    beta_true = np.array([0.28, -0.19, 0.45])

    for s in range(S):
        m = int(rng.integers(4, 6))
        for j in range(m):
            strata_list.append(s)
            cluster_list.append(int((s * 5 + j) % 20))
            exp_h = 2.0 if (s == 3 and j == 0) else 1.0
            exp_list.append(exp_h)
            x1 = float(rng.binomial(1, 0.3))
            x2 = float(rng.normal(0.0, 1.0))
            x3 = float(rng.binomial(1, 0.2))
            x_rows.append([x1, x2, x3])

    strata_ids = np.asarray(strata_list, dtype=np.int64)
    cluster_ids = np.asarray(cluster_list, dtype=np.int64)
    exp_hours = np.asarray(exp_list, dtype=np.float64)
    log_off = np.log(exp_hours)
    X = np.asarray(x_rows, dtype=np.float64)
    eta_true = log_off + alpha_true[strata_ids] + X @ beta_true
    y = rng.poisson(np.exp(eta_true)).astype(np.float64)

    # Fit conditional Poisson
    cond_fit = fit_conditional_poisson(
        strata_ids=strata_ids,
        y=y,
        X=X,
        col_names=["x1", "x2", "x3"],
        log_offset=log_off,
        cluster_ids=cluster_ids,
    )
    assert cond_fit["converged"], "Conditional Poisson did not converge in self-test"

    # Explicit unconditional Poisson IRLS on active strata
    N_s = np.bincount(strata_ids, weights=y, minlength=S)
    counts_s = np.bincount(strata_ids, minlength=S)
    active_s = np.flatnonzero((N_s > 0) & (counts_s >= 2))
    keep = np.isin(strata_ids, active_s)
    y_u = y[keep]
    X_u = X[keep]
    off_u = log_off[keep]
    s_u = strata_ids[keep]
    cl_u_raw = cluster_ids[keep]
    _, cl_u = np.unique(cl_u_raw, return_inverse=True)
    _, s_u_idx = np.unique(s_u, return_inverse=True)
    n_act_s = len(active_s)
    Z = np.zeros((len(y_u), n_act_s), dtype=np.float64)
    Z[np.arange(len(y_u)), s_u_idx] = 1.0
    W_mat = np.hstack([X_u, Z])
    theta = np.zeros(3 + n_act_s, dtype=np.float64)
    for _ in range(30):
        eta_u = off_u + W_mat @ theta
        mu_u = np.exp(eta_u)
        r_u = y_u - mu_u
        H = W_mat.T @ (mu_u[:, None] * W_mat)
        g = W_mat.T @ r_u
        delta = np.linalg.solve(H, g)
        theta += delta
        if np.max(np.abs(delta)) < 1e-12:
            break

    eta_u = off_u + W_mat @ theta
    mu_u = np.exp(eta_u)
    r_u = y_u - mu_u
    H = W_mat.T @ (mu_u[:, None] * W_mat)
    H_inv = np.linalg.inv(H)
    G_u = np.zeros((int(cl_u.max() + 1), W_mat.shape[1]), dtype=np.float64)
    np.add.at(G_u, cl_u, r_u[:, None] * W_mat)
    n_cl = int(cl_u.max() + 1)
    V_cl_u = (n_cl / (n_cl - 1)) * (H_inv @ (G_u.T @ G_u) @ H_inv)

    beta_cond = cond_fit["beta_vec"]
    beta_uncond = theta[:3]
    se_n_cond = np.array([cond_fit["terms"][c]["se_naive"] for c in ["x1", "x2", "x3"]])
    se_n_uncond = np.sqrt(np.diag(H_inv)[:3])
    se_c_cond = np.array([cond_fit["terms"][c]["se_cluster"] for c in ["x1", "x2", "x3"]])
    se_c_uncond = np.sqrt(np.diag(V_cl_u)[:3])

    diff_b = float(np.max(np.abs(beta_cond - beta_uncond)))
    diff_sn = float(np.max(np.abs(se_n_cond - se_n_uncond)))
    diff_sc = float(np.max(np.abs(se_c_cond - se_c_uncond)))
    print(f"[SELF-TEST] max|d_beta|={diff_b:.3e}, max|d_SE_naive|={diff_sn:.3e}, max|d_SE_cluster|={diff_sc:.3e}")
    assert diff_b < 1e-7, f"beta mismatch: {diff_b}"
    assert diff_sn < 1e-7, f"naive SE mismatch: {diff_sn}"
    assert diff_sc < 1e-7, f"cluster SE mismatch: {diff_sc}"
    print("[SELF-TEST] PASSED all equivalence assertions (< 1e-7).")


# ---------------------------------------------------------------------------
# Fast Data Loading into Per-City Compact Dicts of NumPy Arrays
# ---------------------------------------------------------------------------

HOURLY_INT_COLS = [
    "year", "month", "dow", "hour", "is_dst_transition",
    "any_pre_2h", "any_in_game", "any_post_0_4h", "any_next_4_24h",
    "in_game_fixed_3h", "post_fixed_3_7h", "n_concurrent_games",
    "same_city_derby_in_game", "nfl_in_game", "mlb_in_game", "nba_in_game", "nhl_in_game",
    "nfl_post_0_4h", "mlb_post_0_4h", "nba_post_0_4h", "nhl_post_0_4h",
    "playoff_in_game", "playoff_post_0_4h", "home_in_game", "away_in_game",
    "win_only_post_0_4h", "loss_only_post_0_4h", "mixed_outcome_post_0_4h",
    "playoff_win_only_post_0_4h", "playoff_loss_only_post_0_4h",
    "close_in_game", "close_post_0_4h", "ot_in_game",
    "sb_local_in_game", "sb_national_in_game", "sb_national_post_0_4h", "sb_national_next_day",
    "is_holiday", "is_covid_era",
]

DAILY_INT_COLS = [
    "year", "month", "dow", "is_valid_day",
    "any_game_day", "n_games_day", "nfl_day", "mlb_day", "nba_day", "nhl_day",
    "playoff_day", "home_day", "away_day",
    "win_only_day", "loss_only_day", "mixed_outcome_day",
    "close_day", "sb_local_day", "sb_national_day",
    "any_next_day", "playoff_next_day",
    "win_only_next_day", "loss_only_next_day", "mixed_outcome_next_day",
    "close_next_day", "sb_local_next_day", "sb_national_next_day",
    "is_holiday", "is_covid_era",
]


def _all_outcome_cols() -> list[str]:
    cols = []
    for prefix in ["", "final_", "nostad_"]:
        for c in OUTCOMES:
            cols.append(f"{prefix}{c}")
    return cols


def load_hourly_panel() -> dict[str, dict[str, np.ndarray]]:
    t0 = time.time()
    buf: dict[str, dict[str, list[Any]]] = defaultdict(lambda: defaultdict(list))
    out_cols = _all_outcome_cols()

    with gzip.open(HOURLY_PATH, "rt", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            c = row["city"]
            b = buf[c]
            b["date_str"].append(row["date"])
            b["stratum_str"].append(row["stratum_id"])
            b["window_state"].append(row["window_state"])
            b["exposure_hours"].append(float(row["exposure_hours"]))
            b["temp_lag0_3_c"].append(float(row["temp_lag0_3_c"]))
            b["precip_mm"].append(float(row["precip_mm"]))
            for col in HOURLY_INT_COLS:
                b[col].append(int(row[col]))
            for oc in out_cols:
                v = row[oc].strip()
                b[oc].append(float(v) if v != "" else np.nan)

    cities: dict[str, dict[str, np.ndarray]] = {}
    for c, b in buf.items():
        d: dict[str, np.ndarray] = {}
        for col in HOURLY_INT_COLS:
            d[col] = np.asarray(b[col], dtype=np.int32)
        for oc in out_cols:
            d[oc] = np.asarray(b[oc], dtype=np.float64)
        d["exposure_hours"] = np.asarray(b["exposure_hours"], dtype=np.float64)
        d["log_offset"] = np.log(d["exposure_hours"])
        d["temp_lag0_3_c"] = np.asarray(b["temp_lag0_3_c"], dtype=np.float64)
        d["precip_mm"] = np.asarray(b["precip_mm"], dtype=np.float64)

        # Mutually exclusive window_state binaries
        ws = np.asarray(b["window_state"])
        d["pre_2h"] = (ws == "pre_2h").astype(np.float64)
        d["in_game"] = (ws == "in_game").astype(np.float64)
        d["post_0_4h"] = (ws == "post_0_4h").astype(np.float64)
        d["extra_concurrent_games"] = np.maximum(0, d["n_concurrent_games"] - 1).astype(np.float64)

        # Precompute rcs(temp_lag0_3_c, 3) within city
        rcs = rcs_basis(d["temp_lag0_3_c"])
        d["rcs_0"] = rcs[:, 0]
        d["rcs_1"] = rcs[:, 1]
        d["rcs_2"] = rcs[:, 2]

        # Integer factor encodings for strata & city-date clusters
        _, s_idx = np.unique(np.asarray(b["stratum_str"]), return_inverse=True)
        _, cl_idx = np.unique(np.asarray(b["date_str"]), return_inverse=True)
        d["stratum_idx"] = s_idx.astype(np.int64)
        d["cluster_idx"] = cl_idx.astype(np.int64)

        # Pre-sort city arrays once by stratum_idx to bypass repeated argsort inside solver
        s_order = np.argsort(d["stratum_idx"], kind="mergesort")
        for k, arr in list(d.items()):
            d[k] = arr[s_order]
        cities[c] = d

    print(f"[LOAD-HOURLY] Loaded {sum(len(v['year']) for v in cities.values()):,} rows in {time.time() - t0:.2f}s", flush=True)
    return cities


def load_daily_panel() -> dict[str, dict[str, np.ndarray]]:
    t0 = time.time()
    buf: dict[str, dict[str, list[Any]]] = defaultdict(lambda: defaultdict(list))
    out_cols = _all_outcome_cols()

    with DAILY_PATH.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            c = row["city"]
            b = buf[c]
            b["date_str"].append(row["date"])
            b["stratum_str"].append(row["stratum_id"])
            b["temp_lag0_3_c"].append(float(row["temp_lag0_3_c"]))
            b["precip_mm"].append(float(row["precip_mm"]))
            for col in DAILY_INT_COLS:
                b[col].append(int(row[col]))
            for oc in out_cols:
                v = row[oc].strip()
                b[oc].append(float(v) if v != "" else np.nan)

    cities: dict[str, dict[str, np.ndarray]] = {}
    for c, b in buf.items():
        # Ensure sorted by date before deriving shifted nfl_next_day
        dates = b["date_str"]
        order = sorted(range(len(dates)), key=lambda i: dates[i])
        d: dict[str, np.ndarray] = {}
        d_sorted = [dates[i] for i in order]
        s_sorted = [b["stratum_str"][i] for i in order]
        for col in DAILY_INT_COLS:
            arr = [b[col][i] for i in order]
            d[col] = np.asarray(arr, dtype=np.int32)
        for oc in out_cols:
            arr = [b[oc][i] for i in order]
            d[oc] = np.asarray(arr, dtype=np.float64)
        d["temp_lag0_3_c"] = np.asarray([b["temp_lag0_3_c"][i] for i in order], dtype=np.float64)
        d["precip_mm"] = np.asarray([b["precip_mm"][i] for i in order], dtype=np.float64)
        d["extra_games_day"] = np.maximum(0, d["n_games_day"] - 1).astype(np.float64)

        # Derive exact 1-day shifted nfl_next_day and reg_next_day
        nfl_next = np.zeros(len(d_sorted), dtype=np.float64)
        prev_d = dt.date.fromisoformat(d_sorted[0])
        for i in range(1, len(d_sorted)):
            cur_d = dt.date.fromisoformat(d_sorted[i])
            if (cur_d - prev_d).days == 1 and d["nfl_day"][i - 1] == 1:
                nfl_next[i] = 1.0
            prev_d = cur_d
        d["nfl_next_day"] = nfl_next

        rcs = rcs_basis(d["temp_lag0_3_c"])
        d["rcs_0"] = rcs[:, 0]
        d["rcs_1"] = rcs[:, 1]
        d["rcs_2"] = rcs[:, 2]

        _, s_idx = np.unique(np.asarray(s_sorted), return_inverse=True)
        ym = np.asarray([ds[:7] for ds in d_sorted])
        _, cl_idx = np.unique(ym, return_inverse=True)
        d["stratum_idx"] = s_idx.astype(np.int64)
        d["cluster_idx"] = cl_idx.astype(np.int64)

        # Pre-sort daily arrays by stratum_idx (after nfl_next_day date shift)
        s_order = np.argsort(d["stratum_idx"], kind="mergesort")
        for k, arr in list(d.items()):
            d[k] = arr[s_order]
        cities[c] = d

    print(f"[LOAD-DAILY] Loaded {sum(len(v['year']) for v in cities.values()):,} rows in {time.time() - t0:.2f}s", flush=True)
    return cities


# ---------------------------------------------------------------------------
# Specification Builders
# ---------------------------------------------------------------------------

def _nuisance_cols_for_city(d: dict[str, np.ndarray], mask: np.ndarray, include_conc: bool = False) -> tuple[list[np.ndarray], list[str]]:
    cols = [
        d["rcs_0"][mask],
        d["rcs_1"][mask],
        d["rcs_2"][mask],
        d["precip_mm"][mask].astype(np.float64),
        d["is_holiday"][mask].astype(np.float64),
    ]
    names = ["rcs_0", "rcs_1", "rcs_2", "precip_mm", "is_holiday"]
    if include_conc:
        cols.append(d["extra_concurrent_games"][mask])
        names.append("extra_concurrent_games")
    return cols, names


def build_hourly_design(d: dict[str, np.ndarray], spec_name: str, mask: np.ndarray) -> tuple[np.ndarray, list[str], list[str]]:
    """
    Returns (X, col_names, target_terms).
    """
    if spec_name == "tier_all_big4":
        exp = [d["pre_2h"][mask], d["in_game"][mask], d["post_0_4h"][mask]]
        en = ["pre_2h", "in_game", "post_0_4h"]
        targets = ["pre_2h", "in_game", "post_0_4h"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=True)
    elif spec_name == "tier_nfl":
        nfl_ig = (d["nfl_in_game"][mask] == 1)
        any_ig = (d["any_in_game"][mask] == 1)
        nfl_p = (d["nfl_post_0_4h"][mask] == 1) & (~nfl_ig)
        any_p = (d["any_post_0_4h"][mask] == 1)
        other_ig = any_ig & (~nfl_ig)
        other_p = any_p & (~any_ig) & (d["nfl_post_0_4h"][mask] == 0)
        exp = [nfl_ig.astype(float), nfl_p.astype(float), other_ig.astype(float), other_p.astype(float), d["pre_2h"][mask]]
        en = ["nfl_in_game", "nfl_post_only", "other_in_game", "other_post_only", "pre_2h"]
        targets = ["nfl_in_game", "nfl_post_only"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "tier_playoffs":
        pl_ig = (d["playoff_in_game"][mask] == 1)
        any_ig = (d["any_in_game"][mask] == 1)
        pl_p = (d["playoff_post_0_4h"][mask] == 1) & (~pl_ig)
        any_p = (d["any_post_0_4h"][mask] == 1)
        non_pl_ig = any_ig & (~pl_ig)
        non_pl_p = any_p & (~any_ig) & (d["playoff_post_0_4h"][mask] == 0)
        exp = [pl_ig.astype(float), pl_p.astype(float), non_pl_ig.astype(float), non_pl_p.astype(float), d["pre_2h"][mask]]
        en = ["playoff_in_game", "playoff_post_only", "non_playoff_in_game", "non_playoff_post_only", "pre_2h"]
        targets = ["playoff_in_game", "playoff_post_only"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "tier_super_bowl":
        sb_ig = (d["sb_national_in_game"][mask] == 1)
        any_ig = (d["any_in_game"][mask] == 1)
        sb_p = (d["sb_national_post_0_4h"][mask] == 1) & (~sb_ig)
        any_p = (d["any_post_0_4h"][mask] == 1)
        other_ig = any_ig & (~sb_ig)
        other_p = any_p & (~any_ig) & (d["sb_national_post_0_4h"][mask] == 0)
        exp = [sb_ig.astype(float), sb_p.astype(float), other_ig.astype(float), other_p.astype(float), d["pre_2h"][mask]]
        en = ["sb_national_in_game", "sb_national_post_only", "other_in_game", "other_post_only", "pre_2h"]
        targets = ["sb_national_in_game", "sb_national_post_only"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "mod_win_loss":
        any_ig = (d["any_in_game"][mask] == 1)
        win_p = (d["win_only_post_0_4h"][mask] == 1) & (~any_ig)
        loss_p = (d["loss_only_post_0_4h"][mask] == 1) & (~any_ig)
        mix_p = (d["mixed_outcome_post_0_4h"][mask] == 1) & (~any_ig)
        exp = [win_p.astype(float), loss_p.astype(float), mix_p.astype(float), d["in_game"][mask], d["pre_2h"][mask]]
        en = ["win_only_post_0_4h", "loss_only_post_0_4h", "mixed_outcome_post_0_4h", "in_game", "pre_2h"]
        targets = ["win_only_post_0_4h", "loss_only_post_0_4h", "mixed_outcome_post_0_4h"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "mod_playoff_win_loss":
        any_ig = (d["any_in_game"][mask] == 1)
        pw = (d["playoff_win_only_post_0_4h"][mask] == 1) & (~any_ig)
        pl = (d["playoff_loss_only_post_0_4h"][mask] == 1) & (~any_ig)
        post_excl = (d["post_0_4h"][mask] > 0.5) & (~pw) & (~pl)
        exp = [pw.astype(float), pl.astype(float), post_excl.astype(float), d["in_game"][mask], d["pre_2h"][mask]]
        en = ["playoff_win_only_post_0_4h", "playoff_loss_only_post_0_4h", "other_post_only", "in_game", "pre_2h"]
        targets = ["playoff_win_only_post_0_4h", "playoff_loss_only_post_0_4h"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "mod_home_away":
        hm = (d["home_in_game"][mask] == 1)
        aw = (d["away_in_game"][mask] == 1)
        h_only = hm & (~aw)
        a_only = aw & (~hm)
        both_ha = hm & aw
        exp = [h_only.astype(float), a_only.astype(float), both_ha.astype(float), d["post_0_4h"][mask], d["pre_2h"][mask]]
        en = ["home_only_in_game", "away_only_in_game", "both_home_away_in_game", "post_0_4h", "pre_2h"]
        targets = ["home_only_in_game", "away_only_in_game", "both_home_away_in_game"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "mod_close":
        any_ig = (d["any_in_game"][mask] == 1)
        cl_ig = (d["close_in_game"][mask] == 1)
        ncl_ig = any_ig & (~cl_ig)
        cl_p = (d["close_post_0_4h"][mask] == 1) & (~any_ig)
        ncl_p = (d["post_0_4h"][mask] > 0.5) & (~cl_p)
        exp = [cl_ig.astype(float), ncl_ig.astype(float), cl_p.astype(float), ncl_p.astype(float), d["pre_2h"][mask]]
        en = ["close_in_game", "nonclose_in_game", "close_post_only", "nonclose_post_only", "pre_2h"]
        targets = ["close_in_game", "nonclose_in_game", "close_post_only", "nonclose_post_only"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "mod_ot":
        any_ig = (d["any_in_game"][mask] == 1)
        ot_ig = (d["ot_in_game"][mask] == 1)
        non_ot_ig = any_ig & (~ot_ig)
        exp = [ot_ig.astype(float), non_ot_ig.astype(float), d["post_0_4h"][mask], d["pre_2h"][mask]]
        en = ["ot_in_game", "non_ot_in_game", "post_0_4h", "pre_2h"]
        targets = ["ot_in_game", "non_ot_in_game"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "mod_sport":
        exp = [
            d["nfl_in_game"][mask].astype(float),
            d["mlb_in_game"][mask].astype(float),
            d["nba_in_game"][mask].astype(float),
            d["nhl_in_game"][mask].astype(float),
            d["post_0_4h"][mask],
            d["pre_2h"][mask],
        ]
        en = ["nfl_in_game", "mlb_in_game", "nba_in_game", "nhl_in_game", "post_0_4h", "pre_2h"]
        targets = ["nfl_in_game", "mlb_in_game", "nba_in_game", "nhl_in_game"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=False)
    elif spec_name == "sens_fixed_offset":
        ig_f = (d["in_game_fixed_3h"][mask] == 1)
        p_f = (d["post_fixed_3_7h"][mask] == 1) & (~ig_f)
        exp = [d["pre_2h"][mask], ig_f.astype(float), p_f.astype(float)]
        en = ["pre_2h", "in_game_fixed_3h", "post_fixed_only"]
        targets = ["in_game_fixed_3h", "post_fixed_only"]
        nuis, nn = _nuisance_cols_for_city(d, mask, include_conc=True)
    else:
        raise ValueError(f"Unknown hourly spec: {spec_name}")

    X = np.column_stack(exp + nuis)
    return X, en + nn, targets


def build_daily_design(d: dict[str, np.ndarray], spec_name: str, mask: np.ndarray) -> tuple[np.ndarray, list[str], list[str]]:
    nuis = [
        d["rcs_0"][mask],
        d["rcs_1"][mask],
        d["rcs_2"][mask],
        d["precip_mm"][mask].astype(np.float64),
        d["is_holiday"][mask].astype(np.float64),
    ]
    nn = ["rcs_0", "rcs_1", "rcs_2", "precip_mm", "is_holiday"]

    if spec_name == "daily_all_big4":
        exp = [
            d["any_game_day"][mask].astype(float),
            d["any_next_day"][mask].astype(float),
            d["extra_games_day"][mask],
        ]
        en = ["any_game_day", "any_next_day", "extra_games_day"]
        targets = ["any_game_day", "any_next_day"]
    elif spec_name == "daily_nfl":
        exp = [
            d["nfl_day"][mask].astype(float),
            d["nfl_next_day"][mask].astype(float),
            ((d["any_game_day"][mask] == 1) & (d["nfl_day"][mask] == 0)).astype(float),
            ((d["any_next_day"][mask] == 1) & (d["nfl_next_day"][mask] == 0)).astype(float),
        ]
        en = ["nfl_day", "nfl_next_day", "other_game_day", "other_next_day"]
        targets = ["nfl_day", "nfl_next_day"]
    elif spec_name == "daily_playoffs":
        exp = [
            d["playoff_day"][mask].astype(float),
            d["playoff_next_day"][mask].astype(float),
            ((d["any_game_day"][mask] == 1) & (d["playoff_day"][mask] == 0)).astype(float),
            ((d["any_next_day"][mask] == 1) & (d["playoff_next_day"][mask] == 0)).astype(float),
        ]
        en = ["playoff_day", "playoff_next_day", "reg_game_day", "reg_next_day"]
        targets = ["playoff_day", "playoff_next_day"]
    elif spec_name == "daily_super_bowl":
        exp = [
            d["sb_national_day"][mask].astype(float),
            d["sb_national_next_day"][mask].astype(float),
            ((d["any_game_day"][mask] == 1) & (d["sb_national_day"][mask] == 0)).astype(float),
            ((d["any_next_day"][mask] == 1) & (d["sb_national_next_day"][mask] == 0)).astype(float),
        ]
        en = ["sb_national_day", "sb_national_next_day", "other_game_day", "other_next_day"]
        targets = ["sb_national_day", "sb_national_next_day"]
    elif spec_name == "daily_win_loss":
        exp = [
            d["win_only_day"][mask].astype(float),
            d["loss_only_day"][mask].astype(float),
            d["mixed_outcome_day"][mask].astype(float),
            d["win_only_next_day"][mask].astype(float),
            d["loss_only_next_day"][mask].astype(float),
            d["mixed_outcome_next_day"][mask].astype(float),
        ]
        en = [
            "win_only_day", "loss_only_day", "mixed_outcome_day",
            "win_only_next_day", "loss_only_next_day", "mixed_outcome_next_day",
        ]
        targets = en[:]
    else:
        raise ValueError(f"Unknown daily spec: {spec_name}")

    return np.column_stack(exp + nuis), en + nn, targets


def fit_pooled_cities(
    city_data: dict[str, dict[str, np.ndarray]],
    cities: list[str],
    spec_name: str,
    outcome_col: str,
    builder_fn,
    mask_fn,
    is_daily: bool = False,
    compute_het_wald: bool = False,
) -> dict[str, Any]:
    """
    Stack eligible cities with city-specific strata, city-specific clusters, and
    city-interacted nuisance terms; compute pooled estimate, city x exposure
    heterogeneity Wald test, and Paule-Mandel + HKSJ random-effects sensitivity.
    """
    city_fits: dict[str, Any] = {}
    xs_list, ys_list, off_list, str_list, cl_list = [], [], [], [], []
    str_offset = 0
    cl_offset = 0
    shared_exp_names: list[str] = []
    targets: list[str] = []
    city_nuis_blocks: list[tuple[str, np.ndarray, list[str]]] = []

    for c in cities:
        d = city_data[c]
        mask = mask_fn(c, d) & (~np.isnan(d[outcome_col]))
        if int(mask.sum()) == 0:
            continue
        X_c, names_c, t_c = builder_fn(d, spec_name, mask)
        y_c = d[outcome_col][mask]
        off_c = np.zeros(len(y_c), dtype=np.float64) if is_daily else d["log_offset"][mask]
        _, s_c = np.unique(d["stratum_idx"][mask], return_inverse=True)
        _, cl_c = np.unique(d["cluster_idx"][mask], return_inverse=True)

        fit_c = fit_conditional_poisson(s_c, y_c, X_c, names_c, off_c, cl_c)
        city_fits[c] = _compact_fit(fit_c, t_c)

        # Split X_c into exposure columns vs nuisance columns
        nuis_start = next(i for i, nm in enumerate(names_c) if nm == "rcs_0")
        exp_names_c = names_c[:nuis_start]
        if not shared_exp_names:
            shared_exp_names = exp_names_c
            targets = t_c
        xs_list.append(X_c[:, :nuis_start])
        city_nuis_blocks.append((c, X_c[:, nuis_start:], names_c[nuis_start:]))
        ys_list.append(y_c)
        off_list.append(off_c)
        str_list.append(s_c + str_offset)
        cl_list.append(cl_c + cl_offset)
        str_offset += int(s_c.max() + 1)
        cl_offset += int(cl_c.max() + 1)

    if not xs_list:
        return {"cities": city_fits, "pooled": None, "meta_re": {}}

    # Assemble stacked pooled design matrix with city-interacted nuisance blocks
    n_rows_per_city = [len(arr) for arr in ys_list]
    n_tot = sum(n_rows_per_city)
    X_exp_stack = np.vstack(xs_list)
    nuis_cols_stack = []
    nuis_names_stack = []
    row_cursor = 0
    for idx_c, (c, Xn, nnames) in enumerate(city_nuis_blocks):
        nr = n_rows_per_city[idx_c]
        block = np.zeros((n_tot, Xn.shape[1]), dtype=np.float64)
        block[row_cursor : row_cursor + nr, :] = Xn
        nuis_cols_stack.append(block)
        nuis_names_stack.extend([f"{c}__{nm}" for nm in nnames])
        row_cursor += nr

    X_pool = np.hstack([X_exp_stack] + nuis_cols_stack)
    names_pool = shared_exp_names + nuis_names_stack
    y_pool = np.concatenate(ys_list)
    off_pool = np.concatenate(off_list)
    s_pool = np.concatenate(str_list)
    cl_pool = np.concatenate(cl_list)

    pooled_raw = fit_conditional_poisson(s_pool, y_pool, X_pool, names_pool, off_pool, cl_pool)
    pooled_compact = _compact_fit(pooled_raw, targets)

    # Extra contrasts on pooled fit where defined
    contrasts = {}
    if spec_name == "mod_win_loss":
        ct = wald_contrast(pooled_raw, "loss_only_post_0_4h", "win_only_post_0_4h")
        if ct:
            contrasts["loss_vs_win"] = ct
    elif spec_name == "mod_playoff_win_loss":
        ct = wald_contrast(pooled_raw, "playoff_loss_only_post_0_4h", "playoff_win_only_post_0_4h")
        if ct:
            contrasts["playoff_loss_vs_win"] = ct
    elif spec_name == "mod_home_away":
        ct = wald_contrast(pooled_raw, "home_only_in_game", "away_only_in_game")
        if ct:
            contrasts["home_vs_away"] = ct
    elif spec_name == "mod_close":
        ct1 = wald_contrast(pooled_raw, "close_in_game", "nonclose_in_game")
        ct2 = wald_contrast(pooled_raw, "close_post_only", "nonclose_post_only")
        if ct1:
            contrasts["close_vs_nonclose_in_game"] = ct1
        if ct2:
            contrasts["close_vs_nonclose_post"] = ct2
    elif spec_name == "mod_ot":
        ct = wald_contrast(pooled_raw, "ot_in_game", "non_ot_in_game")
        if ct:
            contrasts["ot_vs_nonot_in_game"] = ct
    elif spec_name == "daily_win_loss":
        ct1 = wald_contrast(pooled_raw, "loss_only_day", "win_only_day")
        ct2 = wald_contrast(pooled_raw, "loss_only_next_day", "win_only_next_day")
        if ct1:
            contrasts["loss_vs_win_day"] = ct1
        if ct2:
            contrasts["loss_vs_win_next_day"] = ct2

    # Two-stage Paule-Mandel + HKSJ meta-analysis + city x exposure Wald test per target
    meta_re: dict[str, Any] = {}
    het_wald: dict[str, Any] = {}
    active_cities = [c for c in cities if c in city_fits]

    for t in targets:
        y_vals, se_vals = [], []
        for c in active_cities:
            td = city_fits[c]["terms"].get(t, {})
            if td.get("estimable"):
                y_vals.append(td["beta"])
                se_vals.append(td["se_cluster"])
        if len(y_vals) >= 2:
            mres = meta_pm_hksj(y_vals, se_vals)
            if mres:
                meta_re[t] = mres

        # City x exposure interaction Wald test (add interaction columns for non-ref cities)
        if compute_het_wald and len(active_cities) >= 2 and t in shared_exp_names:
            t_idx = shared_exp_names.index(t)
            inter_cols = []
            inter_names = []
            rc = 0
            for idx_c, c in enumerate(active_cities):
                nr = n_rows_per_city[idx_c]
                if idx_c > 0:
                    vec = np.zeros((n_tot, 1), dtype=np.float64)
                    vec[rc : rc + nr, 0] = X_exp_stack[rc : rc + nr, t_idx]
                    inter_cols.append(vec)
                    inter_names.append(f"inter_{c}__{t}")
                rc += nr
            if inter_cols:
                X_int = np.hstack([X_pool] + inter_cols)
                int_fit = fit_conditional_poisson(s_pool, y_pool, X_int, names_pool + inter_names, off_pool, cl_pool)
                wj = wald_joint_zero(int_fit, inter_names)
                if wj:
                    het_wald[t] = wj

    return {
        "cities": city_fits,
        "pooled": pooled_compact,
        "contrasts": contrasts,
        "meta_re": meta_re,
        "het_wald": het_wald,
    }


def _compact_fit(fit: dict[str, Any], target_terms: list[str]) -> dict[str, Any]:
    # Keep target terms + pre_2h / in_game / post_0_4h summary diagnostics without large matrices
    keep_keys = list(dict.fromkeys(target_terms + [k for k in fit.get("terms", {}) if k in {"pre_2h", "in_game", "post_0_4h", "extra_concurrent_games"}]))
    return {
        "converged": fit.get("converged", False),
        "near_singular": fit.get("near_singular", False),
        "max_score_abs": fit.get("max_score_abs"),
        "phi": fit.get("phi"),
        "n_obs_active": fit.get("n_obs_active"),
        "n_strata_active": fit.get("n_strata_active"),
        "n_clusters": fit.get("n_clusters"),
        "total_events": fit.get("total_events"),
        "dropped_cols": fit.get("dropped_cols", []),
        "terms": {k: fit["terms"][k] for k in keep_keys if k in fit.get("terms", {})},
    }


# ---------------------------------------------------------------------------
# Main Orchestration
# ---------------------------------------------------------------------------

def fmt_irr(td: dict[str, Any] | None) -> str:
    if not td or not td.get("estimable"):
        return "NE"
    return f"{td['irr']:.3f} ({td['ci_low']:.3f}–{td['ci_high']:.3f})"


def run_all() -> None:
    t_start = time.time()
    OUT_RESULTS_JSON.parent.mkdir(parents=True, exist_ok=True)

    hourly = load_hourly_panel()
    daily = load_daily_panel()

    all_mask_h = lambda c, d: np.ones(len(d["year"]), dtype=bool)
    all_mask_d = lambda c, d: (d["is_valid_day"] == 1)

    results: dict[str, Any] = {
        "metadata": {
            "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "hourly_cities": list(hourly.keys()),
            "daily_cities": list(daily.keys()),
            "excluded_from_arrest_low_acuity": ["minneapolis"],
        },
        "primary_tiers": defaultdict(dict),
        "modifiers": defaultdict(dict),
        "sensitivities": defaultdict(dict),
        "cincinnati_sb_local": {},
        "fdr_families": {},
    }

    # 1. Co-Primary Salience Tiers
    primary_specs = ["tier_all_big4", "tier_nfl", "tier_playoffs", "tier_super_bowl"]
    for spec in primary_specs:
        for oc in OUTCOMES:
            res = fit_pooled_cities(
                hourly, ELIGIBLE_HOURLY[oc], spec, oc, build_hourly_design, all_mask_h, compute_het_wald=True
            )
            results["primary_tiers"][spec][oc] = res
        print(f"[MODEL] Primary {spec} complete ({time.time() - t_start:.1f}s)", flush=True)

    # Cincinnati local Super Bowl descriptive check (4 hours in Feb 2022)
    cin = hourly["cincinnati"]
    sb_loc = cin["sb_local_in_game"]
    for oc in OUTCOMES:
        y_loc = cin[oc]
        ev = int(np.sum(y_loc[sb_loc == 1]))
        base_m = float(np.mean(y_loc[(cin["any_in_game"] == 0) & (cin["hour"].isin([18, 19, 20, 21]) if hasattr(cin["hour"], "isin") else np.isin(cin["hour"], [18, 19, 20, 21]))]))
        results["cincinnati_sb_local"][oc] = {
            "exposed_hours": int(np.sum(sb_loc == 1)),
            "events": ev,
            "evening_baseline_mean_per_hr": round(base_m, 4),
            "crude_rr_vs_evening": round((ev / 4.0) / base_m, 3) if base_m > 0 else None,
        }

    # 2. Pre-Specified Effect Modifiers
    mod_specs = ["mod_win_loss", "mod_playoff_win_loss", "mod_home_away", "mod_close", "mod_ot", "mod_sport"]
    for spec in mod_specs:
        for oc in OUTCOMES:
            res = fit_pooled_cities(hourly, ELIGIBLE_HOURLY[oc], spec, oc, build_hourly_design, all_mask_h)
            results["modifiers"][spec][oc] = res
        print(f"[MODEL] Modifier {spec} complete ({time.time() - t_start:.1f}s)", flush=True)

    # 3. Sensitivity Analyses
    # S1: NYC 2018-2025 (NYC & pooled across primary tiers)
    mask_nyc_18 = lambda c, d: (d["year"] >= 2018) if c == "nyc" else np.ones(len(d["year"]), dtype=bool)
    for spec in ["tier_all_big4", "tier_nfl", "tier_playoffs", "mod_win_loss"]:
        for oc in OUTCOMES:
            results["sensitivities"][f"nyc_2018_2025__{spec}"][oc] = fit_pooled_cities(
                hourly, ELIGIBLE_HOURLY[oc], spec, oc, build_hourly_design, mask_nyc_18
            )

    # S2: FINAL scene codes (NYC & Minneapolis separately + pooled where both valid)
    for spec in ["tier_all_big4", "tier_nfl", "tier_playoffs"]:
        for oc in OUTCOMES:
            elig_fin = [c for c in ELIGIBLE_HOURLY[oc] if c in {"nyc", "minneapolis"}]
            results["sensitivities"][f"final_codes__{spec}"][oc] = fit_pooled_cities(
                hourly, elig_fin, spec, f"final_{oc}", build_hourly_design, all_mask_h
            )

    # S3: No-stadium exclusion
    for spec in ["tier_all_big4", "tier_nfl", "tier_playoffs", "mod_home_away"]:
        for oc in OUTCOMES:
            results["sensitivities"][f"nostad__{spec}"][oc] = fit_pooled_cities(
                hourly, ELIGIBLE_HOURLY[oc], spec, f"nostad_{oc}", build_hourly_design, all_mask_h
            )

    # S4: Non-COVID (exclude 2020-03-01 to 2021-12-31)
    mask_nocovid = lambda c, d: (d["is_covid_era"] == 0)
    for spec in ["tier_all_big4", "tier_nfl", "tier_playoffs"]:
        for oc in OUTCOMES:
            results["sensitivities"][f"no_covid__{spec}"][oc] = fit_pooled_cities(
                hourly, ELIGIBLE_HOURLY[oc], spec, oc, build_hourly_design, mask_nocovid
            )

    # S5: Exclude DST transition Sundays
    mask_nodst = lambda c, d: (d["is_dst_transition"] == 0)
    for spec in ["tier_all_big4", "tier_nfl"]:
        for oc in OUTCOMES:
            results["sensitivities"][f"no_dst__{spec}"][oc] = fit_pooled_cities(
                hourly, ELIGIBLE_HOURLY[oc], spec, oc, build_hourly_design, mask_nodst
            )

    # S6: Fixed-offset [T0, T0+3h) and [T0+3h, T0+7h)
    for oc in OUTCOMES:
        results["sensitivities"]["fixed_offset"][oc] = fit_pooled_cities(
            hourly, ELIGIBLE_HOURLY[oc], "sens_fixed_offset", oc, build_hourly_design, all_mask_h
        )

    # S7: 4-city Daily Cohort (including Milwaukee)
    daily_specs = ["daily_all_big4", "daily_nfl", "daily_playoffs", "daily_super_bowl", "daily_win_loss"]
    for spec in daily_specs:
        for oc in OUTCOMES:
            results["sensitivities"][spec][oc] = fit_pooled_cities(
                daily, ELIGIBLE_DAILY[oc], spec, oc, build_daily_design, all_mask_d, is_daily=True, compute_het_wald=True
            )
    print(f"[MODEL] All sensitivities complete ({time.time() - t_start:.1f}s)", flush=True)

    # 4. Benjamini-Hochberg FDR Multiplicity Adjustments
    # Family 1: Co-primary clinical endpoints x primary salience tier exposure terms (pooled)
    fdr1_refs = []
    fdr1_pvals = []
    spec_targets = {
        "tier_all_big4": ["pre_2h", "in_game", "post_0_4h"],
        "tier_nfl": ["nfl_in_game", "nfl_post_only"],
        "tier_playoffs": ["playoff_in_game", "playoff_post_only"],
        "tier_super_bowl": ["sb_national_in_game", "sb_national_post_only"],
    }
    for spec, tlist in spec_targets.items():
        for oc in OUTCOMES:
            pool = results["primary_tiers"][spec][oc].get("pooled")
            if not pool:
                continue
            for t in tlist:
                td = pool["terms"].get(t, {})
                if td.get("estimable"):
                    fdr1_refs.append((spec, oc, t, td))
                    fdr1_pvals.append(td["p_value"])
    q1 = bh_fdr(fdr1_pvals)
    for (spec, oc, t, td), qv in zip(fdr1_refs, q1):
        td["q_bh"] = float(qv)

    # Family 2: Secondary subgroup modifier pooled terms & contrasts
    fdr2_refs = []
    fdr2_pvals = []
    mod_targets = {
        "mod_win_loss": ["win_only_post_0_4h", "loss_only_post_0_4h", "mixed_outcome_post_0_4h"],
        "mod_playoff_win_loss": ["playoff_win_only_post_0_4h", "playoff_loss_only_post_0_4h"],
        "mod_home_away": ["home_only_in_game", "away_only_in_game", "both_home_away_in_game"],
        "mod_close": ["close_in_game", "nonclose_in_game", "close_post_only", "nonclose_post_only"],
        "mod_ot": ["ot_in_game", "non_ot_in_game"],
        "mod_sport": ["nfl_in_game", "mlb_in_game", "nba_in_game", "nhl_in_game"],
    }
    for spec, tlist in mod_targets.items():
        for oc in OUTCOMES:
            res_obj = results["modifiers"][spec][oc]
            pool = res_obj.get("pooled")
            if pool:
                for t in tlist:
                    td = pool["terms"].get(t, {})
                    if td.get("estimable"):
                        fdr2_refs.append(td)
                        fdr2_pvals.append(td["p_value"])
            for _, ct in (res_obj.get("contrasts") or {}).items():
                fdr2_refs.append(ct)
                fdr2_pvals.append(ct["p_value"])
    q2 = bh_fdr(fdr2_pvals)
    for ref, qv in zip(fdr2_refs, q2):
        ref["q_bh"] = float(qv)

    results["fdr_families"] = {
        "primary_tiers_m": len(fdr1_pvals),
        "modifiers_m": len(fdr2_pvals),
    }

    # Verify convergence & finiteness across all models
    bad_models = []
    def _audit_tree(node: Any, path: str) -> None:
        if isinstance(node, dict):
            if "converged" in node and "terms" in node:
                if not node["converged"] or (node.get("max_score_abs") or 0) > 1e-5:
                    bad_models.append((path, node.get("converged"), node.get("max_score_abs"), node.get("near_singular")))
                for t, td in node["terms"].items():
                    if td.get("estimable"):
                        for k in ("beta", "se_cluster", "irr", "ci_low", "ci_high", "p_value"):
                            if not math.isfinite(td[k]):
                                bad_models.append((f"{path}.{t}.{k}", td[k]))
            else:
                for k, v in node.items():
                    _audit_tree(v, f"{path}.{k}")

    _audit_tree(results["primary_tiers"], "primary_tiers")
    _audit_tree(results["modifiers"], "modifiers")
    _audit_tree(results["sensitivities"], "sensitivities")
    results["metadata"]["convergence_warnings"] = bad_models
    print(f"[AUDIT] Checked convergence/finiteness across all fitted models: {len(bad_models)} warnings.", flush=True)

    # Convert defaultdicts to plain dicts for JSON dump
    results["primary_tiers"] = dict(results["primary_tiers"])
    results["modifiers"] = dict(results["modifiers"])
    results["sensitivities"] = dict(results["sensitivities"])

    with OUT_RESULTS_JSON.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"[SAVED] {OUT_RESULTS_JSON} ({time.time() - t_start:.1f}s)", flush=True)

    export_table1()
    export_results_summary(results)


# ---------------------------------------------------------------------------
# Table 1 & Results Summary Exporters
# ---------------------------------------------------------------------------

def export_table1() -> None:
    val = json.loads(VAL_SUMMARY_PATH.read_text(encoding="utf-8"))
    games = val["games"]
    hc = val["panel_hourly"]["cities"]
    dc = val["panel_daily"]["cities"]

    city_meta = [
        ("nyc", "New York City, NY", "2015–2025", "Hourly (FDNY)", "8 (NYG, NYJ, NYY, NYM, NYK, BKN, NYR, NYI)", "Hourly"),
        ("cincinnati", "Cincinnati, OH", "2015–2025", "Hourly (CFD)", "2 (CIN Bengals, CIN Reds)", "Hourly"),
        ("minneapolis", "Minneapolis, MN", "2021–2025", "Hourly (MFD Fire)", "4 (MIN Vikings, Twins, Wolves, Wild)", "Hourly"),
        ("milwaukee", "Milwaukee, WI", "2015–2023", "Daily (MFD Final)", "2 local + regional NFL (MIL Bucks, Brewers, GB)", "Daily"),
    ]

    rows = []
    tot_games = tot_reg = tot_pl = tot_nfl = 0
    tot_ems = tot_cp = tot_ca = tot_st = tot_tr = tot_la = 0
    tot_hours = tot_days = 0

    for ckey, label, span, gran, teams, unit_type in city_meta:
        cg = [v for k, v in games.items() if k.startswith(f"{ckey}|")]
        g_tot = sum(x["total"] for x in cg)
        g_reg = sum(x["regular"] for x in cg)
        g_pl = sum(x["playoff"] for x in cg)
        g_nfl = games.get(f"{ckey}|NFL", {}).get("total", 0)

        if unit_type == "Hourly":
            src = hc[ckey]
            units_str = f"{src['hours']:,} hrs"
            tot_hours += src["hours"]
        else:
            src = dc[ckey]
            units_str = f"{src['valid_days']:,} / {src['total_days']:,} days"
            tot_days += src["valid_days"]

        tots = src["totals"]
        nostad = src["nostad_totals"]
        stad_pct = round(100.0 * (1.0 - nostad["all_ems"] / tots["all_ems"]), 2)

        tot_games += g_tot
        tot_reg += g_reg
        tot_pl += g_pl
        tot_nfl += g_nfl
        tot_ems += tots["all_ems"]
        tot_cp += tots["cardiac_chest_pain"]
        tot_ca += tots["cardiac_arrest"]
        tot_st += tots["stroke_cva"]
        tot_tr += tots["trauma_intox_control"]
        tot_la += tots["low_acuity_control"]

        rows.append({
            "City": label,
            "Period": span,
            "Source & Resolution": gran,
            "Franchises": teams,
            "Analyzed Units": units_str,
            "Big-4 Games (Reg / Playoff)": f"{g_tot:,} ({g_reg:,} / {g_pl:,})",
            "NFL Games": f"{g_nfl:,}",
            "All EMS Calls": f"{tots['all_ems']:,}",
            "Cardiac / Chest Pain": f"{tots['cardiac_chest_pain']:,}",
            "Cardiac Arrest": "NA (Fire)" if ckey == "minneapolis" else f"{tots['cardiac_arrest']:,}",
            "Stroke / CVA": f"{tots['stroke_cva']:,}",
            "Trauma / Intox Control": f"{tots['trauma_intox_control']:,}",
            "Low-Acuity Control": "NA (Fire)" if ckey == "minneapolis" else f"{tots['low_acuity_control']:,}",
            "Stadium Buffer Share": f"{stad_pct:.2f}%",
        })

    rows.append({
        "City": "Total / Combined",
        "Period": "2015–2025",
        "Source & Resolution": "3 Hourly + 1 Daily",
        "Franchises": "16+ local + 11 National SBs",
        "Analyzed Units": f"{tot_hours:,} hrs + {tot_days:,} Milw. days",
        "Big-4 Games (Reg / Playoff)": f"{tot_games:,} ({tot_reg:,} / {tot_pl:,})",
        "NFL Games": f"{tot_nfl:,}",
        "All EMS Calls": f"{tot_ems:,}",
        "Cardiac / Chest Pain": f"{tot_cp:,}",
        "Cardiac Arrest": f"{tot_ca:,}",
        "Stroke / CVA": f"{tot_st:,}",
        "Trauma / Intox Control": f"{tot_tr:,}",
        "Low-Acuity Control": f"{tot_la:,}",
        "Stadium Buffer Share": "2.11%–17.46%",
    })

    cols = list(rows[0].keys())
    with OUT_TABLE1_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    md_lines = [
        "# Table 1. Multi-City Cohort Characteristics, Professional Sports Exposure Counts, and EMS Activation Volumes (2015–2025)",
        "",
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for r in rows:
        md_lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    md_lines.append("")
    md_lines.append("*Notes:* Minneapolis is limited to `Agency_Type == 'FIRE'` co-response calls (cardiac arrest and low-acuity sick calls excluded from pooled denominators). Milwaukee reflects `Final` MPDS categorization (`2015–2023`, excluding 13 truncated year-end portal dates). National Super Bowl exposures cover all 11 championship Sundays (`2015–2025`).")
    OUT_TABLE1_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"[SAVED] {OUT_TABLE1_CSV} and {OUT_TABLE1_MD}", flush=True)


def export_results_summary(results: dict[str, Any]) -> None:
    lines: list[str] = [
        "# Phase 3 Statistical Modeling Results Summary",
        "",
        f"*Generated:* `{results['metadata']['generated_utc']}`  ",
        f"*Convergence / finiteness warnings:* `{len(results['metadata']['convergence_warnings'])}`",
        "",
        "---",
        "",
        "## 1. Co-Primary Salience Tiers (Primary Hourly Cohort: NYC + Cincinnati + Minneapolis)",
        "",
    ]

    tier_defs = [
        ("tier_all_big4", "All Big-4 Games (`window_state`: Pre-game `-2h`, In-game, Post-game `0–4h`)", ["pre_2h", "in_game", "post_0_4h"]),
        ("tier_nfl", "NFL Games (`nfl_in_game`, `nfl_post_only`)", ["nfl_in_game", "nfl_post_only"]),
        ("tier_playoffs", "Postseason / Playoff Games (`playoff_in_game`, `playoff_post_only`)", ["playoff_in_game", "playoff_post_only"]),
        ("tier_super_bowl", "National Super Bowl Broadcast (`sb_national_in_game`, `sb_national_post_only`)", ["sb_national_in_game", "sb_national_post_only"]),
    ]

    for spec, title, terms in tier_defs:
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Outcome | Term | Pooled IRR (95% CI) | p | BH q | phi | NYC IRR | Cincy IRR | Mpls IRR | Het p | I² | PM-HKSJ RE IRR (95% CI) |")
        lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for oc in OUTCOMES:
            res = results["primary_tiers"][spec][oc]
            pool = res["pooled"]
            cities = res["cities"]
            meta = res["meta_re"]
            het = res["het_wald"]
            for t in terms:
                td = pool["terms"].get(t, {})
                nyc_s = fmt_irr(cities.get("nyc", {}).get("terms", {}).get(t))
                cin_s = fmt_irr(cities.get("cincinnati", {}).get("terms", {}).get(t))
                mpls_s = "NA" if "minneapolis" not in cities else fmt_irr(cities["minneapolis"]["terms"].get(t))
                p_str = f"{td.get('p_value', 1.0):.4f}" if td.get("estimable") else "NE"
                q_str = f"{td.get('q_bh', 1.0):.4f}" if td.get("estimable") else "NE"
                phi_str = f"{pool['phi']:.2f}"
                het_p = f"{het[t]['p_value']:.4f}" if t in het else "—"
                if t in meta:
                    m = meta[t]
                    i2_str = f"{100.0 * m['I2']:.1f}%"
                    re_str = f"{m['irr_re']:.3f} ({m['ci_low_hksj']:.3f}–{m['ci_high_hksj']:.3f})"
                else:
                    i2_str = "—"
                    re_str = "—"
                lines.append(f"| `{oc}` | `{t}` | {fmt_irr(td)} | {p_str} | {q_str} | {phi_str} | {nyc_s} | {cin_s} | {mpls_s} | {het_p} | {i2_str} | {re_str} |")
        lines.append("")

    # Subgroup modifiers
    lines.append("---")
    lines.append("")
    lines.append("## 2. Pre-Specified Effect Modifiers (Pooled Hourly Models + Contrast Wald Tests)")
    lines.append("")
    mod_defs = [
        ("mod_win_loss", "Post-Game Outcome (`win_only` vs `loss_only` vs `mixed`)", ["win_only_post_0_4h", "loss_only_post_0_4h", "mixed_outcome_post_0_4h"], "loss_vs_win"),
        ("mod_playoff_win_loss", "Playoff Post-Game Outcome (`playoff_win` vs `playoff_loss`)", ["playoff_win_only_post_0_4h", "playoff_loss_only_post_0_4h"], "playoff_loss_vs_win"),
        ("mod_home_away", "Game Location (`home_only` vs `away_only` in-game)", ["home_only_in_game", "away_only_in_game", "both_home_away_in_game"], "home_vs_away"),
        ("mod_close", "Game Closeness (`close` vs `nonclose`)", ["close_in_game", "nonclose_in_game", "close_post_only", "nonclose_post_only"], "close_vs_nonclose_in_game"),
        ("mod_ot", "Overtime / Extra Innings (`ot_in_game` vs `non_ot_in_game`)", ["ot_in_game", "non_ot_in_game"], "ot_vs_nonot_in_game"),
        ("mod_sport", "Individual League In-Game (`NFL`, `MLB`, `NBA`, `NHL`)", ["nfl_in_game", "mlb_in_game", "nba_in_game", "nhl_in_game"], None),
    ]
    for spec, title, terms, cname in mod_defs:
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Outcome | Term | Pooled IRR (95% CI) | p | BH q | Contrast Ratio (p, BH q) |")
        lines.append("|---|---|---:|---:|---:|---|")
        for oc in OUTCOMES:
            res = results["modifiers"][spec][oc]
            pool = res["pooled"]
            ct = (res.get("contrasts") or {}).get(cname) if cname else None
            ct_str = f"{ct['ratio_irr']:.3f} ({ct['ci_low']:.3f}–{ct['ci_high']:.3f}; p={ct['p_value']:.4f}, q={ct.get('q_bh', 1.0):.4f})" if ct else "—"
            for idx_t, t in enumerate(terms):
                td = pool["terms"].get(t, {})
                p_str = f"{td.get('p_value', 1.0):.4f}" if td.get("estimable") else "NE"
                q_str = f"{td.get('q_bh', 1.0):.4f}" if td.get("estimable") else "NE"
                lines.append(f"| `{oc}` | `{t}` | {fmt_irr(td)} | {p_str} | {q_str} | {ct_str if idx_t == 0 else ''} |")
        lines.append("")

    # Daily 4-city summary
    lines.append("---")
    lines.append("")
    lines.append("## 3. 4-City Daily Cohort Results (NYC + Cincinnati + Minneapolis + Milwaukee)")
    lines.append("")
    daily_defs = [
        ("daily_all_big4", ["any_game_day", "any_next_day"]),
        ("daily_nfl", ["nfl_day", "nfl_next_day"]),
        ("daily_playoffs", ["playoff_day", "playoff_next_day"]),
        ("daily_super_bowl", ["sb_national_day", "sb_national_next_day"]),
        ("daily_win_loss", ["win_only_day", "loss_only_day", "win_only_next_day", "loss_only_next_day"]),
    ]
    for spec, terms in daily_defs:
        lines.append(f"### `{spec}`")
        lines.append("")
        lines.append("| Outcome | Term | Pooled IRR (95% CI) | p | Milwaukee IRR | Het p |")
        lines.append("|---|---|---:|---:|---:|---:|")
        for oc in OUTCOMES:
            res = results["sensitivities"][spec][oc]
            pool = res["pooled"]
            mil = res["cities"].get("milwaukee", {}).get("terms", {}).get(terms[0])
            for t in terms:
                td = pool["terms"].get(t, {})
                mil_t = res["cities"].get("milwaukee", {}).get("terms", {}).get(t)
                het_p = f"{res['het_wald'][t]['p_value']:.4f}" if t in res["het_wald"] else "—"
                p_str = f"{td.get('p_value', 1.0):.4f}" if td.get("estimable") else "NE"
                lines.append(f"| `{oc}` | `{t}` | {fmt_irr(td)} | {p_str} | {fmt_irr(mil_t)} | {het_p} |")
        lines.append("")

    # Sensitivity comparison
    lines.append("---")
    lines.append("")
    lines.append("## 4. Sensitivity Comparison Across Core Endpoints (`in_game` / `post_0_4h` Estimates)")
    lines.append("")
    lines.append("| Sensitivity | Endpoint | Exposure | Pooled IRR (95% CI) | p |")
    lines.append("|---|---|---|---:|---:|")
    sens_rows = [
        ("Primary (`tier_all_big4`)", results["primary_tiers"]["tier_all_big4"], ["in_game", "post_0_4h"]),
        ("NYC 2018–2025 (`tier_all_big4`)", results["sensitivities"]["nyc_2018_2025__tier_all_big4"], ["in_game", "post_0_4h"]),
        ("FINAL Codes (`tier_all_big4`, NYC+Mpls)", results["sensitivities"]["final_codes__tier_all_big4"], ["in_game", "post_0_4h"]),
        ("No-Stadium (`tier_all_big4`)", results["sensitivities"]["nostad__tier_all_big4"], ["in_game", "post_0_4h"]),
        ("Non-COVID (`tier_all_big4`)", results["sensitivities"]["no_covid__tier_all_big4"], ["in_game", "post_0_4h"]),
        ("No-DST (`tier_all_big4`)", results["sensitivities"]["no_dst__tier_all_big4"], ["in_game", "post_0_4h"]),
        ("Fixed Offset `[T0, T0+3h)` / `[T0+3h, T0+7h)`", results["sensitivities"]["fixed_offset"], ["in_game_fixed_3h", "post_fixed_only"]),
        ("NFL Primary (`tier_nfl`)", results["primary_tiers"]["tier_nfl"], ["nfl_in_game", "nfl_post_only"]),
        ("NFL NYC 2018–2025", results["sensitivities"]["nyc_2018_2025__tier_nfl"], ["nfl_in_game", "nfl_post_only"]),
        ("NFL No-Stadium", results["sensitivities"]["nostad__tier_nfl"], ["nfl_in_game", "nfl_post_only"]),
        ("Playoffs Primary (`tier_playoffs`)", results["primary_tiers"]["tier_playoffs"], ["playoff_in_game", "playoff_post_only"]),
        ("Playoffs No-Stadium", results["sensitivities"]["nostad__tier_playoffs"], ["playoff_in_game", "playoff_post_only"]),
    ]
    for label, block, tlist in sens_rows:
        for oc in ["cardiac_chest_pain", "cardiac_arrest", "stroke_cva", "trauma_intox_control", "low_acuity_control"]:
            pool = block[oc]["pooled"]
            for t in tlist:
                td = pool["terms"].get(t, {})
                p_str = f"{td.get('p_value', 1.0):.4f}" if td.get("estimable") else "NE"
                lines.append(f"| {label} | `{oc}` | `{t}` | {fmt_irr(td)} | {p_str} |")

    OUT_SUMMARY_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[SAVED] {OUT_SUMMARY_MD}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="Run synthetic conditional-vs-unconditional unit test and exit.")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    run_all()


if __name__ == "__main__":
    main()

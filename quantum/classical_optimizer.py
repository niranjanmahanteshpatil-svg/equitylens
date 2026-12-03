"""
quantum/classical_optimizer.py — Classical Markowitz Baseline
==============================================================
Implements the classical mean-variance portfolio optimization as a baseline
to compare against the quantum approach.

WHAT IS MARKOWITZ OPTIMIZATION?
---------------------------------
Harry Markowitz (1952) showed that for a given expected return, there is a
portfolio with the minimum possible risk. The collection of all such portfolios
forms the "efficient frontier."

The classical formulation minimises:

    portfolio variance = w^T Σ w

subject to:
    - sum of weights = 1
    - each weight >= 0  (no short-selling)
    - expected return >= target_return

where:
  w  = weight vector  (w[i] = fraction of portfolio in asset i)
  Σ  = covariance matrix

This is a continuous (not binary) optimization, solved exactly by SciPy.

We also implement brute-force binary search (try all 2^n combinations) so we
can directly compare the same binary problem as QAOA solves.
"""

import time
import numpy as np
from scipy.optimize import minimize
from typing import List, Dict, Any

from quantum.portfolio_qubo import Asset, PortfolioSpec, build_qubo, evaluate_qubo


# ---------------------------------------------------------------------------
# BRUTE-FORCE BINARY OPTIMIZER
# ---------------------------------------------------------------------------

def brute_force_binary(spec: PortfolioSpec) -> Dict[str, Any]:
    """
    Try every possible binary combination and find the one with the lowest
    QUBO objective value.

    This is the exact classical solution to the same problem QAOA attempts.
    It is only feasible for small n (<=20 assets). For this educational tool
    we use n <= 6, so this is always fast.

    Parameters
    ----------
    spec : PortfolioSpec

    Returns
    -------
    dict with keys:
      selected_assets  : list of Asset
      binary_vector    : numpy array (0/1)
      objective_value  : float (lower is better)
      expected_return  : float (portfolio expected return)
      portfolio_risk   : float (portfolio volatility)
      method           : "Classical Brute-Force"
      execution_time_ms: float
    """
    t_start = time.perf_counter()
    n = spec.n()
    Q = build_qubo(spec)

    best_obj = float("inf")
    best_x = np.zeros(n, dtype=int)

    # Iterate over all 2^n binary combinations
    for mask in range(1 << n):                       # 1 << n  means  2^n
        x = np.array([(mask >> i) & 1 for i in range(n)], dtype=int)

        # Hard constraint: skip if more assets selected than allowed
        if x.sum() > spec.max_assets:
            continue
        # Skip empty portfolio
        if x.sum() == 0:
            continue

        obj = evaluate_qubo(Q, x)
        if obj < best_obj:
            best_obj = obj
            best_x = x.copy()

    t_ms = (time.perf_counter() - t_start) * 1000

    selected = [spec.assets[i] for i in range(n) if best_x[i] == 1]
    ret, risk = portfolio_metrics(best_x, spec)

    return {
        "selected_assets":   selected,
        "binary_vector":     best_x.tolist(),
        "objective_value":   round(best_obj, 6),
        "expected_return":   round(ret * 100, 2),   # as %
        "portfolio_risk":    round(risk * 100, 2),  # as %
        "method":            "Classical Brute-Force",
        "execution_time_ms": round(t_ms, 3),
        "combinations_checked": int(1 << n),
        "feasible":          len(selected) > 0,
    }


# ---------------------------------------------------------------------------
# MARKOWITZ CONTINUOUS OPTIMIZER
# ---------------------------------------------------------------------------

def markowitz_optimize(spec: PortfolioSpec, target_return: float = None) -> Dict[str, Any]:
    """
    Run classical Markowitz mean-variance optimization using SciPy.

    Returns the minimum-risk portfolio that meets the target return,
    or the global minimum-variance portfolio if no target is given.

    Parameters
    ----------
    spec          : PortfolioSpec
    target_return : float or None — target annualised return (decimal, e.g. 0.10)

    Returns
    -------
    dict with continuous weight allocation and performance metrics.
    """
    t_start = time.perf_counter()
    n = spec.n()

    vols = np.array([a.volatility for a in spec.assets])
    rets = np.array([a.expected_return for a in spec.assets])

    if spec.correlation is not None:
        corr = np.array(spec.correlation)
    else:
        corr = np.eye(n)
    cov = np.outer(vols, vols) * corr

    # Objective: minimise portfolio variance
    def portfolio_variance(w):
        return float(w @ cov @ w)

    # Gradient of variance (helps SciPy converge faster)
    def variance_gradient(w):
        return 2 * cov @ w

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]  # weights sum to 1
    if target_return is not None:
        constraints.append({
            "type": "ineq",
            "fun": lambda w: w @ rets - target_return,              # return >= target
        })

    bounds = [(0, 1)] * n                             # long-only (no short selling)
    w0 = np.ones(n) / n                               # start from equal weights

    result = minimize(
        portfolio_variance,
        w0,
        jac=variance_gradient,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 1000, "ftol": 1e-12},
    )

    t_ms = (time.perf_counter() - t_start) * 1000
    w_opt = np.clip(result.x, 0, 1)
    w_opt /= w_opt.sum()   # re-normalise after clipping

    port_ret  = float(w_opt @ rets)
    port_risk = float(np.sqrt(w_opt @ cov @ w_opt))

    allocations = [
        {"symbol": spec.assets[i].symbol, "weight_pct": round(w_opt[i] * 100, 1)}
        for i in range(n)
    ]

    return {
        "weights":          w_opt.tolist(),
        "allocations":      allocations,
        "expected_return":  round(port_ret * 100, 2),
        "portfolio_risk":   round(port_risk * 100, 2),
        "sharpe_estimate":  round(port_ret / (port_risk + 1e-9), 3),
        "method":           "Classical Markowitz (SciPy SLSQP)",
        "execution_time_ms": round(t_ms, 3),
        "converged":        result.success,
        "feasible":         True,
    }


# ---------------------------------------------------------------------------
# HELPER — portfolio metrics for a binary vector
# ---------------------------------------------------------------------------

def portfolio_metrics(x: np.ndarray, spec: PortfolioSpec):
    """
    Compute expected return and volatility for a binary portfolio selection.

    Parameters
    ----------
    x    : binary numpy array — 1 = selected, 0 = excluded
    spec : PortfolioSpec

    Returns
    -------
    (expected_return, portfolio_volatility) — both as decimals
    """
    n = spec.n()
    if x.sum() == 0:
        return 0.0, 0.0

    # Equal-weight the selected assets
    selected_idx = [i for i in range(n) if x[i] == 1]
    k = len(selected_idx)
    w = np.zeros(n)
    for i in selected_idx:
        w[i] = 1.0 / k

    vols = np.array([a.volatility for a in spec.assets])
    rets = np.array([a.expected_return for a in spec.assets])

    if spec.correlation is not None:
        corr = np.array(spec.correlation)
    else:
        corr = np.eye(n)
    cov = np.outer(vols, vols) * corr

    port_ret  = float(w @ rets)
    port_risk = float(np.sqrt(w @ cov @ w))
    return port_ret, port_risk

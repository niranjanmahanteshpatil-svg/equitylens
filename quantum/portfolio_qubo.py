"""
quantum/portfolio_qubo.py — Portfolio QUBO Encoder
====================================================
Converts a portfolio optimization problem into a QUBO (Quadratic Unconstrained
Binary Optimization) matrix that can be fed to a quantum optimizer.

WHAT IS A QUBO?
---------------
A QUBO problem is defined by an objective function:

    minimize  x^T Q x

where:
  x  = binary vector  (x[i] = 1 means "include asset i", 0 means "exclude")
  Q  = square matrix  (encodes returns, risks and constraints)

The quantum computer's job is to find the x that minimizes this expression.

HOW WE BUILD Q:
---------------
Our objective is:

    minimize  -λ * (expected return)  +  (1-λ) * (portfolio variance)
              + penalty * (violation of max_assets constraint)

  λ (lambda) = risk appetite from 0.0 (safest) to 1.0 (most aggressive)

The Q matrix diagonal entries encode single-asset terms.
The Q matrix off-diagonal entries encode asset-pair correlation terms.
The penalty rows enforce the "select at most K assets" constraint.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional


# ---------------------------------------------------------------------------
# INPUT DATA STRUCTURES
# ---------------------------------------------------------------------------

@dataclass
class Asset:
    """
    Represents a single investable asset.

    Attributes
    ----------
    symbol       : Short identifier, e.g. "AAPL" or "Asset A"
    expected_return : Annualised expected return as a decimal (e.g. 0.12 = 12%)
    volatility   : Annualised standard deviation as a decimal (e.g. 0.15 = 15%)
    """
    symbol: str
    expected_return: float
    volatility: float


@dataclass
class PortfolioSpec:
    """
    Full specification for a portfolio optimization problem.

    Attributes
    ----------
    assets          : List of Asset objects to consider
    risk_appetite   : λ — 0.0 = minimise risk only, 1.0 = maximise return only
    max_assets      : Maximum number of assets to include (constraint)
    correlation     : Optional NxN correlation matrix. If None, assets treated as uncorrelated.
    penalty_weight  : How strongly to penalise constraint violations (default 3.0)
    """
    assets: List[Asset]
    risk_appetite: float = 0.5         # λ
    max_assets: int = 2
    correlation: Optional[np.ndarray] = None
    penalty_weight: float = 3.0

    def n(self) -> int:
        """Number of assets."""
        return len(self.assets)


# ---------------------------------------------------------------------------
# QUBO BUILDER
# ---------------------------------------------------------------------------

def build_qubo(spec: PortfolioSpec) -> np.ndarray:
    """
    Build the QUBO matrix Q for the given portfolio specification.

    Parameters
    ----------
    spec : PortfolioSpec

    Returns
    -------
    np.ndarray of shape (n, n) — the upper-triangular QUBO matrix.

    Convention
    ----------
    Diagonal Q[i][i]  = single-asset objective term for asset i
    Off-diagonal Q[i][j] (i < j) = interaction term between assets i and j
    """
    n = spec.n()
    lam = np.clip(spec.risk_appetite, 0.0, 1.0)      # λ
    P = spec.penalty_weight                            # penalty weight
    K = spec.max_assets                                # max assets to select

    # --- Build covariance matrix ---
    # If no correlation provided, assume zero correlation (diagonal cov matrix)
    vols = np.array([a.volatility for a in spec.assets])
    if spec.correlation is not None:
        corr = np.array(spec.correlation)
    else:
        corr = np.eye(n)
    cov = np.outer(vols, vols) * corr   # cov[i,j] = σ_i * σ_j * ρ_ij

    # --- Build expected returns vector ---
    ret = np.array([a.expected_return for a in spec.assets])

    # --- Normalise to [0, 1] range so λ slider is meaningful ---
    ret_norm = ret / (ret.max() + 1e-9)
    cov_norm = cov / (cov.max() + 1e-9)

    Q = np.zeros((n, n))

    # --- Diagonal terms: single-asset contribution ---
    for i in range(n):
        # Return term (negative because we MINIMISE, but want max return)
        Q[i][i] += -lam * ret_norm[i]
        # Risk term (variance of single asset)
        Q[i][i] += (1 - lam) * cov_norm[i][i]
        # Penalty term: P * (1 - 2K) * x_i   →   P*(1-2K) on diagonal
        Q[i][i] += P * (1 - 2 * K)

    # --- Off-diagonal terms: asset-pair interactions ---
    for i in range(n):
        for j in range(i + 1, n):
            # Covariance contribution (risk of holding both)
            Q[i][j] += (1 - lam) * 2 * cov_norm[i][j]
            # Penalty term: P * 2 * x_i * x_j  →  2P off-diagonal
            Q[i][j] += P * 2

    return Q


def evaluate_qubo(Q: np.ndarray, x: np.ndarray) -> float:
    """
    Evaluate the QUBO objective for a given binary assignment x.

    Parameters
    ----------
    Q : np.ndarray  — QUBO matrix (n x n)
    x : np.ndarray  — binary vector of length n (0 or 1)

    Returns
    -------
    float — objective value (lower is better)
    """
    return float(x @ Q @ x)


def decode_selection(x: np.ndarray, assets: List[Asset]) -> List[Asset]:
    """
    Convert a binary result vector to the list of selected assets.

    Parameters
    ----------
    x      : binary numpy array of length n
    assets : list of Asset objects

    Returns
    -------
    List of Asset objects where x[i] == 1
    """
    return [assets[i] for i in range(len(x)) if x[i] == 1]

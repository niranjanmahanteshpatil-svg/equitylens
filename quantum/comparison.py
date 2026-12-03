"""
quantum/comparison.py — Quantum vs Classical Comparison Runner
==============================================================
Runs both optimization methods on the same portfolio spec and
returns a unified result dictionary ready for display in the dashboard.
"""

import time
from typing import Dict, Any, Optional

from quantum.portfolio_qubo import PortfolioSpec
from quantum.classical_optimizer import brute_force_binary, markowitz_optimize
from quantum.qaoa_optimizer import qaoa_optimize


def run_comparison(
    spec: PortfolioSpec,
    qaoa_shots: int = 2048,
    run_qaoa: bool = True,
) -> Dict[str, Any]:
    """
    Run classical brute-force, Markowitz, and (optionally) QAOA on the same
    portfolio specification and return a unified comparison result.

    Parameters
    ----------
    spec       : PortfolioSpec — the portfolio problem
    qaoa_shots : int           — shots for QAOA final sampling
    run_qaoa   : bool          — if False, skip QAOA (useful for quick tests)

    Returns
    -------
    dict with keys:
      classical_binary   : result dict from brute_force_binary()
      classical_markowitz: result dict from markowitz_optimize()
      qaoa               : result dict from qaoa_optimize()  (or None)
      agreement          : bool — do classical and quantum agree on selection?
      summary            : str  — one-sentence plain-English summary
    """
    # --- Classical brute-force (exact binary solution) ---
    classical = brute_force_binary(spec)

    # --- Markowitz continuous optimizer ---
    markowitz = markowitz_optimize(spec)

    # --- QAOA quantum-inspired optimizer ---
    qaoa = None
    if run_qaoa:
        try:
            qaoa = qaoa_optimize(spec, shots=qaoa_shots)
        except Exception as e:
            qaoa = {
                "error": str(e),
                "method": "QAOA (failed — see error)",
                "feasible": False,
                "selected_assets": [],
                "expected_return": None,
                "portfolio_risk": None,
                "execution_time_ms": 0,
                "disclaimer": "QAOA execution failed. Classical result is authoritative.",
            }

    # --- Agreement check ---
    agreement = False
    if qaoa and qaoa.get("feasible") and classical.get("feasible"):
        c_syms = sorted(a.symbol for a in classical["selected_assets"])
        q_syms = sorted(a.symbol for a in qaoa["selected_assets"])
        agreement = (c_syms == q_syms)

    # --- Plain-English summary ---
    if not classical["feasible"]:
        summary = "No feasible portfolio found with the given constraints."
    elif qaoa is None:
        summary = (
            f"Classical optimizer selected: "
            f"{', '.join(a.symbol for a in classical['selected_assets'])} "
            f"(expected return {classical['expected_return']}%, "
            f"risk {classical['portfolio_risk']}%)."
        )
    elif agreement:
        summary = (
            f"✅ Classical and quantum optimizers agree: "
            f"select {', '.join(a.symbol for a in classical['selected_assets'])}. "
            f"Expected return {classical['expected_return']}%, risk {classical['portfolio_risk']}%."
        )
    else:
        c_names = ', '.join(a.symbol for a in classical["selected_assets"])
        q_names = ', '.join(a.symbol for a in qaoa["selected_assets"]) if qaoa["feasible"] else "none"
        summary = (
            f"⚠️ Results differ — Classical: [{c_names}], "
            f"QAOA: [{q_names}]. "
            f"The classical brute-force is the exact solution for this problem size."
        )

    return {
        "classical_binary":    classical,
        "classical_markowitz": markowitz,
        "qaoa":                qaoa,
        "agreement":           agreement,
        "summary":             summary,
        "n_assets":            spec.n(),
        "max_assets":          spec.max_assets,
        "risk_appetite":       spec.risk_appetite,
    }

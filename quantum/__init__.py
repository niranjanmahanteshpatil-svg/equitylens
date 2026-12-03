"""
quantum/ — EquityLens Quantum Lab module
========================================
Experimental quantum portfolio optimization.

Sub-modules:
  portfolio_qubo      — Encode portfolio problem as a QUBO matrix
  classical_optimizer — Markowitz mean-variance baseline (SciPy)
  qaoa_optimizer      — QAOA quantum circuit + local statevector simulation
  comparison          — Run both methods and return a unified result dict
"""

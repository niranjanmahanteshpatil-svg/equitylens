"""
quantum/qaoa_optimizer.py — QAOA Portfolio Optimizer
=====================================================
Implements the Quantum Approximate Optimization Algorithm (QAOA) for
portfolio selection using Qiskit's local statevector simulator.

WHAT IS QAOA?
-------------
QAOA is a hybrid quantum-classical algorithm introduced by Farhi, Goldstone
and Gutmann (2014). It works in two alternating layers:

  1. COST LAYER   — a quantum circuit encodes the QUBO objective.
                    Assets that form good portfolios gain higher probability.

  2. MIXER LAYER  — a quantum circuit applies "quantum tunnelling" to explore
                    different solutions without getting stuck locally.

The classical optimizer (SciPy) tunes the angles (γ, β) of these layers to
maximise the probability of measuring the optimal solution.

DEPTH (p):
  p = number of QAOA layers. Higher p → better approximation, more circuit
  depth. We use p = 1 or p = 2 for educational purposes (hardware compatible).

LOCAL SIMULATION:
  We use Qiskit's StatevectorSampler — it runs the circuit exactly on your
  CPU. This is FREE, requires no IBM Quantum account, and returns the exact
  probability distribution over all 2^n bit strings.

HOW RESULTS ARE LABELLED:
  "QAOA (Local Statevector Simulation)" — CPU simulation on this machine
  "QAOA (IBM Quantum Simulator)"        — IBM Cloud noise simulation
  "QAOA (IBM QPU: <backend>)"           — Real quantum hardware

We will ONLY use local simulation unless you explicitly request hardware.
"""

import time
import numpy as np
from typing import List, Dict, Any, Tuple

# Qiskit 2.x imports
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

from quantum.portfolio_qubo import Asset, PortfolioSpec, build_qubo, evaluate_qubo, decode_selection


# ---------------------------------------------------------------------------
# QAOA CIRCUIT BUILDER
# ---------------------------------------------------------------------------

def build_qaoa_circuit(Q: np.ndarray, gamma: float, beta: float) -> QuantumCircuit:
    """
    Build a depth-1 QAOA circuit for the given QUBO matrix Q.

    Parameters
    ----------
    Q     : np.ndarray — QUBO matrix (n x n)
    gamma : float      — cost layer angle (learned by classical optimizer)
    beta  : float      — mixer layer angle (learned by classical optimizer)

    Returns
    -------
    QuantumCircuit — measured in the computational basis.

    HOW IT WORKS:
    1. Start all qubits in superposition (Hadamard gates) → all 2^n states equally likely
    2. Apply cost unitary e^{-i γ H_C}: gates that encode the QUBO objective
    3. Apply mixer unitary e^{-i β H_B}: Rx gates that allow state to "tunnel" to neighbours
    4. Measure all qubits
    """
    n = Q.shape[0]
    qc = QuantumCircuit(n, n)

    # --- Step 1: Hadamard on all qubits → uniform superposition ---
    for i in range(n):
        qc.h(i)

    # --- Step 2: Cost layer ---
    # Diagonal terms Q[i][i]: apply Rz gate with angle 2 * gamma * Q[i][i]
    for i in range(n):
        qc.rz(2 * gamma * Q[i][i], i)

    # Off-diagonal terms Q[i][j] (i < j): apply ZZ interaction
    # ZZ(θ) = CNOT — Rz(θ) — CNOT  (standard decomposition)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(Q[i][j]) > 1e-10:
                theta = 2 * gamma * Q[i][j]
                qc.cx(i, j)
                qc.rz(theta, j)
                qc.cx(i, j)

    # --- Step 3: Mixer layer ---
    # Apply Rx(2*beta) on each qubit — standard transverse-field mixer
    for i in range(n):
        qc.rx(2 * beta, i)

    # --- Step 4: Measure ---
    qc.measure(range(n), range(n))

    return qc


# ---------------------------------------------------------------------------
# EXPECTATION VALUE (used by classical optimizer during parameter tuning)
# ---------------------------------------------------------------------------

def compute_expectation(Q: np.ndarray, gamma: float, beta: float, shots: int = 2048) -> float:
    """
    Estimate the expectation value <H_C> for a given (gamma, beta) pair.

    The expectation value is the average QUBO objective over all measured
    bit strings, weighted by their measurement probability.

    We MINIMISE this — so lower is better.
    """
    qc = build_qaoa_circuit(Q, gamma, beta)
    sampler = StatevectorSampler()
    job = sampler.run([qc], shots=shots)
    result = job.result()

    # Extract bit-string counts from Qiskit 2.x primitive result
    pub_result = result[0]
    counts = pub_result.data.c.get_counts()

    n = Q.shape[0]
    expectation = 0.0
    total = sum(counts.values())

    for bitstring, count in counts.items():
        # Qiskit returns bit strings with qubit 0 on the RIGHT
        x = np.array([int(b) for b in reversed(bitstring)], dtype=int)
        obj = evaluate_qubo(Q, x)
        expectation += (count / total) * obj

    return expectation


# ---------------------------------------------------------------------------
# SAMPLE BEST SOLUTION (after parameter tuning)
# ---------------------------------------------------------------------------

def sample_best_solution(
    Q: np.ndarray,
    gamma: float,
    beta: float,
    shots: int = 4096,
) -> Tuple[np.ndarray, float]:
    """
    Run the optimized QAOA circuit with many shots and return the most
    frequently measured bit string as the proposed solution.

    Parameters
    ----------
    Q     : QUBO matrix
    gamma : optimized cost angle
    beta  : optimized mixer angle
    shots : number of measurements

    Returns
    -------
    (best_x, objective_value) — binary numpy array and its QUBO objective
    """
    qc = build_qaoa_circuit(Q, gamma, beta)
    sampler = StatevectorSampler()
    job = sampler.run([qc], shots=shots)
    result = job.result()

    pub_result = result[0]
    counts = pub_result.data.c.get_counts()

    n = Q.shape[0]
    best_x = np.zeros(n, dtype=int)
    best_obj = float("inf")

    for bitstring, count in counts.items():
        x = np.array([int(b) for b in reversed(bitstring)], dtype=int)
        obj = evaluate_qubo(Q, x)
        if obj < best_obj:
            best_obj = obj
            best_x = x.copy()

    return best_x, best_obj


# ---------------------------------------------------------------------------
# FULL QAOA OPTIMIZER
# ---------------------------------------------------------------------------

def qaoa_optimize(spec: PortfolioSpec, shots: int = 2048) -> Dict[str, Any]:
    """
    Run QAOA portfolio optimization using local statevector simulation.

    Steps:
    1. Build QUBO matrix from portfolio spec
    2. Use SciPy Nelder-Mead to find optimal (gamma, beta) angles
    3. Sample the final circuit with high shot count
    4. Return the best measured portfolio

    Parameters
    ----------
    spec  : PortfolioSpec
    shots : int — number of circuit measurements for final sampling

    Returns
    -------
    dict with the same keys as classical_optimizer results for direct comparison.
    """
    from scipy.optimize import minimize as scipy_minimize
    from quantum.classical_optimizer import portfolio_metrics

    t_start = time.perf_counter()
    n = spec.n()
    Q = build_qubo(spec)

    # --- Classical outer loop: find best (gamma, beta) ---
    # We minimise the QAOA expectation value over (gamma, beta)
    def objective(params):
        g, b = params
        return compute_expectation(Q, g, b, shots=512)   # fewer shots for speed during tuning

    # Initial angles: standard QAOA starting point
    x0 = [0.5, 0.5]
    bounds = [(-np.pi, np.pi), (-np.pi, np.pi)]

    opt_result = scipy_minimize(
        objective,
        x0,
        method="Nelder-Mead",
        options={"maxiter": 60, "xatol": 0.05, "fatol": 0.05},
    )

    gamma_opt, beta_opt = opt_result.x

    # --- Final high-shot sampling with optimized angles ---
    best_x, best_obj = sample_best_solution(Q, gamma_opt, beta_opt, shots=shots)

    t_ms = (time.perf_counter() - t_start) * 1000

    # --- Fallback: if QAOA returns empty / violating portfolio, pick best feasible ---
    if best_x.sum() == 0 or best_x.sum() > spec.max_assets:
        # Find the best feasible x from the last sampling run
        qc = build_qaoa_circuit(Q, gamma_opt, beta_opt)
        sampler = StatevectorSampler()
        job = sampler.run([qc], shots=shots)
        result = job.result()
        counts = result[0].data.c.get_counts()

        best_obj = float("inf")
        for bitstring, _ in counts.items():
            x = np.array([int(b) for b in reversed(bitstring)], dtype=int)
            if 1 <= x.sum() <= spec.max_assets:
                obj = evaluate_qubo(Q, x)
                if obj < best_obj:
                    best_obj = obj
                    best_x = x.copy()

    selected = decode_selection(best_x, spec.assets)
    ret, risk = portfolio_metrics(best_x, spec)

    return {
        "selected_assets":    selected,
        "binary_vector":      best_x.tolist(),
        "objective_value":    round(best_obj, 6),
        "expected_return":    round(ret * 100, 2),
        "portfolio_risk":     round(risk * 100, 2),
        "method":             "QAOA (Local Statevector Simulation)",
        "execution_time_ms":  round(t_ms, 3),
        "gamma_opt":          round(float(gamma_opt), 4),
        "beta_opt":           round(float(beta_opt), 4),
        "shots":              shots,
        "circuit_depth":      1,          # p = 1 layer
        "n_qubits":           n,
        "feasible":           len(selected) > 0,
        "backend":            "Local StatevectorSampler (CPU)",
        "disclaimer":         (
            "⚠️ This result was produced by a local classical simulation of a quantum circuit. "
            "It demonstrates the QAOA algorithm structure but does not involve real quantum hardware."
        ),
    }


# ---------------------------------------------------------------------------
# PROBABILITY DISTRIBUTION (for visualisation)
# ---------------------------------------------------------------------------

def get_probability_distribution(
    Q: np.ndarray,
    gamma: float,
    beta: float,
    shots: int = 4096,
) -> Dict[str, float]:
    """
    Return the measurement probability for every bit string.
    Used to draw the histogram in the Quantum Lab dashboard.

    Returns
    -------
    dict mapping bit string → probability (0.0–1.0)
    """
    qc = build_qaoa_circuit(Q, gamma, beta)
    sampler = StatevectorSampler()
    job = sampler.run([qc], shots=shots)
    result = job.result()

    counts = result[0].data.c.get_counts()
    total = sum(counts.values())
    return {bs: count / total for bs, count in sorted(counts.items(), key=lambda kv: -kv[1])}

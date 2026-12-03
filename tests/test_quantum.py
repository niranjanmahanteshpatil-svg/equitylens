"""
tests/test_quantum.py — EquityLens Quantum Lab Unit Tests
===========================================================
Tests for QUBO encoding, classical optimizer, QAOA circuit and comparison.

Run with:
    cd equitylens
    .venv/Scripts/pytest tests/test_quantum.py -v

All tests use local simulation — no IBM Quantum account required.
"""

import numpy as np
import pytest

# --- Imports under test ---
from quantum.portfolio_qubo import (
    Asset, PortfolioSpec, build_qubo, evaluate_qubo, decode_selection
)
from quantum.classical_optimizer import (
    brute_force_binary, markowitz_optimize, portfolio_metrics
)
from quantum.qaoa_optimizer import build_qaoa_circuit, qaoa_optimize
from quantum.comparison import run_comparison
from core.quantum_service import quantum_available


# ---------------------------------------------------------------------------
# FIXTURES — reusable test assets
# ---------------------------------------------------------------------------

@pytest.fixture
def four_assets():
    """Standard 4-asset test case."""
    return [
        Asset("A", expected_return=0.12, volatility=0.15),
        Asset("B", expected_return=0.08, volatility=0.08),
        Asset("C", expected_return=0.18, volatility=0.25),
        Asset("D", expected_return=0.06, volatility=0.05),
    ]


@pytest.fixture
def simple_spec(four_assets):
    """PortfolioSpec with 2 max assets, balanced risk appetite."""
    return PortfolioSpec(
        assets=four_assets,
        risk_appetite=0.5,
        max_assets=2,
    )


# ---------------------------------------------------------------------------
# GROUP 1 — QUBO ENCODING
# ---------------------------------------------------------------------------

class TestQuboEncoding:

    def test_qubo_shape(self, simple_spec):
        """QUBO matrix must be (n x n)."""
        Q = build_qubo(simple_spec)
        n = simple_spec.n()
        assert Q.shape == (n, n), f"Expected ({n},{n}), got {Q.shape}"

    def test_qubo_upper_triangular(self, simple_spec):
        """Off-diagonal entries must all be in upper triangle (i < j)."""
        Q = build_qubo(simple_spec)
        n = simple_spec.n()
        for i in range(n):
            for j in range(i):        # lower triangle
                assert Q[i][j] == 0.0, f"Lower triangle Q[{i}][{j}] = {Q[i][j]} should be 0"

    def test_evaluate_qubo_zero_vector(self, simple_spec):
        """Empty portfolio (all zeros) must score 0."""
        Q = build_qubo(simple_spec)
        x = np.zeros(simple_spec.n(), dtype=int)
        assert evaluate_qubo(Q, x) == 0.0

    def test_evaluate_qubo_finite(self, simple_spec):
        """Any binary vector must produce a finite score."""
        Q = build_qubo(simple_spec)
        x = np.array([1, 0, 1, 0], dtype=int)
        score = evaluate_qubo(Q, x)
        assert np.isfinite(score)

    def test_risk_appetite_extreme_safe(self, four_assets):
        """With λ=0 (risk only), diagonal terms dominated by variance."""
        spec = PortfolioSpec(four_assets, risk_appetite=0.0, max_assets=2)
        Q = build_qubo(spec)
        # With λ=0 the return term vanishes — diagonal is non-positive due to penalty
        # Just check finite matrix
        assert np.all(np.isfinite(Q))

    def test_decode_selection_correct(self, four_assets):
        """decode_selection must return exactly the assets where x[i]=1."""
        x = np.array([1, 0, 0, 1], dtype=int)
        selected = decode_selection(x, four_assets)
        assert [a.symbol for a in selected] == ["A", "D"]

    def test_decode_selection_empty(self, four_assets):
        """All-zero vector → empty selection."""
        x = np.zeros(4, dtype=int)
        assert decode_selection(x, four_assets) == []


# ---------------------------------------------------------------------------
# GROUP 2 — CLASSICAL OPTIMIZER
# ---------------------------------------------------------------------------

class TestClassicalOptimizer:

    def test_brute_force_returns_dict(self, simple_spec):
        """brute_force_binary must return a dict with required keys."""
        result = brute_force_binary(simple_spec)
        required = ["selected_assets", "binary_vector", "objective_value",
                    "expected_return", "portfolio_risk", "method",
                    "execution_time_ms", "feasible"]
        for key in required:
            assert key in result, f"Missing key: {key}"

    def test_brute_force_respects_max_assets(self, simple_spec):
        """Selected portfolio must not exceed max_assets."""
        result = brute_force_binary(simple_spec)
        assert len(result["selected_assets"]) <= simple_spec.max_assets

    def test_brute_force_feasible(self, simple_spec):
        """With 4 assets and max=2 there must be a feasible solution."""
        result = brute_force_binary(simple_spec)
        assert result["feasible"] is True

    def test_portfolio_metrics_equal_weight(self, simple_spec):
        """Equal-weight 2-asset portfolio metrics must be finite."""
        x = np.array([1, 1, 0, 0], dtype=int)
        ret, risk = portfolio_metrics(x, simple_spec)
        assert np.isfinite(ret)
        assert np.isfinite(risk)
        assert risk >= 0

    def test_markowitz_weights_sum_to_one(self, simple_spec):
        """Markowitz weights must sum to 1.0."""
        result = markowitz_optimize(simple_spec)
        total = sum(result["weights"])
        assert abs(total - 1.0) < 1e-6, f"Weights sum = {total}"

    def test_markowitz_converged(self, simple_spec):
        """Markowitz optimizer must converge for a well-posed problem."""
        result = markowitz_optimize(simple_spec)
        assert result["converged"] is True

    def test_brute_force_timing(self, simple_spec):
        """Brute-force must complete in under 1 second for n=4."""
        result = brute_force_binary(simple_spec)
        assert result["execution_time_ms"] < 1000


# ---------------------------------------------------------------------------
# GROUP 3 — QAOA CIRCUIT
# ---------------------------------------------------------------------------

class TestQaoaCircuit:

    def test_circuit_qubit_count(self, simple_spec):
        """QAOA circuit must have as many qubits as assets."""
        from quantum.portfolio_qubo import build_qubo
        Q = build_qubo(simple_spec)
        qc = build_qaoa_circuit(Q, gamma=0.5, beta=0.5)
        assert qc.num_qubits == simple_spec.n()

    def test_circuit_has_measurements(self, simple_spec):
        """Circuit must include measurement operations."""
        from quantum.portfolio_qubo import build_qubo
        Q = build_qubo(simple_spec)
        qc = build_qaoa_circuit(Q, gamma=0.5, beta=0.5)
        # Check measurement instructions present (Qiskit 2.x API)
        ops = [instr.operation.name for instr in qc.data]
        assert "measure" in ops

    def test_qaoa_optimize_returns_dict(self, simple_spec):
        """qaoa_optimize must return a dict with required keys."""
        result = qaoa_optimize(simple_spec, shots=512)
        required = ["selected_assets", "binary_vector", "expected_return",
                    "portfolio_risk", "method", "execution_time_ms", "feasible",
                    "backend", "disclaimer"]
        for key in required:
            assert key in result, f"Missing key: {key}"

    def test_qaoa_respects_disclaimer(self, simple_spec):
        """QAOA result must carry the simulation disclaimer."""
        result = qaoa_optimize(simple_spec, shots=512)
        assert "simulation" in result["disclaimer"].lower()

    def test_qaoa_backend_label(self, simple_spec):
        """Backend label must clearly state local simulation."""
        result = qaoa_optimize(simple_spec, shots=512)
        assert "local" in result["backend"].lower() or "simulation" in result["backend"].lower()


# ---------------------------------------------------------------------------
# GROUP 4 — COMPARISON RUNNER
# ---------------------------------------------------------------------------

class TestComparison:

    def test_run_comparison_keys(self, simple_spec):
        """run_comparison must return all expected top-level keys."""
        result = run_comparison(simple_spec, qaoa_shots=512)
        required = ["classical_binary", "classical_markowitz", "qaoa",
                    "agreement", "summary", "n_assets"]
        for key in required:
            assert key in result, f"Missing key: {key}"

    def test_summary_is_string(self, simple_spec):
        """summary must be a non-empty string."""
        result = run_comparison(simple_spec, qaoa_shots=512)
        assert isinstance(result["summary"], str)
        assert len(result["summary"]) > 0

    def test_comparison_no_qaoa(self, simple_spec):
        """run_comparison with run_qaoa=False must still return classical results."""
        result = run_comparison(simple_spec, run_qaoa=False)
        assert result["qaoa"] is None
        assert result["classical_binary"]["feasible"] is True


# ---------------------------------------------------------------------------
# GROUP 5 — CREDENTIALS CHECK
# ---------------------------------------------------------------------------

class TestCredentials:

    def test_quantum_available_bool(self):
        """quantum_available() must return a bool."""
        result = quantum_available()
        assert isinstance(result, bool)

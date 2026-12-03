"""
agents/competitor_benchmarking.py — EquityLens Competitor Benchmarking Agent
=============================================================================
Fetches financial metrics for peer companies and builds a comparison table.

Input:  FinancialMetrics (target), AnalysisRequest, WorkflowState
Output: BenchmarkResult

This agent reuses data_acquisition, data_validation and financial_analysis
rather than duplicating their logic.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import (
    AnalysisRequest, FinancialMetrics, BenchmarkResult, WorkflowState
)
from core.logger import log, log_stage_start, log_stage_complete, log_stage_error
from agents import data_acquisition, data_validation, financial_analysis


# ---------------------------------------------------------------------------
# DEFAULT COMPETITOR MAPPING
# Default peers used when the user does not specify competitors.
# Key = target symbol, Value = list of peer symbols.
# ---------------------------------------------------------------------------

DEFAULT_PEERS = {
    "AAPL":  ["MSFT", "GOOGL"],
    "MSFT":  ["AAPL", "GOOGL"],
    "GOOGL": ["MSFT", "META"],
    "GOOG":  ["MSFT", "META"],
    "META":  ["GOOGL", "SNAP"],
    "AMZN":  ["MSFT", "GOOGL"],
    "TSLA":  ["F",    "GM"],
    "NVDA":  ["AMD",  "INTC"],
    "JPM":   ["BAC",  "GS"],
    "NFLX":  ["DIS",  "WBD"],
}

# Fallback peers if the symbol is not in the default map
GENERIC_FALLBACK_PEERS = ["MSFT", "GOOGL"]

# The ratio names we include in the comparison table
COMPARISON_METRICS = [
    "net_margin_pct",
    "operating_margin_pct",
    "return_on_equity_pct",
    "current_ratio",
    "debt_to_equity",
    "pe_ratio",
    "pb_ratio",
    "free_cash_flow",
]


# ---------------------------------------------------------------------------
# HELPER — format a metric value for display
# ---------------------------------------------------------------------------

def _fmt(value, metric_name: str) -> str:
    """Return a human-readable string for a metric value."""
    if value is None:
        return "N/A"
    if "pct" in metric_name or "margin" in metric_name or "return" in metric_name:
        return f"{value:.1f}%"
    if metric_name == "free_cash_flow":
        # Format in billions
        return f"${value / 1e9:.1f}B"
    return f"{value:.2f}"


# ---------------------------------------------------------------------------
# MAIN AGENT FUNCTION
# ---------------------------------------------------------------------------

def run(
    target_metrics: FinancialMetrics,
    request: AnalysisRequest,
    state: WorkflowState,
) -> BenchmarkResult:
    """
    Execute the Competitor Benchmarking Agent.

    Parameters
    ----------
    target_metrics : FinancialMetrics
        Already-calculated metrics for the target company.
    request        : AnalysisRequest
        Contains the target symbol and any user-specified competitors.
    state          : WorkflowState
        Orchestrator state for logging.

    Returns
    -------
    BenchmarkResult
        Comparison table and plain-English observations.
    """
    log_stage_start(state, "Competitor Benchmarking")

    target_symbol = request.symbol

    # ------------------------------------------------------------------
    # STEP 1 — Determine peer symbols
    # ------------------------------------------------------------------
    if request.competitor_symbols:
        peer_symbols = request.competitor_symbols
        log(state, "Competitor Benchmarking",
            f"Using user-specified peers: {peer_symbols}")
    else:
        peer_symbols = DEFAULT_PEERS.get(target_symbol.upper(), GENERIC_FALLBACK_PEERS)
        log(state, "Competitor Benchmarking",
            f"No peers specified. Using defaults for {target_symbol}: {peer_symbols}")

    result = BenchmarkResult(
        target_symbol=target_symbol,
        peer_symbols=[],
    )

    # ------------------------------------------------------------------
    # STEP 2 — Build the comparison table
    # Seed it with the target company's already-calculated metrics
    # ------------------------------------------------------------------
    comparison: dict = {metric: {} for metric in COMPARISON_METRICS}

    for metric in COMPARISON_METRICS:
        value = getattr(target_metrics, metric, None)
        comparison[metric][target_symbol] = value

    # ------------------------------------------------------------------
    # STEP 3 — Fetch and calculate metrics for each peer
    # ------------------------------------------------------------------
    successful_peers = []

    for peer_symbol in peer_symbols:
        log(state, "Competitor Benchmarking",
            f"Fetching data for peer: {peer_symbol}")

        try:
            # Create a minimal sub-request for this peer
            peer_request = AnalysisRequest(symbol=peer_symbol, years=1)

            # Reuse the existing agents — no duplicated logic
            peer_raw     = data_acquisition.run(peer_request, state)
            peer_report  = data_validation.run(peer_raw, state)

            # Only proceed if validation did not critically fail
            if peer_report.status == "CRITICAL_FAIL":
                log(state, "Competitor Benchmarking",
                    f"Skipping {peer_symbol} — validation failed: {peer_report.issues[:2]}",
                    level="WARN")
                continue

            peer_metrics = financial_analysis.run(peer_report, state)

            # Add peer values to the comparison table
            for metric in COMPARISON_METRICS:
                value = getattr(peer_metrics, metric, None)
                comparison[metric][peer_symbol] = value

            successful_peers.append(peer_symbol)
            log(state, "Competitor Benchmarking",
                f"Peer {peer_symbol} benchmarked successfully.")

        except Exception as e:
            log(state, "Competitor Benchmarking",
                f"Could not benchmark {peer_symbol}: {e}", level="WARN")

    result.peer_symbols    = successful_peers
    result.comparison_table = comparison

    # ------------------------------------------------------------------
    # STEP 4 — Generate relative observations
    # ------------------------------------------------------------------
    observations = []
    all_symbols = [target_symbol] + successful_peers

    if not successful_peers:
        observations.append(
            "No peer data could be retrieved. Relative comparison is not available."
        )
    else:
        observations.append(
            f"Comparison limitation: metrics reflect the most recent fiscal year "
            f"and may differ due to varying fiscal year end dates across companies."
        )

        # Net margin comparison
        nm_values = {
            s: comparison["net_margin_pct"].get(s)
            for s in all_symbols
            if comparison["net_margin_pct"].get(s) is not None
        }
        if nm_values:
            best_nm = max(nm_values, key=nm_values.get)
            worst_nm = min(nm_values, key=nm_values.get)
            observations.append(
                f"Net margin: {best_nm} leads at {nm_values[best_nm]:.1f}%; "
                f"{worst_nm} trails at {nm_values[worst_nm]:.1f}%."
            )

        # P/E ratio comparison
        pe_values = {
            s: comparison["pe_ratio"].get(s)
            for s in all_symbols
            if comparison["pe_ratio"].get(s) is not None
        }
        if pe_values:
            highest_pe = max(pe_values, key=pe_values.get)
            lowest_pe  = min(pe_values, key=pe_values.get)
            observations.append(
                f"Valuation (P/E): {highest_pe} is most expensive at {pe_values[highest_pe]:.1f}×; "
                f"{lowest_pe} is most affordable at {pe_values[lowest_pe]:.1f}×."
            )

        # Debt-to-equity comparison
        de_values = {
            s: comparison["debt_to_equity"].get(s)
            for s in all_symbols
            if comparison["debt_to_equity"].get(s) is not None
        }
        if de_values:
            most_leveraged   = max(de_values, key=de_values.get)
            least_leveraged  = min(de_values, key=de_values.get)
            observations.append(
                f"Leverage: {most_leveraged} carries the most debt "
                f"(D/E {de_values[most_leveraged]:.2f}); "
                f"{least_leveraged} has the most conservative balance sheet "
                f"(D/E {de_values[least_leveraged]:.2f})."
            )

    result.observations = observations

    # ------------------------------------------------------------------
    # STEP 5 — Summary log
    # ------------------------------------------------------------------
    log_stage_complete(state, "Competitor Benchmarking")
    log(state, "Competitor Benchmarking",
        f"Benchmarked {len(successful_peers)}/{len(peer_symbols)} peers successfully.")

    return result

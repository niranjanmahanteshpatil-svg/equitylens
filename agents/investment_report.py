"""
agents/investment_report.py — EquityLens Investment Report Agent
================================================================
Consolidates outputs from all preceding agents into a single
structured research report dictionary.

Input:  WorkflowState (all prior agent outputs), AnalysisRequest
Output: dict (final_report stored in WorkflowState.final_report)

This agent does not make network calls or perform calculations.
It assembles, formats and labels everything that was produced upstream.
"""

import sys
import os
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import WorkflowState, AnalysisRequest
from core.logger import log, log_stage_start, log_stage_complete


def run(state: WorkflowState, request: AnalysisRequest) -> dict:
    """
    Execute the Investment Report Agent.

    Assembles a structured report from all WorkflowState outputs.

    Parameters
    ----------
    state   : WorkflowState
        Must contain outputs from all preceding agents.
    request : AnalysisRequest
        Original user request (for metadata).

    Returns
    -------
    dict
        Structured report stored in state.final_report.
    """
    log_stage_start(state, "Investment Report")

    metrics   = state.financial_metrics
    benchmark = state.benchmark_result
    sentiment = state.sentiment_result
    risk      = state.risk_analysis
    raw       = state.validation_report.data if state.validation_report else None

    # ------------------------------------------------------------------
    # SECTION 1 — Company overview
    # ------------------------------------------------------------------
    overview = {
        "symbol":           request.symbol,
        "company_name":     request.company_name or request.symbol,
        "analysis_date":    datetime.now().date().isoformat(),
        "data_source":      raw.source if raw else "Yahoo Finance",
        "reporting_period": raw.reporting_period if raw else "Unknown",
        "validation_status": state.validation_report.status if state.validation_report else "UNKNOWN",
        "validation_issues": state.validation_report.issues if state.validation_report else [],
    }
    log(state, "Investment Report", "Company overview section assembled.")

    # ------------------------------------------------------------------
    # SECTION 2 — Financial metrics
    # ------------------------------------------------------------------
    if metrics:
        financial_section = {
            "profitability": {
                "gross_margin_pct":               metrics.gross_margin_pct,
                "operating_margin_pct":           metrics.operating_margin_pct,
                "net_margin_pct":                 metrics.net_margin_pct,
                "return_on_equity_pct":           metrics.return_on_equity_pct,
                "return_on_capital_employed_pct": metrics.return_on_capital_employed_pct,
            },
            "liquidity": {
                "current_ratio": metrics.current_ratio,
                "quick_ratio":   metrics.quick_ratio,
            },
            "leverage": {
                "debt_to_equity":    metrics.debt_to_equity,
                "interest_coverage": metrics.interest_coverage,
            },
            "valuation": {
                "pe_ratio": metrics.pe_ratio,
                "pb_ratio": metrics.pb_ratio,
            },
            "cash_flow": {
                "free_cash_flow": metrics.free_cash_flow,
            },
            "trend_notes": metrics.trend_notes,
        }
        log(state, "Investment Report", "Financial metrics section assembled.")
    else:
        financial_section = {}
        log(state, "Investment Report",
            "Financial metrics unavailable.", level="WARN")

    # ------------------------------------------------------------------
    # SECTION 3 — Competitor benchmark
    # ------------------------------------------------------------------
    if benchmark:
        benchmark_section = {
            "target_symbol":    benchmark.target_symbol,
            "peers_benchmarked": benchmark.peer_symbols,
            "comparison_table": benchmark.comparison_table,
            "observations":     benchmark.observations,
        }
        log(state, "Investment Report",
            f"Benchmark section assembled. "
            f"Peers: {benchmark.peer_symbols}")
    else:
        benchmark_section = {}

    # ------------------------------------------------------------------
    # SECTION 4 — Market sentiment
    # ------------------------------------------------------------------
    if sentiment:
        sentiment_section = {
            "overall_sentiment": sentiment.overall_sentiment,
            "sentiment_score":   sentiment.sentiment_score,
            "key_themes":        sentiment.key_themes,
            "headline_count":    sentiment.headline_count,
            "disclaimer":        (
                "Sentiment reflects recent news tone. "
                "It is independent of financial performance data."
            ),
        }
        log(state, "Investment Report", "Sentiment section assembled.")
    else:
        sentiment_section = {}

    # ------------------------------------------------------------------
    # SECTION 5 — Risk analysis
    # ------------------------------------------------------------------
    if risk:
        risk_section = {
            "overall_risk_level": risk.overall_risk_level,
            "risk_factors":       risk.risk_factors,
            "positive_trends":    risk.positive_trends,
            "negative_trends":    risk.negative_trends,
            "disclaimer":         (
                "Risk signals are based on current reported financial data. "
                "They do not constitute investment advice or predict future "
                "stock price movements."
            ),
        }
        log(state, "Investment Report", "Risk section assembled.")
    else:
        risk_section = {}

    # ------------------------------------------------------------------
    # SECTION 6 — Research summary (plain-English conclusion)
    # ------------------------------------------------------------------
    summary_points = []

    if metrics and metrics.net_margin_pct is not None:
        if metrics.net_margin_pct > 20:
            summary_points.append(
                f"{overview['company_name']} demonstrates strong profitability "
                f"with a net margin of {metrics.net_margin_pct:.1f}%."
            )
        elif metrics.net_margin_pct > 0:
            summary_points.append(
                f"{overview['company_name']} is profitable with a net margin "
                f"of {metrics.net_margin_pct:.1f}%."
            )
        else:
            summary_points.append(
                f"{overview['company_name']} is currently reporting a net loss "
                f"({metrics.net_margin_pct:.1f}% net margin)."
            )

    if risk and risk.overall_risk_level:
        level = risk.overall_risk_level
        summary_points.append(
            f"Based on current financial data, the assessed risk level is {level}. "
            + (
                "The company shows multiple financial strengths."
                if level == "LOW" else
                "Some financial concerns warrant monitoring."
                if level == "MEDIUM" else
                "Significant financial risks have been identified."
            )
        )

    if sentiment and sentiment.overall_sentiment:
        summary_points.append(
            f"Recent market sentiment is {sentiment.overall_sentiment.lower()} "
            f"(score: {sentiment.sentiment_score:+.2f})."
        )

    if benchmark and benchmark.peer_symbols:
        summary_points.append(
            f"Benchmarked against: {', '.join(benchmark.peer_symbols)}. "
            "See the comparison table for relative performance."
        )

    summary_points.append(
        "LIMITATION: This report is generated from publicly available financial data "
        "and rule-based analysis. It does not constitute financial or investment advice. "
        "Always consult a qualified financial professional before making investment decisions."
    )

    log(state, "Investment Report", "Research summary assembled.")

    # ------------------------------------------------------------------
    # ASSEMBLE FINAL REPORT
    # ------------------------------------------------------------------
    final_report = {
        "overview":    overview,
        "financials":  financial_section,
        "benchmark":   benchmark_section,
        "sentiment":   sentiment_section,
        "risk":        risk_section,
        "summary":     summary_points,
        "sources": [
            "Yahoo Finance (via yfinance library)",
            f"Data retrieved: {overview['analysis_date']}",
            f"Reporting period: {overview['reporting_period']}",
        ],
        "generated_by": "EquityLens — Sequential AI Investment Research Analyst",
        "powered_by":   "IBM Bob · IBM Granite · Python",
    }

    state.final_report = final_report
    log_stage_complete(state, "Investment Report")
    log(state, "Investment Report",
        f"Final report assembled with {len(final_report)} top-level sections.")

    return final_report

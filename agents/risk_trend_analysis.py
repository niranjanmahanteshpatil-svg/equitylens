"""
agents/risk_trend_analysis.py — EquityLens Risk & Trend Analysis Agent
=======================================================================
Analyses validated financial metrics and sentiment to identify risks,
trend signals and an overall risk level.

Input:  FinancialMetrics, SentimentResult, WorkflowState
Output: RiskAnalysis

IMPORTANT: This agent identifies risk signals from data — it does NOT
           predict future stock prices or guarantee investment outcomes.
           All conclusions are evidence-based and clearly labelled.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import FinancialMetrics, SentimentResult, RiskAnalysis, WorkflowState
from core.logger import log, log_stage_start, log_stage_complete


# ---------------------------------------------------------------------------
# RISK THRESHOLDS
# These are conventional financial analysis benchmarks.
# They are not universal — industry context matters.
# ---------------------------------------------------------------------------

THRESHOLDS = {
    # Profitability — below these values signals concern
    "net_margin_warn":        5.0,    # < 5% net margin → warn
    "net_margin_critical":    0.0,    # < 0% → loss-making

    # Liquidity — below 1.0 current ratio signals concern
    "current_ratio_warn":     1.0,
    "current_ratio_critical": 0.5,

    # Leverage — above these D/E values signals concern
    "debt_to_equity_warn":    2.0,
    "debt_to_equity_high":    3.5,

    # Interest coverage — below 1.5× is a warning sign
    "interest_coverage_warn": 1.5,

    # Valuation — very high P/E signals elevated expectations risk
    "pe_ratio_elevated":      40.0,
    "pe_ratio_very_high":     60.0,
}


# ---------------------------------------------------------------------------
# HELPER
# ---------------------------------------------------------------------------

def _add_risk(risk_factors: list, factor: str, severity: str) -> None:
    """Append a risk factor dict to the list."""
    risk_factors.append({"factor": factor, "severity": severity})


# ---------------------------------------------------------------------------
# MAIN AGENT FUNCTION
# ---------------------------------------------------------------------------

def run(
    metrics: FinancialMetrics,
    sentiment: SentimentResult,
    state: WorkflowState,
) -> RiskAnalysis:
    """
    Execute the Risk & Trend Analysis Agent.

    Parameters
    ----------
    metrics   : FinancialMetrics
        Calculated ratios from the Financial Analysis Agent.
    sentiment : SentimentResult
        News sentiment from the Market Sentiment Agent.
    state     : WorkflowState
        Orchestrator state for logging.

    Returns
    -------
    RiskAnalysis
        risk_factors, positive_trends, negative_trends, overall_risk_level.
    """
    log_stage_start(state, "Risk & Trend Analysis")

    risk_factors    = []
    positive_trends = []
    negative_trends = []

    # ------------------------------------------------------------------
    # PROFITABILITY RISKS AND TRENDS
    # ------------------------------------------------------------------

    if metrics.net_margin_pct is not None:
        if metrics.net_margin_pct < THRESHOLDS["net_margin_critical"]:
            _add_risk(risk_factors,
                      f"Company is loss-making (net margin: {metrics.net_margin_pct:.1f}%). "
                      "Sustained losses erode equity and may require debt or equity financing.",
                      "HIGH")
            negative_trends.append(
                f"Net margin is negative at {metrics.net_margin_pct:.1f}%.")
            log(state, "Risk & Trend Analysis",
                f"HIGH RISK: Negative net margin {metrics.net_margin_pct:.1f}%")

        elif metrics.net_margin_pct < THRESHOLDS["net_margin_warn"]:
            _add_risk(risk_factors,
                      f"Thin net margin of {metrics.net_margin_pct:.1f}% leaves little buffer "
                      "against revenue declines or cost increases.",
                      "MEDIUM")
            negative_trends.append(
                f"Net margin is thin at {metrics.net_margin_pct:.1f}%.")
            log(state, "Risk & Trend Analysis",
                f"MEDIUM RISK: Thin net margin {metrics.net_margin_pct:.1f}%")

        else:
            positive_trends.append(
                f"Healthy net margin of {metrics.net_margin_pct:.1f}% indicates "
                "strong profitability.")
            log(state, "Risk & Trend Analysis",
                f"Positive trend: Net margin {metrics.net_margin_pct:.1f}%")

    if metrics.operating_margin_pct is not None and metrics.operating_margin_pct > 20:
        positive_trends.append(
            f"Strong operating margin of {metrics.operating_margin_pct:.1f}% "
            "reflects efficient core business operations.")

    if metrics.return_on_equity_pct is not None:
        if metrics.return_on_equity_pct > 15:
            positive_trends.append(
                f"ROE of {metrics.return_on_equity_pct:.1f}% demonstrates effective "
                "use of shareholders' capital.")
        elif metrics.return_on_equity_pct < 0:
            _add_risk(risk_factors,
                      f"Negative ROE ({metrics.return_on_equity_pct:.1f}%) indicates "
                      "equity is being eroded by losses.",
                      "HIGH")

    # ------------------------------------------------------------------
    # LIQUIDITY RISKS
    # ------------------------------------------------------------------

    if metrics.current_ratio is not None:
        if metrics.current_ratio < THRESHOLDS["current_ratio_critical"]:
            _add_risk(risk_factors,
                      f"Critical liquidity risk: current ratio of {metrics.current_ratio:.2f} "
                      "suggests the company may struggle to meet short-term obligations.",
                      "HIGH")
            negative_trends.append(
                f"Current ratio of {metrics.current_ratio:.2f} is critically low.")
            log(state, "Risk & Trend Analysis",
                f"HIGH RISK: Current ratio critically low {metrics.current_ratio:.2f}")

        elif metrics.current_ratio < THRESHOLDS["current_ratio_warn"]:
            _add_risk(risk_factors,
                      f"Current ratio of {metrics.current_ratio:.2f} is below 1.0. "
                      "Monitor short-term liquidity — this is acceptable for large stable "
                      "companies but warrants attention.",
                      "LOW")
            log(state, "Risk & Trend Analysis",
                f"LOW RISK: Current ratio below 1.0: {metrics.current_ratio:.2f}")
        else:
            positive_trends.append(
                f"Current ratio of {metrics.current_ratio:.2f} indicates "
                "adequate short-term liquidity.")

    # ------------------------------------------------------------------
    # LEVERAGE RISKS
    # ------------------------------------------------------------------

    if metrics.debt_to_equity is not None:
        if metrics.debt_to_equity > THRESHOLDS["debt_to_equity_high"]:
            _add_risk(risk_factors,
                      f"Very high leverage: debt-to-equity of {metrics.debt_to_equity:.2f}. "
                      "High debt increases vulnerability to interest rate rises and "
                      "economic downturns.",
                      "HIGH")
            negative_trends.append(
                f"Debt-to-equity of {metrics.debt_to_equity:.2f} is very high.")
            log(state, "Risk & Trend Analysis",
                f"HIGH RISK: Very high D/E {metrics.debt_to_equity:.2f}")

        elif metrics.debt_to_equity > THRESHOLDS["debt_to_equity_warn"]:
            _add_risk(risk_factors,
                      f"Elevated leverage: debt-to-equity of {metrics.debt_to_equity:.2f}. "
                      "Monitor debt servicing capacity.",
                      "MEDIUM")
            log(state, "Risk & Trend Analysis",
                f"MEDIUM RISK: Elevated D/E {metrics.debt_to_equity:.2f}")

        else:
            positive_trends.append(
                f"Conservative leverage: debt-to-equity of {metrics.debt_to_equity:.2f} "
                "indicates a stable capital structure.")

    if metrics.interest_coverage is not None:
        if metrics.interest_coverage < THRESHOLDS["interest_coverage_warn"]:
            _add_risk(risk_factors,
                      f"Weak interest coverage of {metrics.interest_coverage:.1f}×. "
                      "Operating income barely covers interest payments — "
                      "any revenue decline could create debt servicing problems.",
                      "HIGH")
            negative_trends.append(
                f"Interest coverage ratio of {metrics.interest_coverage:.1f}× is dangerously low.")
        elif metrics.interest_coverage >= 3.0:
            positive_trends.append(
                f"Strong interest coverage of {metrics.interest_coverage:.1f}× — "
                "the company comfortably services its debt.")

    # ------------------------------------------------------------------
    # VALUATION RISK
    # ------------------------------------------------------------------

    if metrics.pe_ratio is not None:
        if metrics.pe_ratio > THRESHOLDS["pe_ratio_very_high"]:
            _add_risk(risk_factors,
                      f"Very high P/E of {metrics.pe_ratio:.1f}× indicates the market "
                      "prices in substantial future growth. Any disappointment could "
                      "cause a sharp valuation re-rating.",
                      "HIGH")
        elif metrics.pe_ratio > THRESHOLDS["pe_ratio_elevated"]:
            _add_risk(risk_factors,
                      f"Elevated P/E of {metrics.pe_ratio:.1f}× means the stock is priced "
                      "for continued strong growth. Growth slowdown is a valuation risk.",
                      "MEDIUM")
            log(state, "Risk & Trend Analysis",
                f"MEDIUM RISK: Elevated P/E {metrics.pe_ratio:.1f}×")

    # ------------------------------------------------------------------
    # CASH FLOW SIGNAL
    # ------------------------------------------------------------------

    if metrics.free_cash_flow is not None:
        if metrics.free_cash_flow > 0:
            positive_trends.append(
                f"Positive free cash flow of ${metrics.free_cash_flow/1e9:.1f}B confirms "
                "that accounting profits are backed by real cash generation.")
        else:
            _add_risk(risk_factors,
                      f"Negative free cash flow of ${metrics.free_cash_flow/1e9:.1f}B. "
                      "The company is consuming cash — monitor sustainability.",
                      "MEDIUM")
            negative_trends.append(
                "Negative free cash flow indicates cash consumption.")

    # ------------------------------------------------------------------
    # SENTIMENT RISK SIGNAL
    # ------------------------------------------------------------------

    if sentiment.overall_sentiment == "NEGATIVE":
        _add_risk(risk_factors,
                  "Recent news sentiment is negative. While sentiment does not directly "
                  "reflect financial performance, sustained negative press can affect "
                  "consumer confidence and investor perception.",
                  "LOW")
        negative_trends.append("Negative news sentiment in recent headlines.")
        log(state, "Risk & Trend Analysis",
            "LOW RISK: Negative news sentiment noted.")

    elif sentiment.overall_sentiment == "POSITIVE":
        positive_trends.append(
            "Positive news sentiment — recent headlines reflect a generally "
            "favourable market narrative.")

    # ------------------------------------------------------------------
    # DETERMINE OVERALL RISK LEVEL
    # ------------------------------------------------------------------
    high_count   = sum(1 for r in risk_factors if r["severity"] == "HIGH")
    medium_count = sum(1 for r in risk_factors if r["severity"] == "MEDIUM")

    if high_count >= 2:
        overall_risk = "HIGH"
    elif high_count == 1 or medium_count >= 2:
        overall_risk = "MEDIUM"
    else:
        overall_risk = "LOW"

    log(state, "Risk & Trend Analysis",
        f"Risk factors: {len(risk_factors)} total "
        f"({high_count} HIGH, {medium_count} MEDIUM, "
        f"{len(risk_factors)-high_count-medium_count} LOW).")
    log(state, "Risk & Trend Analysis",
        f"Overall risk level: {overall_risk}.")
    log(state, "Risk & Trend Analysis",
        f"Positive trends: {len(positive_trends)} | "
        f"Negative trends: {len(negative_trends)}.")
    log(state, "Risk & Trend Analysis",
        "DISCLAIMER: Risk signals are based on current reported data. "
        "They do not predict future stock price movements.")

    log_stage_complete(state, "Risk & Trend Analysis")

    return RiskAnalysis(
        symbol=metrics.symbol,
        risk_factors=risk_factors,
        positive_trends=positive_trends,
        negative_trends=negative_trends,
        overall_risk_level=overall_risk,
    )

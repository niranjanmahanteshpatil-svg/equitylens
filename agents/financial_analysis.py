"""
agents/financial_analysis.py — EquityLens Financial Analysis Agent
===================================================================
Calls the pure-Python financial_engine to calculate KPIs and ratios
from validated data, then packages results into FinancialMetrics.

Input:  ValidationReport, WorkflowState
Output: FinancialMetrics
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ValidationReport, FinancialMetrics, WorkflowState
from core.logger import log, log_stage_start, log_stage_complete, log_stage_error
from financial_engine import ratios


def run(report: ValidationReport, state: WorkflowState) -> FinancialMetrics:
    """
    Execute the Financial Analysis Agent.

    Extracts all calculable ratios from validated data and identifies
    basic trend observations.

    Parameters
    ----------
    report : ValidationReport
        Output from the Validation Agent — contains the validated raw data.
    state  : WorkflowState
        Orchestrator state for logging.

    Returns
    -------
    FinancialMetrics
        All ratios and KPIs. Fields are None where inputs were unavailable.
    """
    log_stage_start(state, "Financial Analysis")

    raw = report.data  # The validated RawFinancialData object
    metrics = FinancialMetrics(symbol=raw.symbol)

    # ------------------------------------------------------------------
    # Calculate all ratios via the financial engine
    # ------------------------------------------------------------------
    calculated = ratios.calculate_all(
        revenue=raw.revenue,
        gross_profit=raw.gross_profit,
        operating_income=raw.operating_income,
        net_income=raw.net_income,
        interest_expense=raw.interest_expense,
        total_assets=raw.total_assets,
        total_liabilities=raw.total_liabilities,
        total_equity=raw.total_equity,
        current_assets=raw.current_assets,
        current_liabilities=raw.current_liabilities,
        total_debt=raw.total_debt,
        operating_cash_flow=raw.operating_cash_flow,
        capital_expenditure=raw.capital_expenditure,
        stock_price=raw.stock_price,
        earnings_per_share=raw.earnings_per_share,
        book_value_per_share=raw.book_value_per_share,
    )

    # ------------------------------------------------------------------
    # Map calculated values into the FinancialMetrics dataclass
    # ------------------------------------------------------------------
    metrics.gross_margin_pct               = calculated["gross_margin_pct"]
    metrics.operating_margin_pct           = calculated["operating_margin_pct"]
    metrics.net_margin_pct                 = calculated["net_margin_pct"]
    metrics.return_on_equity_pct           = calculated["return_on_equity_pct"]
    metrics.return_on_capital_employed_pct = calculated["return_on_capital_employed_pct"]
    metrics.current_ratio                  = calculated["current_ratio"]
    metrics.quick_ratio                    = calculated["quick_ratio"]
    metrics.debt_to_equity                 = calculated["debt_to_equity"]
    metrics.interest_coverage              = calculated["interest_coverage"]
    metrics.pe_ratio                       = calculated["pe_ratio"]
    metrics.pb_ratio                       = calculated["pb_ratio"]
    metrics.free_cash_flow                 = calculated["free_cash_flow"]

    # ------------------------------------------------------------------
    # Log each metric result
    # ------------------------------------------------------------------
    for metric_name, value in calculated.items():
        if value is not None:
            log(state, "Financial Analysis", f"{metric_name}: {value}")
        else:
            log(state, "Financial Analysis",
                f"{metric_name}: could not be calculated (missing inputs)", level="WARN")

    # ------------------------------------------------------------------
    # Generate plain-English trend observations
    # ------------------------------------------------------------------
    notes = []

    if metrics.net_margin_pct is not None:
        if metrics.net_margin_pct > 20:
            notes.append(f"Net margin of {metrics.net_margin_pct}% is high — above 20% indicates strong profitability.")
        elif metrics.net_margin_pct > 10:
            notes.append(f"Net margin of {metrics.net_margin_pct}% is healthy.")
        elif metrics.net_margin_pct > 0:
            notes.append(f"Net margin of {metrics.net_margin_pct}% is thin — monitor for further compression.")
        else:
            notes.append(f"Net margin of {metrics.net_margin_pct}% is negative — company is currently loss-making.")

    if metrics.current_ratio is not None:
        if metrics.current_ratio < 1.0:
            notes.append(f"Current ratio of {metrics.current_ratio} is below 1.0. While not always critical, monitor short-term liquidity.")
        else:
            notes.append(f"Current ratio of {metrics.current_ratio} indicates adequate short-term liquidity.")

    if metrics.debt_to_equity is not None:
        if metrics.debt_to_equity > 2.0:
            notes.append(f"Debt-to-equity of {metrics.debt_to_equity} is elevated. High leverage increases financial risk.")
        elif metrics.debt_to_equity > 1.0:
            notes.append(f"Debt-to-equity of {metrics.debt_to_equity} is moderate.")
        else:
            notes.append(f"Debt-to-equity of {metrics.debt_to_equity} is low — conservative use of leverage.")

    if metrics.free_cash_flow is not None:
        if metrics.free_cash_flow > 0:
            notes.append(f"Positive free cash flow of {metrics.free_cash_flow:,.0f} — the business generates real cash.")
        else:
            notes.append(f"Negative free cash flow of {metrics.free_cash_flow:,.0f} — the company is consuming cash.")

    metrics.trend_notes = notes

    # ------------------------------------------------------------------
    # Count how many ratios were successfully calculated
    # ------------------------------------------------------------------
    calculated_count = sum(1 for v in calculated.values() if v is not None)
    total_count = len(calculated)

    log_stage_complete(state, "Financial Analysis")
    log(state, "Financial Analysis",
        f"Summary: {calculated_count}/{total_count} ratios calculated successfully.")

    return metrics

"""
agents/data_validation.py — EquityLens Data Validation Agent
=============================================================
Responsible for assessing the quality and completeness of the raw
financial data produced by the Data Acquisition Agent.

Input:  RawFinancialData, WorkflowState
Output: ValidationReport

The Orchestrator will halt the pipeline if the ValidationReport
status is "CRITICAL_FAIL".
"""

from datetime import datetime, date
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import RawFinancialData, ValidationReport, WorkflowState
from core.logger import log, log_stage_start, log_stage_complete, log_stage_error


# ---------------------------------------------------------------------------
# FIELD DEFINITIONS
# ---------------------------------------------------------------------------

# These fields MUST be present. Missing any one → CRITICAL_FAIL.
# Without these, no meaningful financial ratio can be calculated.
REQUIRED_FIELDS = [
    "revenue",
    "net_income",
    "total_assets",
    "total_equity",
]

# These fields are useful but their absence does not stop the pipeline.
# Missing any of these → WARN.
RECOMMENDED_FIELDS = [
    "gross_profit",
    "operating_income",
    "interest_expense",
    "total_liabilities",
    "current_assets",
    "current_liabilities",
    "total_debt",
    "market_cap",
    "stock_price",
    "operating_cash_flow",
    "capital_expenditure",
    "earnings_per_share",
    "book_value_per_share",
]

# How many months old is considered "stale"
STALENESS_THRESHOLD_MONTHS = 18


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def _is_numeric(value) -> bool:
    """Return True if value is an int or float (and not NaN-like)."""
    return isinstance(value, (int, float))


def _months_since(date_string: str) -> float:
    """
    Calculate how many months have passed since the given date string.

    Parameters
    ----------
    date_string : str
        ISO format date string, e.g. "2024-09-28"

    Returns
    -------
    float — number of months elapsed. Returns 0.0 if parsing fails.
    """
    try:
        reported = date.fromisoformat(date_string)
        today = date.today()
        delta = today - reported
        return delta.days / 30.44  # Average days per month
    except Exception:
        return 0.0


# ---------------------------------------------------------------------------
# MAIN AGENT FUNCTION
# ---------------------------------------------------------------------------

def run(raw: RawFinancialData, state: WorkflowState) -> ValidationReport:
    """
    Execute the Data Validation Agent.

    Inspects RawFinancialData for missing values, implausible figures,
    stale dates and internal inconsistencies.

    Parameters
    ----------
    raw   : RawFinancialData
        The unvalidated data from the Acquisition Agent.
    state : WorkflowState
        The orchestrator's state — used for logging.

    Returns
    -------
    ValidationReport
        status = "PASS"          → pipeline continues normally
        status = "WARN"          → pipeline continues with warnings shown
        status = "CRITICAL_FAIL" → Orchestrator must halt the pipeline
    """
    log_stage_start(state, "Data Validation")

    issues = []
    missing_fields = []
    suspect_fields = []
    is_stale = False
    critical_fail = False

    # ------------------------------------------------------------------
    # CHECK 1 — Required fields: missing or non-numeric → CRITICAL_FAIL
    # ------------------------------------------------------------------
    for field_name in REQUIRED_FIELDS:
        value = getattr(raw, field_name, None)

        if value is None:
            issues.append(f"CRITICAL: Required field '{field_name}' is missing (None).")
            missing_fields.append(field_name)
            critical_fail = True
            log(state, "Data Validation",
                f"Required field missing: {field_name}", level="ERROR")

        elif not _is_numeric(value):
            issues.append(
                f"CRITICAL: Required field '{field_name}' has non-numeric value: {value!r}"
            )
            suspect_fields.append(field_name)
            critical_fail = True
            log(state, "Data Validation",
                f"Required field non-numeric: {field_name} = {value!r}", level="ERROR")

    # ------------------------------------------------------------------
    # CHECK 2 — Recommended fields: missing → WARN only
    # ------------------------------------------------------------------
    for field_name in RECOMMENDED_FIELDS:
        value = getattr(raw, field_name, None)

        if value is None:
            issues.append(f"WARN: Recommended field '{field_name}' is missing.")
            missing_fields.append(field_name)
            log(state, "Data Validation",
                f"Recommended field missing: {field_name}", level="WARN")

        elif not _is_numeric(value):
            issues.append(
                f"WARN: Recommended field '{field_name}' has non-numeric value: {value!r}"
            )
            suspect_fields.append(field_name)
            log(state, "Data Validation",
                f"Recommended field non-numeric: {field_name} = {value!r}", level="WARN")

    # ------------------------------------------------------------------
    # CHECK 3 — Plausibility checks on key values
    # ------------------------------------------------------------------

    # Revenue must be positive — a company cannot have negative revenue
    if raw.revenue is not None and _is_numeric(raw.revenue) and raw.revenue <= 0:
        issues.append(
            f"CRITICAL: Revenue is not positive ({raw.revenue:,.0f}). "
            "This suggests a data error."
        )
        suspect_fields.append("revenue")
        critical_fail = True
        log(state, "Data Validation",
            f"Revenue implausible: {raw.revenue}", level="ERROR")

    # Total assets should be positive
    if raw.total_assets is not None and _is_numeric(raw.total_assets) and raw.total_assets <= 0:
        issues.append(f"WARN: Total assets is not positive ({raw.total_assets:,.0f}).")
        suspect_fields.append("total_assets")
        log(state, "Data Validation",
            f"Total assets implausible: {raw.total_assets}", level="WARN")

    # Balance sheet consistency: Total assets ≈ Total liabilities + Total equity
    # We allow a 15% tolerance because yfinance sometimes reports minority interest
    # or other items that cause small discrepancies.
    if (raw.total_assets is not None
            and raw.total_liabilities is not None
            and raw.total_equity is not None
            and all(_is_numeric(v) for v in [raw.total_assets, raw.total_liabilities, raw.total_equity])):

        reconstructed = raw.total_liabilities + raw.total_equity
        if raw.total_assets != 0:
            discrepancy_pct = abs(raw.total_assets - reconstructed) / abs(raw.total_assets)
            if discrepancy_pct > 0.15:
                issues.append(
                    f"WARN: Balance sheet inconsistency detected. "
                    f"Assets={raw.total_assets:,.0f}, "
                    f"Liabilities+Equity={reconstructed:,.0f} "
                    f"({discrepancy_pct*100:.1f}% difference)."
                )
                suspect_fields.append("total_assets")
                log(state, "Data Validation",
                    f"Balance sheet discrepancy: {discrepancy_pct*100:.1f}%", level="WARN")

    # ------------------------------------------------------------------
    # CHECK 4 — Staleness check
    # ------------------------------------------------------------------
    if raw.reporting_period:
        months_old = _months_since(raw.reporting_period)
        if months_old > STALENESS_THRESHOLD_MONTHS:
            is_stale = True
            issues.append(
                f"WARN: Reporting period '{raw.reporting_period}' is "
                f"{months_old:.0f} months old (threshold: {STALENESS_THRESHOLD_MONTHS} months). "
                "Data may not reflect current conditions."
            )
            log(state, "Data Validation",
                f"Stale data: {raw.reporting_period} ({months_old:.0f} months old)",
                level="WARN")
        else:
            log(state, "Data Validation",
                f"Reporting period {raw.reporting_period} is current "
                f"({months_old:.0f} months old).")
    else:
        issues.append("WARN: Reporting period not available — cannot verify data freshness.")
        log(state, "Data Validation",
            "Reporting period unknown.", level="WARN")

    # ------------------------------------------------------------------
    # CHECK 5 — News headlines present?
    # ------------------------------------------------------------------
    if not raw.news_headlines:
        issues.append("WARN: No news headlines retrieved — sentiment analysis will be limited.")
        log(state, "Data Validation",
            "No news headlines available.", level="WARN")
    else:
        log(state, "Data Validation",
            f"{len(raw.news_headlines)} news headlines available for sentiment analysis.")

    # ------------------------------------------------------------------
    # DETERMINE FINAL STATUS
    # ------------------------------------------------------------------
    if critical_fail:
        status = "CRITICAL_FAIL"
        log_stage_error(state, "Data Validation",
                        f"Critical validation failures: {missing_fields + suspect_fields}")
    elif len(issues) > 0:
        status = "WARN"
        log(state, "Data Validation",
            f"Validation passed with {len(issues)} warning(s).", level="WARN")
        log_stage_complete(state, "Data Validation")
    else:
        status = "PASS"
        log(state, "Data Validation", "All checks passed — data is clean.")
        log_stage_complete(state, "Data Validation")

    # ------------------------------------------------------------------
    # BUILD AND RETURN THE VALIDATION REPORT
    # ------------------------------------------------------------------
    report = ValidationReport(
        data=raw,
        status=status,
        issues=issues,
        missing_fields=missing_fields,
        suspect_fields=suspect_fields,
        is_stale=is_stale,
    )

    log(state, "Data Validation",
        f"Final status: {status} | "
        f"Issues: {len(issues)} | "
        f"Missing: {len(missing_fields)} | "
        f"Suspect: {len(suspect_fields)}")

    return report

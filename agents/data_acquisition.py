"""
agents/data_acquisition.py — EquityLens Data Acquisition Agent
===============================================================
Responsible for fetching real financial data from Yahoo Finance
using the yfinance library.

Input:  AnalysisRequest, WorkflowState
Output: RawFinancialData

This agent does NOT validate data — that is the Validation Agent's job.
It records what it found (or could not find) and passes it on.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import AnalysisRequest, RawFinancialData, WorkflowState
from core.logger import log, log_stage_start, log_stage_complete, log_stage_error


# ---------------------------------------------------------------------------
# HELPER — safe value extraction from a pandas DataFrame
# ---------------------------------------------------------------------------

def _safe_get(df: pd.DataFrame, row_name: str, col_index: int = 0):
    """
    Safely extract a single numeric value from a pandas DataFrame.

    Parameters
    ----------
    df         : The DataFrame to read from (e.g. income statement)
    row_name   : The row label to look for (e.g. "Total Revenue")
    col_index  : Which column (year) to read — 0 = most recent

    Returns
    -------
    float if the value exists and is numeric, otherwise None.

    Why this exists:
    ----------------
    yfinance DataFrames use inconsistent row names across companies and
    time periods. If a row does not exist, pandas raises a KeyError.
    This function absorbs that error and returns None instead of crashing.
    """
    try:
        if df is None or df.empty:
            return None
        if row_name not in df.index:
            return None
        value = df.loc[row_name].iloc[col_index]
        # Convert to plain Python float; return None for NaN
        if pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


def _safe_get_str(df: pd.DataFrame, row_name: str, col_index: int = 0):
    """Same as _safe_get but returns a string (used for date fields)."""
    try:
        if df is None or df.empty:
            return None
        if row_name not in df.index:
            return None
        value = df.loc[row_name].iloc[col_index]
        if pd.isna(value):
            return None
        return str(value)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# MAIN AGENT FUNCTION
# ---------------------------------------------------------------------------

def run(request: AnalysisRequest, state: WorkflowState) -> RawFinancialData:
    """
    Execute the Data Acquisition Agent.

    Fetches financial statements, company info and news for the requested
    stock symbol from Yahoo Finance.

    Parameters
    ----------
    request : AnalysisRequest
        Contains the symbol and configuration from the user.
    state   : WorkflowState
        The orchestrator's state object — used for logging.

    Returns
    -------
    RawFinancialData
        Populated with whatever data was successfully retrieved.
        Fields that could not be retrieved will be None.
    """
    log_stage_start(state, "Data Acquisition")

    # Initialise the result object — all financial fields start as None
    raw = RawFinancialData(symbol=request.symbol)

    # ------------------------------------------------------------------
    # STEP 1 — Create the yfinance Ticker object
    # ------------------------------------------------------------------
    # A Ticker object is yfinance's representation of a company.
    # Simply creating it does not make any network call yet.
    # ------------------------------------------------------------------
    try:
        ticker = yf.Ticker(request.symbol)
        log(state, "Data Acquisition", f"Ticker object created for {request.symbol}")
    except Exception as e:
        log_stage_error(state, "Data Acquisition", f"Could not create ticker: {e}")
        return raw

    # ------------------------------------------------------------------
    # STEP 2 — Fetch company info (name, sector, market cap, price)
    # ------------------------------------------------------------------
    try:
        info = ticker.info  # Returns a dictionary of company metadata

        raw.market_cap        = info.get("marketCap")
        raw.stock_price       = info.get("currentPrice") or info.get("regularMarketPrice")
        raw.shares_outstanding = info.get("sharesOutstanding")
        raw.earnings_per_share = info.get("trailingEps")
        raw.book_value_per_share = info.get("bookValue")

        # Store company name back into the request so the dashboard can display it
        request.company_name = info.get("longName") or info.get("shortName") or request.symbol

        log(state, "Data Acquisition",
            f"Company info retrieved: {request.company_name}, "
            f"Market cap: {raw.market_cap}")
    except Exception as e:
        log(state, "Data Acquisition",
            f"Could not retrieve company info: {e}", level="WARN")
        # Non-fatal — continue with other data sources

    # ------------------------------------------------------------------
    # STEP 3 — Fetch the annual income statement
    # ------------------------------------------------------------------
    # The income statement shows revenue, costs and profit over time.
    # yfinance returns it as a DataFrame with rows = line items,
    # columns = fiscal year end dates (most recent first).
    # ------------------------------------------------------------------
    try:
        income_stmt = ticker.financials  # Annual income statement

        if income_stmt is not None and not income_stmt.empty:
            raw.revenue          = _safe_get(income_stmt, "Total Revenue")
            raw.gross_profit     = _safe_get(income_stmt, "Gross Profit")
            raw.operating_income = _safe_get(income_stmt, "Operating Income")
            raw.net_income       = _safe_get(income_stmt, "Net Income")
            raw.interest_expense = _safe_get(income_stmt, "Interest Expense")

            # Record the most recent reporting period (column 0 = most recent year)
            if income_stmt.columns is not None and len(income_stmt.columns) > 0:
                raw.reporting_period = str(income_stmt.columns[0].date())

            log(state, "Data Acquisition",
                f"Income statement retrieved. "
                f"Revenue: {raw.revenue}, Net income: {raw.net_income}")
        else:
            log(state, "Data Acquisition",
                "Income statement returned empty.", level="WARN")
    except Exception as e:
        log(state, "Data Acquisition",
            f"Could not retrieve income statement: {e}", level="WARN")

    # ------------------------------------------------------------------
    # STEP 4 — Fetch the annual balance sheet
    # ------------------------------------------------------------------
    # The balance sheet shows what the company owns (assets) and owes
    # (liabilities) at a specific date, and the equity (assets - liabilities).
    # ------------------------------------------------------------------
    try:
        balance_sheet = ticker.balance_sheet  # Annual balance sheet

        if balance_sheet is not None and not balance_sheet.empty:
            raw.total_assets        = _safe_get(balance_sheet, "Total Assets")
            raw.total_liabilities   = _safe_get(balance_sheet, "Total Liabilities Net Minority Interest")
            raw.total_equity        = _safe_get(balance_sheet, "Stockholders Equity")
            raw.current_assets      = _safe_get(balance_sheet, "Current Assets")
            raw.current_liabilities = _safe_get(balance_sheet, "Current Liabilities")
            raw.total_debt          = _safe_get(balance_sheet, "Total Debt")

            log(state, "Data Acquisition",
                f"Balance sheet retrieved. "
                f"Total assets: {raw.total_assets}, Equity: {raw.total_equity}")
        else:
            log(state, "Data Acquisition",
                "Balance sheet returned empty.", level="WARN")
    except Exception as e:
        log(state, "Data Acquisition",
            f"Could not retrieve balance sheet: {e}", level="WARN")

    # ------------------------------------------------------------------
    # STEP 5 — Fetch the annual cash flow statement
    # ------------------------------------------------------------------
    # Cash flow shows the actual movement of money:
    # - Operating cash flow: cash generated from normal business activity
    # - Capital expenditure (CapEx): money spent on physical assets
    # - Free cash flow = Operating CF - CapEx
    # ------------------------------------------------------------------
    try:
        cash_flow = ticker.cashflow  # Annual cash flow statement

        if cash_flow is not None and not cash_flow.empty:
            raw.operating_cash_flow = _safe_get(cash_flow, "Operating Cash Flow")
            # CapEx is typically reported as a negative number in yfinance
            capex = _safe_get(cash_flow, "Capital Expenditure")
            # Normalise to a negative number for consistency
            if capex is not None:
                raw.capital_expenditure = -abs(capex)

            log(state, "Data Acquisition",
                f"Cash flow retrieved. "
                f"Operating CF: {raw.operating_cash_flow}, CapEx: {raw.capital_expenditure}")
        else:
            log(state, "Data Acquisition",
                "Cash flow statement returned empty.", level="WARN")
    except Exception as e:
        log(state, "Data Acquisition",
            f"Could not retrieve cash flow: {e}", level="WARN")

    # ------------------------------------------------------------------
    # STEP 6 — Fetch recent news headlines
    # ------------------------------------------------------------------
    try:
        news = ticker.news  # List of recent news items

        if news:
            # Extract just the headline title from each news item
            raw.news_headlines = [
                item.get("content", {}).get("title", "")
                for item in news[:10]  # Cap at 10 headlines
                if item.get("content", {}).get("title")
            ]
            log(state, "Data Acquisition",
                f"Retrieved {len(raw.news_headlines)} news headlines.")
        else:
            log(state, "Data Acquisition",
                "No news headlines returned.", level="WARN")
    except Exception as e:
        log(state, "Data Acquisition",
            f"Could not retrieve news: {e}", level="WARN")

    # ------------------------------------------------------------------
    # STEP 7 — Final summary log
    # ------------------------------------------------------------------
    fields_retrieved = sum(
        1 for f in [
            raw.revenue, raw.net_income, raw.total_assets,
            raw.total_equity, raw.operating_cash_flow, raw.market_cap
        ]
        if f is not None
    )
    log_stage_complete(state, "Data Acquisition")
    log(state, "Data Acquisition",
        f"Summary: {fields_retrieved}/6 core fields retrieved successfully.")

    return raw

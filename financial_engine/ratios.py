"""
financial_engine/ratios.py — EquityLens Financial Ratio Calculator
===================================================================
Pure Python functions for every financial ratio used in EquityLens.

RULES:
  - No AI, no network calls, no imports beyond the standard library.
  - Every function returns a float (rounded to 2 decimal places)
    OR None if inputs are insufficient.
  - Every function guards against division by zero.
  - Every function has a docstring explaining the formula and meaning.

These functions are called by the Financial Analysis Agent.
They are also independently tested in tests/test_ratios.py.
"""


def _valid(*values) -> bool:
    """
    Return True only if all values are non-None numbers and no
    denominator is zero (call this before any division).

    Usage: if not _valid(numerator, denominator): return None
    """
    return all(v is not None and isinstance(v, (int, float)) for v in values)


def _round(value: float) -> float:
    """Round to 2 decimal places for consistent output."""
    return round(value, 2)


# ---------------------------------------------------------------------------
# PROFITABILITY RATIOS
# ---------------------------------------------------------------------------

def gross_margin(revenue: float, gross_profit: float):
    """
    Gross Margin (%)
    ----------------
    Formula : Gross Profit / Revenue × 100
    Meaning : Percentage of revenue remaining after direct production costs.
              Higher is better. Varies significantly by industry.
    Example : Revenue = $100, Gross Profit = $44 → Gross Margin = 44.0%
    """
    if not _valid(revenue, gross_profit):
        return None
    if revenue == 0:
        return None
    return _round((gross_profit / revenue) * 100)


def operating_margin(revenue: float, operating_income: float):
    """
    Operating Margin (%)
    --------------------
    Formula : Operating Income / Revenue × 100
    Meaning : Profit efficiency after all operating costs (wages, rent, R&D)
              but before interest and tax. Reflects core business quality.
    Example : Revenue = $100, Operating Income = $31 → Operating Margin = 31.0%
    """
    if not _valid(revenue, operating_income):
        return None
    if revenue == 0:
        return None
    return _round((operating_income / revenue) * 100)


def net_margin(revenue: float, net_income: float):
    """
    Net Profit Margin (%)
    ---------------------
    Formula : Net Income / Revenue × 100
    Meaning : The final "bottom line" — what fraction of revenue becomes
              profit after all expenses, interest and tax.
    Example : Revenue = $100, Net Income = $25 → Net Margin = 25.0%
    """
    if not _valid(revenue, net_income):
        return None
    if revenue == 0:
        return None
    return _round((net_income / revenue) * 100)


def return_on_equity(net_income: float, total_equity: float):
    """
    Return on Equity / ROE (%)
    --------------------------
    Formula : Net Income / Total Equity × 100
    Meaning : How much profit is generated per unit of shareholders' capital.
              Very high values (>100%) can occur when companies aggressively
              buy back stock, reducing equity — not necessarily a warning sign.
    Example : Net Income = $94B, Equity = $56B → ROE = 167.7%
    """
    if not _valid(net_income, total_equity):
        return None
    if total_equity == 0:
        return None
    return _round((net_income / total_equity) * 100)


def return_on_capital_employed(operating_income: float,
                               total_assets: float,
                               current_liabilities: float):
    """
    Return on Capital Employed / ROCE (%)
    --------------------------------------
    Formula : Operating Income / (Total Assets − Current Liabilities) × 100
    Meaning : Efficiency of ALL capital deployed — both equity and long-term
              debt. More complete than ROE because it includes borrowed capital.
              Capital Employed = Total Assets − Current Liabilities.
    Example : Op. Income = $132B, Assets = $365B, Curr. Liab. = $176B
              Capital Employed = $189B → ROCE = 69.8%
    """
    if not _valid(operating_income, total_assets, current_liabilities):
        return None
    capital_employed = total_assets - current_liabilities
    if capital_employed == 0:
        return None
    return _round((operating_income / capital_employed) * 100)


# ---------------------------------------------------------------------------
# LIQUIDITY RATIOS
# ---------------------------------------------------------------------------

def current_ratio(current_assets: float, current_liabilities: float):
    """
    Current Ratio
    -------------
    Formula : Current Assets / Current Liabilities
    Meaning : Can the company cover its short-term obligations with its
              short-term assets? Above 1.0 is generally comfortable.
              Below 1.0 is not automatically bad — large stable companies
              (e.g. Apple, Walmart) often run below 1.0 deliberately.
    Example : Current Assets = $143B, Current Liabilities = $176B
              → Current Ratio = 0.81
    """
    if not _valid(current_assets, current_liabilities):
        return None
    if current_liabilities == 0:
        return None
    return _round(current_assets / current_liabilities)


def quick_ratio(current_assets: float, current_liabilities: float,
                inventory: float = 0.0):
    """
    Quick Ratio (Acid-Test Ratio)
    -----------------------------
    Formula : (Current Assets − Inventory) / Current Liabilities
    Meaning : A stricter liquidity measure that excludes inventory, which
              may take time to convert to cash.
              For technology companies, inventory is often near zero,
              so quick ratio ≈ current ratio.
    Example : Current Assets = $143B, Inventory = $7B, Curr. Liab. = $176B
              → Quick Ratio = (143 - 7) / 176 = 0.77
    """
    if not _valid(current_assets, current_liabilities):
        return None
    if current_liabilities == 0:
        return None
    inv = inventory if _valid(inventory) else 0.0
    return _round((current_assets - inv) / current_liabilities)


# ---------------------------------------------------------------------------
# LEVERAGE RATIOS
# ---------------------------------------------------------------------------

def debt_to_equity(total_debt: float, total_equity: float):
    """
    Debt-to-Equity Ratio
    --------------------
    Formula : Total Debt / Total Equity
    Meaning : How much borrowed money exists per unit of shareholders' money.
              Higher = more leveraged = more financial risk.
              Some leverage is normal and healthy; very high D/E (>3) can
              indicate financial fragility.
    Example : Total Debt = $98B, Total Equity = $57B → D/E = 1.72
    """
    if not _valid(total_debt, total_equity):
        return None
    if total_equity == 0:
        return None
    return _round(total_debt / total_equity)


def interest_coverage(operating_income: float, interest_expense: float):
    """
    Interest Coverage Ratio
    -----------------------
    Formula : Operating Income / Interest Expense
              (interest_expense should be passed as a positive number)
    Meaning : How many times over can operating profit cover interest payments?
              Below 1.5× is a warning sign; below 1.0× means the company
              cannot cover interest from operations.
    Example : Operating Income = $29B, Interest Expense = $4B
              → Interest Coverage = 7.25×
    Note    : interest_expense from yfinance may be negative — we take abs().
    """
    if not _valid(operating_income, interest_expense):
        return None
    expense = abs(interest_expense)  # Normalise sign
    if expense == 0:
        return None
    return _round(operating_income / expense)


# ---------------------------------------------------------------------------
# VALUATION RATIOS
# ---------------------------------------------------------------------------

def pe_ratio(stock_price: float, earnings_per_share: float):
    """
    Price-to-Earnings Ratio (P/E)
    -----------------------------
    Formula : Stock Price / Earnings Per Share
    Meaning : How many years of current earnings are you paying for?
              A P/E of 29 means you pay $29 for every $1 of annual earnings.
              Higher P/E = higher growth expectations priced in.
              Negative P/E (loss-making company) is returned as None.
    Example : Stock Price = $229, EPS = $6.57 → P/E = 34.9×
    """
    if not _valid(stock_price, earnings_per_share):
        return None
    if earnings_per_share <= 0:
        # Negative or zero EPS makes P/E meaningless
        return None
    return _round(stock_price / earnings_per_share)


def pb_ratio(stock_price: float, book_value_per_share: float):
    """
    Price-to-Book Ratio (P/B)
    -------------------------
    Formula : Stock Price / Book Value Per Share
    Meaning : Compares market price to accounting (book) value.
              P/B > 1 means the market values the company above its
              net asset value — common for profitable, high-quality companies.
              P/B < 1 can indicate undervaluation or financial distress.
    Example : Stock Price = $229, Book Value/Share = $3.77 → P/B = 60.7×
    """
    if not _valid(stock_price, book_value_per_share):
        return None
    if book_value_per_share <= 0:
        return None
    return _round(stock_price / book_value_per_share)


# ---------------------------------------------------------------------------
# CASH FLOW METRIC
# ---------------------------------------------------------------------------

def free_cash_flow(operating_cash_flow: float, capital_expenditure: float):
    """
    Free Cash Flow (FCF)
    --------------------
    Formula : Operating Cash Flow − |Capital Expenditure|
              (CapEx is treated as an outflow regardless of sign)
    Meaning : The actual cash left over after the company has paid to
              maintain and grow its physical infrastructure.
              A company can report accounting profit but burn cash.
              Positive FCF indicates genuine financial health.
    Example : Operating CF = $145B, CapEx = $9B → FCF = $136B
    """
    if not _valid(operating_cash_flow, capital_expenditure):
        return None
    # CapEx may be stored as negative (cash outflow) — normalise
    capex = abs(capital_expenditure)
    return _round(operating_cash_flow - capex)


# ---------------------------------------------------------------------------
# CONVENIENCE FUNCTION — calculate all ratios at once
# ---------------------------------------------------------------------------

def calculate_all(
    revenue=None,
    gross_profit=None,
    operating_income=None,
    net_income=None,
    interest_expense=None,
    total_assets=None,
    total_liabilities=None,
    total_equity=None,
    current_assets=None,
    current_liabilities=None,
    total_debt=None,
    operating_cash_flow=None,
    capital_expenditure=None,
    stock_price=None,
    earnings_per_share=None,
    book_value_per_share=None,
    inventory=0.0,
) -> dict:
    """
    Calculate all available financial ratios and return them in a dictionary.
    Any ratio whose required inputs are None will appear as None in the result.
    Called by the Financial Analysis Agent.
    """
    return {
        # Profitability
        "gross_margin_pct":               gross_margin(revenue, gross_profit),
        "operating_margin_pct":           operating_margin(revenue, operating_income),
        "net_margin_pct":                 net_margin(revenue, net_income),
        "return_on_equity_pct":           return_on_equity(net_income, total_equity),
        "return_on_capital_employed_pct": return_on_capital_employed(
                                              operating_income, total_assets, current_liabilities),
        # Liquidity
        "current_ratio":  current_ratio(current_assets, current_liabilities),
        "quick_ratio":    quick_ratio(current_assets, current_liabilities, inventory),

        # Leverage
        "debt_to_equity":    debt_to_equity(total_debt, total_equity),
        "interest_coverage": interest_coverage(operating_income, interest_expense),

        # Valuation
        "pe_ratio": pe_ratio(stock_price, earnings_per_share),
        "pb_ratio": pb_ratio(stock_price, book_value_per_share),

        # Cash flow
        "free_cash_flow": free_cash_flow(operating_cash_flow, capital_expenditure),
    }

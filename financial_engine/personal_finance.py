"""
financial_engine/personal_finance.py — EquityLens Personal Finance Calculators
===============================================================================
Pure Python financial calculation functions for personal finance scenarios.

RULES (same as ratios.py):
  - No AI, no network calls, no imports beyond standard library.
  - Every function returns a result dict OR a float/None.
  - Every function validates inputs and handles edge cases.
  - Every function has a docstring explaining the concept, formula and example.

Called by agents/personal_finance.py and directly by the dashboard calculators.
"""

import math


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _valid(*values) -> bool:
    """Return True only if all values are non-None numbers."""
    return all(v is not None and isinstance(v, (int, float)) for v in values)


def _round2(v: float) -> float:
    return round(v, 2)


def _round4(v: float) -> float:
    return round(v, 4)


# ---------------------------------------------------------------------------
# EMI CALCULATOR
# ---------------------------------------------------------------------------

def emi(principal: float, annual_rate_pct: float, tenure_months: int) -> dict:
    """
    Equated Monthly Instalment (EMI)
    ---------------------------------
    Concept:
        A loan is repaid in equal monthly instalments over a fixed period.
        Each instalment covers both interest and a portion of the principal.

    Formula:
        EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)
        where:
            P = principal (loan amount)
            r = monthly interest rate = annual_rate_pct / 100 / 12
            n = tenure in months

    Parameters
    ----------
    principal        : float — loan amount (e.g. 500000 for ₹5 lakh)
    annual_rate_pct  : float — annual interest rate percentage (e.g. 8.5)
    tenure_months    : int   — loan duration in months (e.g. 240 for 20 years)

    Returns
    -------
    dict with keys:
        monthly_emi       : float — fixed monthly payment
        total_payment     : float — total amount paid over the loan tenure
        total_interest    : float — total interest paid
        principal         : float — original loan amount
        annual_rate_pct   : float — annual rate used
        tenure_months     : int   — tenure used
        amortization      : list  — first 3 and last 3 months of amortization schedule

    Example:
        emi(500000, 8.5, 240) → EMI ≈ ₹4,347/month
    """
    if not _valid(principal, annual_rate_pct) or tenure_months is None or tenure_months <= 0:
        return {"error": "Invalid inputs. Principal, rate and tenure must be positive numbers."}
    if principal <= 0:
        return {"error": "Principal must be greater than zero."}
    if annual_rate_pct < 0:
        return {"error": "Interest rate cannot be negative."}

    # Zero-interest loan — simple division
    if annual_rate_pct == 0:
        monthly = _round2(principal / tenure_months)
        return {
            "monthly_emi":    monthly,
            "total_payment":  _round2(monthly * tenure_months),
            "total_interest": 0.0,
            "principal":      principal,
            "annual_rate_pct": 0.0,
            "tenure_months":  tenure_months,
        }

    r = (annual_rate_pct / 100) / 12  # monthly rate
    n = tenure_months

    monthly = principal * r * (1 + r) ** n / ((1 + r) ** n - 1)
    total_payment  = _round2(monthly * n)
    total_interest = _round2(total_payment - principal)
    monthly        = _round2(monthly)

    # Build a compact amortization schedule (first 3 + last 3 months)
    schedule = []
    balance = principal
    for month in range(1, n + 1):
        interest_component  = _round2(balance * r)
        principal_component = _round2(monthly - interest_component)
        balance = _round2(balance - principal_component)
        if balance < 0:
            balance = 0.0
        if month <= 3 or month >= n - 2:
            schedule.append({
                "month":     month,
                "emi":       monthly,
                "interest":  interest_component,
                "principal": principal_component,
                "balance":   max(0.0, balance),
            })

    return {
        "monthly_emi":    monthly,
        "total_payment":  total_payment,
        "total_interest": total_interest,
        "principal":      principal,
        "annual_rate_pct": annual_rate_pct,
        "tenure_months":  tenure_months,
        "amortization":   schedule,
    }


# ---------------------------------------------------------------------------
# SIP CALCULATOR
# ---------------------------------------------------------------------------

def sip_future_value(monthly_investment: float,
                     annual_return_pct: float,
                     tenure_years: float) -> dict:
    """
    SIP (Systematic Investment Plan) Future Value
    -----------------------------------------------
    Concept:
        Invest a fixed amount every month. Each instalment earns compound
        returns over its remaining investment horizon. The total future
        value is the sum of all compounded instalments.

    Formula:
        FV = P × ((1 + r)^n - 1) / r × (1 + r)
        where:
            P = monthly investment
            r = monthly return rate = annual_return_pct / 100 / 12
            n = tenure in months

    Parameters
    ----------
    monthly_investment : float — amount invested each month (e.g. 5000)
    annual_return_pct  : float — expected annual return % (e.g. 12.0)
    tenure_years       : float — investment horizon in years (e.g. 10)

    Returns
    -------
    dict with:
        future_value       : float — total corpus at end of tenure
        total_invested     : float — total amount put in
        total_returns      : float — wealth gained from returns
        monthly_investment : float
        annual_return_pct  : float
        tenure_years       : float
        wealth_ratio       : float — future_value / total_invested

    Example:
        sip_future_value(5000, 12, 10) → FV ≈ ₹11.6 lakh
    """
    if not _valid(monthly_investment, annual_return_pct, tenure_years):
        return {"error": "Invalid inputs."}
    if monthly_investment <= 0 or tenure_years <= 0:
        return {"error": "Monthly investment and tenure must be positive."}
    if annual_return_pct < 0:
        return {"error": "Annual return rate cannot be negative."}

    n = int(tenure_years * 12)  # tenure in months
    total_invested = _round2(monthly_investment * n)

    if annual_return_pct == 0:
        return {
            "future_value":       total_invested,
            "total_invested":     total_invested,
            "total_returns":      0.0,
            "monthly_investment": monthly_investment,
            "annual_return_pct":  0.0,
            "tenure_years":       tenure_years,
            "wealth_ratio":       1.0,
        }

    r  = (annual_return_pct / 100) / 12
    fv = monthly_investment * ((1 + r) ** n - 1) / r * (1 + r)
    fv = _round2(fv)

    return {
        "future_value":       fv,
        "total_invested":     total_invested,
        "total_returns":      _round2(fv - total_invested),
        "monthly_investment": monthly_investment,
        "annual_return_pct":  annual_return_pct,
        "tenure_years":       tenure_years,
        "wealth_ratio":       _round2(fv / total_invested),
    }


def sip_required_monthly(target_corpus: float,
                          annual_return_pct: float,
                          tenure_years: float) -> dict:
    """
    SIP Required Monthly Investment
    --------------------------------
    Reverse SIP: given a target amount, return the monthly SIP needed.

    Parameters
    ----------
    target_corpus     : float — desired future value (e.g. 1000000 for ₹10 lakh)
    annual_return_pct : float — expected annual return %
    tenure_years      : float — investment horizon in years

    Returns
    -------
    dict with required_monthly_sip and supporting figures.
    """
    if not _valid(target_corpus, annual_return_pct, tenure_years):
        return {"error": "Invalid inputs."}
    if target_corpus <= 0 or tenure_years <= 0:
        return {"error": "Target corpus and tenure must be positive."}

    n = int(tenure_years * 12)

    if annual_return_pct == 0:
        monthly = _round2(target_corpus / n)
        return {
            "required_monthly_sip": monthly,
            "target_corpus":        target_corpus,
            "total_invested":       _round2(monthly * n),
            "tenure_years":         tenure_years,
        }

    r = (annual_return_pct / 100) / 12
    monthly = target_corpus * r / ((1 + r) ** n - 1) / (1 + r)
    monthly = _round2(monthly)

    return {
        "required_monthly_sip": monthly,
        "target_corpus":        target_corpus,
        "total_invested":       _round2(monthly * n),
        "tenure_years":         tenure_years,
        "annual_return_pct":    annual_return_pct,
    }


# ---------------------------------------------------------------------------
# COMPOUND INTEREST
# ---------------------------------------------------------------------------

def compound_interest(principal: float,
                       annual_rate_pct: float,
                       years: float,
                       compounds_per_year: int = 1) -> dict:
    """
    Compound Interest
    -----------------
    Concept:
        Interest is earned on both the original principal AND the
        accumulated interest from prior periods. The more frequently
        interest compounds, the faster the money grows.

    Formula:
        A = P × (1 + r/n)^(n×t)
        Interest = A - P
        where:
            P = principal
            r = annual rate (as decimal)
            n = compounding frequency per year
            t = time in years

    Parameters
    ----------
    principal          : float — initial investment amount
    annual_rate_pct    : float — annual interest rate %
    years              : float — investment duration in years
    compounds_per_year : int   — 1=annual, 2=semi-annual, 4=quarterly, 12=monthly

    Returns
    -------
    dict with final_amount, interest_earned, effective_annual_rate.

    Example:
        compound_interest(100000, 7, 10, 12) → ₹2,00,966 after 10 years
    """
    if not _valid(principal, annual_rate_pct, years):
        return {"error": "Invalid inputs."}
    if principal <= 0 or years <= 0:
        return {"error": "Principal and years must be positive."}
    if compounds_per_year < 1:
        return {"error": "Compounding frequency must be at least 1."}

    r  = annual_rate_pct / 100
    n  = compounds_per_year
    t  = years

    amount = principal * (1 + r / n) ** (n * t)
    interest_earned = amount - principal

    # Effective Annual Rate — the equivalent simple annual rate
    ear = ((1 + r / n) ** n - 1) * 100

    return {
        "final_amount":          _round2(amount),
        "interest_earned":       _round2(interest_earned),
        "principal":             principal,
        "annual_rate_pct":       annual_rate_pct,
        "years":                 years,
        "compounds_per_year":    compounds_per_year,
        "effective_annual_rate": _round2(ear),
        "total_return_pct":      _round2((interest_earned / principal) * 100),
    }


# ---------------------------------------------------------------------------
# CAGR — Compound Annual Growth Rate
# ---------------------------------------------------------------------------

def cagr(beginning_value: float, ending_value: float, years: float) -> dict:
    """
    Compound Annual Growth Rate (CAGR)
    -----------------------------------
    Concept:
        CAGR is the steady annual growth rate that would take an investment
        from its beginning value to its ending value. It smooths out
        year-to-year volatility into a single meaningful number.

    Formula:
        CAGR = (ending_value / beginning_value) ^ (1 / years) - 1

    Parameters
    ----------
    beginning_value : float — starting value of investment
    ending_value    : float — ending value of investment
    years           : float — number of years

    Returns
    -------
    dict with cagr_pct and supporting figures.

    Example:
        cagr(100000, 200000, 7) → CAGR ≈ 10.41%
    """
    if not _valid(beginning_value, ending_value, years):
        return {"error": "Invalid inputs."}
    if beginning_value <= 0:
        return {"error": "Beginning value must be positive."}
    if years <= 0:
        return {"error": "Years must be positive."}
    if ending_value <= 0:
        return {"error": "Ending value must be positive."}

    rate = (ending_value / beginning_value) ** (1 / years) - 1

    return {
        "cagr_pct":        _round2(rate * 100),
        "beginning_value": beginning_value,
        "ending_value":    ending_value,
        "years":           years,
        "total_return_pct": _round2((ending_value / beginning_value - 1) * 100),
    }


# ---------------------------------------------------------------------------
# INFLATION-ADJUSTED RETURN
# ---------------------------------------------------------------------------

def real_return(nominal_return_pct: float, inflation_pct: float) -> dict:
    """
    Inflation-Adjusted (Real) Return
    ----------------------------------
    Concept:
        A 10% return when inflation is 6% does NOT mean you are 10% richer
        in real purchasing-power terms. The real return uses the Fisher
        equation to calculate actual purchasing-power gain.

    Formula:
        Real Return = ((1 + nominal) / (1 + inflation)) - 1

    Parameters
    ----------
    nominal_return_pct : float — nominal investment return % (e.g. 10.0)
    inflation_pct      : float — inflation rate % (e.g. 6.0)

    Returns
    -------
    dict with real_return_pct and interpretation.

    Example:
        real_return(10, 6) → real return ≈ 3.77%
    """
    if not _valid(nominal_return_pct, inflation_pct):
        return {"error": "Invalid inputs."}

    nominal   = nominal_return_pct / 100
    inflation = inflation_pct / 100

    if inflation == -1:
        return {"error": "Inflation of -100% is not valid."}

    real = ((1 + nominal) / (1 + inflation)) - 1

    return {
        "real_return_pct":    _round2(real * 100),
        "nominal_return_pct": nominal_return_pct,
        "inflation_pct":      inflation_pct,
        "is_positive":        real > 0,
        "interpretation": (
            f"After accounting for {inflation_pct}% inflation, "
            f"your {nominal_return_pct}% nominal return gives "
            f"a real purchasing-power gain of {_round2(real * 100)}%."
            if real > 0 else
            f"Your {nominal_return_pct}% return is BELOW inflation "
            f"({inflation_pct}%). You are losing purchasing power in real terms."
        ),
    }


# ---------------------------------------------------------------------------
# SAVINGS GOAL PROJECTOR
# ---------------------------------------------------------------------------

def savings_goal(target_amount: float,
                 current_savings: float,
                 monthly_savings: float,
                 annual_return_pct: float) -> dict:
    """
    Savings Goal Time Calculator
    -----------------------------
    Concept:
        Given how much you have, how much you save monthly, and an expected
        return, calculate how many months/years until you reach your goal.

    Parameters
    ----------
    target_amount     : float — the goal amount (e.g. 1000000 for ₹10 lakh)
    current_savings   : float — existing savings (can be 0)
    monthly_savings   : float — amount added each month
    annual_return_pct : float — expected annual return on savings

    Returns
    -------
    dict with months_to_goal, years_to_goal, total_contributed, total_returns.
    """
    if not _valid(target_amount, current_savings, monthly_savings, annual_return_pct):
        return {"error": "Invalid inputs."}
    if target_amount <= 0:
        return {"error": "Target amount must be positive."}
    if monthly_savings < 0:
        return {"error": "Monthly savings cannot be negative."}
    if current_savings >= target_amount:
        return {
            "months_to_goal":    0,
            "years_to_goal":     0.0,
            "message":           "You have already reached your goal!",
            "total_contributed": 0.0,
            "total_returns":     _round2(current_savings - 0),
        }

    if annual_return_pct == 0:
        gap = target_amount - current_savings
        if monthly_savings == 0:
            return {"error": "Cannot reach goal with zero savings and zero return."}
        months = math.ceil(gap / monthly_savings)
        return {
            "months_to_goal":    months,
            "years_to_goal":     _round2(months / 12),
            "total_contributed": _round2(monthly_savings * months),
            "total_returns":     0.0,
            "final_corpus":      _round2(current_savings + monthly_savings * months),
        }

    r       = (annual_return_pct / 100) / 12
    balance = current_savings
    months  = 0
    max_months = 1200  # safety cap: 100 years

    while balance < target_amount and months < max_months:
        balance = balance * (1 + r) + monthly_savings
        months += 1

    if months >= max_months:
        return {
            "error": (
                f"Cannot reach ₹{target_amount:,.0f} within 100 years "
                f"with ₹{monthly_savings:,.0f}/month and {annual_return_pct}% return. "
                "Consider increasing monthly savings or adjusting the goal."
            )
        }

    total_contributed = _round2(monthly_savings * months)
    return {
        "months_to_goal":    months,
        "years_to_goal":     _round2(months / 12),
        "total_contributed": total_contributed,
        "total_returns":     _round2(balance - current_savings - total_contributed),
        "final_corpus":      _round2(balance),
    }


# ---------------------------------------------------------------------------
# BUDGET ALLOCATOR (50/30/20 Rule)
# ---------------------------------------------------------------------------

def budget_50_30_20(monthly_income: float) -> dict:
    """
    50/30/20 Budget Rule
    ---------------------
    Concept:
        A simple budgeting framework:
            50% → Needs  (rent, food, utilities, transport, insurance)
            30% → Wants  (dining out, entertainment, hobbies, travel)
            20% → Savings/Debt repayment

    This is a guideline — real allocations depend on personal circumstances.

    Parameters
    ----------
    monthly_income : float — monthly take-home (after-tax) income

    Returns
    -------
    dict with needs, wants, savings allocations and per-category breakdowns.
    """
    if not _valid(monthly_income) or monthly_income <= 0:
        return {"error": "Monthly income must be a positive number."}

    needs   = _round2(monthly_income * 0.50)
    wants   = _round2(monthly_income * 0.30)
    savings = _round2(monthly_income * 0.20)

    return {
        "monthly_income": monthly_income,
        "needs": {
            "amount":     needs,
            "percentage": 50,
            "examples":   ["Rent/EMI", "Groceries", "Utilities", "Transport", "Insurance", "Education fees"],
        },
        "wants": {
            "amount":     wants,
            "percentage": 30,
            "examples":   ["Dining out", "Entertainment", "Subscriptions", "Shopping", "Hobbies"],
        },
        "savings": {
            "amount":     savings,
            "percentage": 20,
            "examples":   ["Emergency fund", "SIP investments", "Loan prepayment", "Retirement savings"],
        },
        "note": (
            "This is an illustrative framework. Adjust percentages based on "
            "your actual financial situation, existing obligations and goals."
        ),
    }


# ---------------------------------------------------------------------------
# DISCOUNTED CASH FLOW (DCF) — simplified scenario
# ---------------------------------------------------------------------------

def dcf_simple(cash_flows: list,
               discount_rate_pct: float,
               terminal_growth_pct: float = 0.0) -> dict:
    """
    Simplified Discounted Cash Flow (DCF) Valuation
    -------------------------------------------------
    Concept:
        A rupee today is worth more than a rupee tomorrow.
        DCF discounts future cash flows back to their present value
        using a required rate of return (discount rate).

    Formula:
        PV of each cash flow = CF_t / (1 + r)^t
        Terminal Value = CF_last × (1 + g) / (r - g)   [if g < r]

        where r = discount rate, g = terminal growth rate

    DISCLAIMER:
        DCF results are highly sensitive to assumptions.
        This is a simplified educational scenario, not a valuation report.

    Parameters
    ----------
    cash_flows          : list of floats — projected annual free cash flows
    discount_rate_pct   : float — required rate of return % (e.g. 10.0)
    terminal_growth_pct : float — perpetual growth rate after final year (e.g. 3.0)

    Returns
    -------
    dict with intrinsic_value, pv_of_cash_flows, terminal_value, disclaimer.
    """
    if not cash_flows or not _valid(discount_rate_pct):
        return {"error": "Provide at least one cash flow and a discount rate."}
    if discount_rate_pct <= 0:
        return {"error": "Discount rate must be positive."}
    if terminal_growth_pct >= discount_rate_pct:
        return {"error": "Terminal growth rate must be less than discount rate."}

    r  = discount_rate_pct / 100
    g  = terminal_growth_pct / 100
    n  = len(cash_flows)

    pv_flows = []
    total_pv = 0.0

    for t, cf in enumerate(cash_flows, start=1):
        pv = cf / (1 + r) ** t
        pv_flows.append({"year": t, "cash_flow": cf, "present_value": _round2(pv)})
        total_pv += pv

    # Terminal value — value of all cash flows beyond the projection period
    tv = 0.0
    if cash_flows[-1] != 0:
        tv_unnormalized = cash_flows[-1] * (1 + g) / (r - g)
        tv = tv_unnormalized / (1 + r) ** n

    intrinsic_value = _round2(total_pv + tv)

    return {
        "intrinsic_value":    intrinsic_value,
        "pv_of_cash_flows":   _round2(total_pv),
        "terminal_value_pv":  _round2(tv),
        "cash_flow_schedule": pv_flows,
        "discount_rate_pct":  discount_rate_pct,
        "terminal_growth_pct": terminal_growth_pct,
        "disclaimer": (
            "DCF valuation is extremely sensitive to discount rate and "
            "terminal growth assumptions. Small changes produce large swings. "
            "This is an educational estimate, not investment advice."
        ),
    }


# ---------------------------------------------------------------------------
# CONVENIENCE — run all personal finance calculations at once
# ---------------------------------------------------------------------------

def describe_all_calculators() -> list:
    """Return names and descriptions of all available calculators."""
    return [
        {"name": "emi",              "description": "Loan EMI calculator — monthly payment, total interest, amortization schedule"},
        {"name": "sip_future_value", "description": "SIP future value — corpus from monthly investments over time"},
        {"name": "sip_required_monthly", "description": "Reverse SIP — monthly SIP needed to reach a target corpus"},
        {"name": "compound_interest","description": "Compound interest — final amount with periodic compounding"},
        {"name": "cagr",             "description": "CAGR — annualised growth rate between two values"},
        {"name": "real_return",      "description": "Inflation-adjusted return — real purchasing power gain"},
        {"name": "savings_goal",     "description": "Savings goal planner — time to reach a target amount"},
        {"name": "budget_50_30_20",  "description": "50/30/20 budget framework — needs, wants, savings split"},
        {"name": "dcf_simple",       "description": "Simplified DCF — intrinsic value estimate from cash flows"},
    ]

"""
tests/test_ratios.py — Unit Tests for financial_engine/ratios.py
=================================================================
Run with:  pytest tests/test_ratios.py -v
(from equitylens/ project root with .venv active)

Every test follows the pattern:
  - Arrange  : set up known inputs
  - Act      : call the ratio function
  - Assert   : verify the result matches the expected value

We also test every edge case:
  - None inputs
  - Zero denominators
  - Negative values where relevant
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from financial_engine.ratios import (
    gross_margin,
    operating_margin,
    net_margin,
    return_on_equity,
    return_on_capital_employed,
    current_ratio,
    quick_ratio,
    debt_to_equity,
    interest_coverage,
    pe_ratio,
    pb_ratio,
    free_cash_flow,
    calculate_all,
)


# ---------------------------------------------------------------------------
# GROSS MARGIN
# ---------------------------------------------------------------------------

class TestGrossMargin:
    def test_normal_case(self):
        # Revenue = 100, Gross Profit = 44 → 44.0%
        assert gross_margin(100, 44) == 44.0

    def test_hundred_percent(self):
        # Pure software / services company — no COGS
        assert gross_margin(100, 100) == 100.0

    def test_low_margin(self):
        # Grocery retail typically has ~2-3% gross margin
        assert gross_margin(1000, 25) == 2.5

    def test_none_revenue(self):
        assert gross_margin(None, 44) is None

    def test_none_profit(self):
        assert gross_margin(100, None) is None

    def test_zero_revenue(self):
        # Division by zero must return None, not raise an error
        assert gross_margin(0, 44) is None

    def test_negative_gross_profit(self):
        # Unusual but valid — company selling below cost
        assert gross_margin(100, -10) == -10.0


# ---------------------------------------------------------------------------
# OPERATING MARGIN
# ---------------------------------------------------------------------------

class TestOperatingMargin:
    def test_normal_case(self):
        assert operating_margin(100, 31.5) == 31.5

    def test_zero_operating_income(self):
        # Break-even on operations
        assert operating_margin(100, 0) == 0.0

    def test_none_input(self):
        assert operating_margin(None, 31.5) is None

    def test_zero_revenue(self):
        assert operating_margin(0, 31.5) is None


# ---------------------------------------------------------------------------
# NET MARGIN
# ---------------------------------------------------------------------------

class TestNetMargin:
    def test_normal_case(self):
        assert net_margin(100, 25.3) == 25.3

    def test_loss_making(self):
        # Net loss — negative margin is a valid result
        assert net_margin(100, -5) == -5.0

    def test_none_net_income(self):
        assert net_margin(100, None) is None

    def test_zero_revenue(self):
        assert net_margin(0, 25) is None


# ---------------------------------------------------------------------------
# RETURN ON EQUITY
# ---------------------------------------------------------------------------

class TestReturnOnEquity:
    def test_normal_case(self):
        # Net Income = 94, Equity = 56 → 167.86%
        assert return_on_equity(94, 56) == 167.86

    def test_negative_net_income(self):
        # Loss — ROE is negative
        assert return_on_equity(-10, 100) == -10.0

    def test_zero_equity(self):
        # Cannot divide by zero equity
        assert return_on_equity(94, 0) is None

    def test_none_input(self):
        assert return_on_equity(None, 56) is None


# ---------------------------------------------------------------------------
# RETURN ON CAPITAL EMPLOYED
# ---------------------------------------------------------------------------

class TestReturnOnCapitalEmployed:
    def test_normal_case(self):
        # Op. Income=132, Assets=365, Curr. Liab.=176 → 132/(365-176)=132/189=69.84%
        assert return_on_capital_employed(132, 365, 176) == 69.84

    def test_zero_capital_employed(self):
        # Assets = Current Liabilities → capital employed = 0
        assert return_on_capital_employed(100, 200, 200) is None

    def test_none_input(self):
        assert return_on_capital_employed(None, 365, 176) is None


# ---------------------------------------------------------------------------
# CURRENT RATIO
# ---------------------------------------------------------------------------

class TestCurrentRatio:
    def test_above_one(self):
        assert current_ratio(150, 100) == 1.5

    def test_below_one(self):
        # Apple-style: more current liabilities than assets
        assert current_ratio(143, 176) == 0.81

    def test_zero_liabilities(self):
        assert current_ratio(150, 0) is None

    def test_none_input(self):
        assert current_ratio(None, 100) is None


# ---------------------------------------------------------------------------
# QUICK RATIO
# ---------------------------------------------------------------------------

class TestQuickRatio:
    def test_with_inventory(self):
        # (143 - 7) / 176 = 0.77
        assert quick_ratio(143, 176, 7) == 0.77

    def test_no_inventory(self):
        # Technology company — inventory = 0
        assert quick_ratio(143, 176, 0) == 0.81

    def test_default_inventory(self):
        # Inventory defaults to 0.0
        assert quick_ratio(143, 176) == 0.81

    def test_zero_liabilities(self):
        assert quick_ratio(143, 0, 7) is None


# ---------------------------------------------------------------------------
# DEBT-TO-EQUITY
# ---------------------------------------------------------------------------

class TestDebtToEquity:
    def test_normal_case(self):
        assert debt_to_equity(98, 57) == 1.72

    def test_zero_equity(self):
        assert debt_to_equity(98, 0) is None

    def test_zero_debt(self):
        # Debt-free company
        assert debt_to_equity(0, 57) == 0.0

    def test_none_input(self):
        assert debt_to_equity(None, 57) is None


# ---------------------------------------------------------------------------
# INTEREST COVERAGE
# ---------------------------------------------------------------------------

class TestInterestCoverage:
    def test_normal_case(self):
        # 29 / 4 = 7.25
        assert interest_coverage(29, 4) == 7.25

    def test_negative_interest_expense(self):
        # yfinance sometimes returns interest expense as negative
        assert interest_coverage(29, -4) == 7.25

    def test_zero_interest(self):
        # Debt-free company — cannot calculate coverage
        assert interest_coverage(29, 0) is None

    def test_none_input(self):
        assert interest_coverage(None, 4) is None


# ---------------------------------------------------------------------------
# P/E RATIO
# ---------------------------------------------------------------------------

class TestPERatio:
    def test_normal_case(self):
        # Price = 229, EPS = 6.57 → 229/6.57 = 34.8554... rounds to 34.86
        assert pe_ratio(229, 6.57) == 34.86

    def test_loss_making(self):
        # Negative EPS makes P/E meaningless
        assert pe_ratio(229, -1.5) is None

    def test_zero_eps(self):
        assert pe_ratio(229, 0) is None

    def test_none_input(self):
        assert pe_ratio(None, 6.57) is None


# ---------------------------------------------------------------------------
# P/B RATIO
# ---------------------------------------------------------------------------

class TestPBRatio:
    def test_normal_case(self):
        # Price = 229, Book = 3.77 → 60.74
        assert pb_ratio(229, 3.77) == 60.74

    def test_zero_book_value(self):
        assert pb_ratio(229, 0) is None

    def test_negative_book_value(self):
        # Technically invalid for this ratio
        assert pb_ratio(229, -1) is None

    def test_none_input(self):
        assert pb_ratio(None, 3.77) is None


# ---------------------------------------------------------------------------
# FREE CASH FLOW
# ---------------------------------------------------------------------------

class TestFreeCashFlow:
    def test_normal_case(self):
        # 145 - 9 = 136
        assert free_cash_flow(145, 9) == 136.0

    def test_negative_capex_input(self):
        # yfinance stores CapEx as negative — abs() normalises it
        assert free_cash_flow(145, -9) == 136.0

    def test_zero_capex(self):
        # Software company — no physical capital expenditure
        assert free_cash_flow(100, 0) == 100.0

    def test_negative_fcf(self):
        # Company spending more on CapEx than it generates from operations
        assert free_cash_flow(50, 80) == -30.0

    def test_none_input(self):
        assert free_cash_flow(None, 9) is None


# ---------------------------------------------------------------------------
# CALCULATE_ALL — integration smoke test
# ---------------------------------------------------------------------------

class TestCalculateAll:
    def test_returns_all_keys(self):
        """Confirm calculate_all always returns a dict with all 12 ratio keys."""
        result = calculate_all()  # All inputs are None
        expected_keys = [
            "gross_margin_pct", "operating_margin_pct", "net_margin_pct",
            "return_on_equity_pct", "return_on_capital_employed_pct",
            "current_ratio", "quick_ratio",
            "debt_to_equity", "interest_coverage",
            "pe_ratio", "pb_ratio",
            "free_cash_flow",
        ]
        for key in expected_keys:
            assert key in result, f"Key '{key}' missing from calculate_all output"

    def test_all_none_when_no_inputs(self):
        """With no inputs, every ratio should be None."""
        result = calculate_all()
        for key, value in result.items():
            assert value is None, f"Expected None for {key}, got {value}"

    def test_full_dataset(self):
        """With a complete Apple-like dataset, all ratios should be non-None."""
        result = calculate_all(
            revenue=478834,
            gross_profit=180683,
            operating_income=132175,
            net_income=94320,
            interest_expense=3933,
            total_assets=364980,
            total_liabilities=308030,
            total_equity=56950,
            current_assets=143566,
            current_liabilities=176392,
            total_debt=98071,
            operating_cash_flow=145097,
            capital_expenditure=9041,
            stock_price=220,
            earnings_per_share=6.11,
            book_value_per_share=3.77,
            inventory=0,
        )
        for key, value in result.items():
            assert value is not None, f"Expected non-None for {key} with full dataset"

"""
tests/test_personal_finance.py — Unit Tests for financial_engine/personal_finance.py
Run with: pytest tests/test_personal_finance.py -v
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from financial_engine.personal_finance import (
    emi, sip_future_value, sip_required_monthly,
    compound_interest, cagr, real_return,
    savings_goal, budget_50_30_20, dcf_simple,
)


class TestEMI:
    def test_standard_loan(self):
        r = emi(500000, 8.5, 60)
        assert r["monthly_emi"] == 10258.27
        assert r["total_payment"] > 500000
        assert r["total_interest"] > 0

    def test_zero_rate(self):
        r = emi(120000, 0, 12)
        assert r["monthly_emi"] == 10000.0
        assert r["total_interest"] == 0.0

    def test_invalid_principal(self):
        r = emi(0, 8.5, 60)
        assert "error" in r

    def test_invalid_tenure(self):
        r = emi(500000, 8.5, 0)
        assert "error" in r

    def test_amortization_present(self):
        r = emi(100000, 10, 12)
        assert "amortization" in r
        assert len(r["amortization"]) > 0

    def test_none_input(self):
        r = emi(None, 8.5, 60)
        assert "error" in r


class TestSIPFutureValue:
    def test_standard_sip(self):
        r = sip_future_value(5000, 12, 10)
        assert r["future_value"] > r["total_invested"]
        assert r["total_invested"] == 600000.0  # 5000 × 120 months

    def test_zero_return(self):
        r = sip_future_value(1000, 0, 5)
        assert r["future_value"] == r["total_invested"]

    def test_wealth_ratio_above_one(self):
        r = sip_future_value(5000, 12, 10)
        assert r["wealth_ratio"] > 1.0

    def test_invalid_monthly(self):
        r = sip_future_value(0, 12, 10)
        assert "error" in r

    def test_none_input(self):
        r = sip_future_value(None, 12, 10)
        assert "error" in r


class TestSIPRequiredMonthly:
    def test_standard(self):
        r = sip_required_monthly(1000000, 12, 10)
        assert "required_monthly_sip" in r
        assert r["required_monthly_sip"] > 0

    def test_zero_return(self):
        r = sip_required_monthly(120000, 0, 10)
        assert r["required_monthly_sip"] == 1000.0

    def test_invalid_target(self):
        r = sip_required_monthly(0, 12, 10)
        assert "error" in r


class TestCompoundInterest:
    def test_annual_compounding(self):
        r = compound_interest(100000, 7, 10, 1)
        assert r["final_amount"] > 100000
        assert round(r["final_amount"]) == 196715  # known value

    def test_monthly_compounding_beats_annual(self):
        annual  = compound_interest(100000, 7, 10, 1)["final_amount"]
        monthly = compound_interest(100000, 7, 10, 12)["final_amount"]
        assert monthly > annual

    def test_zero_rate(self):
        r = compound_interest(100000, 0, 10)
        assert r["final_amount"] == 100000.0

    def test_invalid_principal(self):
        r = compound_interest(0, 7, 10)
        assert "error" in r

    def test_ear_greater_than_nominal(self):
        r = compound_interest(100000, 10, 1, 12)
        assert r["effective_annual_rate"] > 10.0


class TestCAGR:
    def test_doubling(self):
        r = cagr(100000, 200000, 7)
        assert r["cagr_pct"] == 10.41

    def test_flat(self):
        r = cagr(100000, 100000, 5)
        assert r["cagr_pct"] == 0.0

    def test_negative_growth(self):
        r = cagr(100000, 50000, 5)
        assert r["cagr_pct"] < 0

    def test_zero_beginning(self):
        r = cagr(0, 100000, 5)
        assert "error" in r

    def test_zero_years(self):
        r = cagr(100000, 200000, 0)
        assert "error" in r


class TestRealReturn:
    def test_positive_real(self):
        r = real_return(10, 6)
        assert r["real_return_pct"] == 3.77
        assert r["is_positive"] is True

    def test_negative_real(self):
        r = real_return(5, 7)
        assert r["is_positive"] is False

    def test_equal_rates(self):
        r = real_return(5, 5)
        assert r["real_return_pct"] == 0.0

    def test_none_input(self):
        r = real_return(None, 6)
        assert "error" in r


class TestSavingsGoal:
    def test_reaches_goal(self):
        r = savings_goal(100000, 0, 5000, 8)
        assert "months_to_goal" in r
        assert r["months_to_goal"] > 0

    def test_already_reached(self):
        r = savings_goal(50000, 100000, 1000, 8)
        assert r["months_to_goal"] == 0

    def test_zero_return(self):
        r = savings_goal(60000, 0, 5000, 0)
        assert r["months_to_goal"] == 12

    def test_invalid_target(self):
        r = savings_goal(0, 1000, 500, 8)
        assert "error" in r


class TestBudget502030:
    def test_standard(self):
        r = budget_50_30_20(50000)
        assert r["needs"]["amount"]   == 25000.0
        assert r["wants"]["amount"]   == 15000.0
        assert r["savings"]["amount"] == 10000.0

    def test_sums_to_income(self):
        income = 75000
        r = budget_50_30_20(income)
        total = r["needs"]["amount"] + r["wants"]["amount"] + r["savings"]["amount"]
        assert abs(total - income) < 1  # allow rounding

    def test_invalid_income(self):
        r = budget_50_30_20(0)
        assert "error" in r


class TestDCFSimple:
    def test_basic_dcf(self):
        flows = [10000, 11000, 12000, 13000, 14000]
        r = dcf_simple(flows, 10, 3)
        assert r["intrinsic_value"] > 0
        assert "disclaimer" in r

    def test_no_terminal_growth(self):
        flows = [10000, 10000, 10000]
        r = dcf_simple(flows, 10, 0)
        assert r["intrinsic_value"] > 0

    def test_terminal_growth_exceeds_discount(self):
        r = dcf_simple([10000], 5, 10)
        assert "error" in r

    def test_empty_cash_flows(self):
        r = dcf_simple([], 10)
        assert "error" in r

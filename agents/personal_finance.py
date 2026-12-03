"""
agents/personal_finance.py — EquityLens Personal Finance Agent
==============================================================
Conversational personal finance guidance assistant.

Capabilities:
  - EMI calculations
  - SIP projections (future value + required monthly)
  - Compound interest
  - CAGR
  - Inflation-adjusted returns
  - Savings goal planning
  - Budget planning (50/30/20 rule)
  - Simplified DCF scenarios
  - Financial concept explanations (India-aware)
  - Financial literacy topics

This agent does NOT:
  - Give regulated investment advice
  - Guarantee returns
  - Execute transactions
  - Ask for banking passwords or OTPs

All projections use clearly stated assumptions.
Regulatory disclaimer is always appended.
"""

import sys
import os
import re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from financial_engine.personal_finance import (
    emi, sip_future_value, sip_required_monthly,
    compound_interest, cagr, real_return,
    savings_goal, budget_50_30_20, dcf_simple,
)

# ---------------------------------------------------------------------------
# FINANCIAL LITERACY KNOWLEDGE BASE
# India-aware explanations at three levels: beginner, intermediate, advanced
# ---------------------------------------------------------------------------

CONCEPTS = {
    "sip": {
        "title": "Systematic Investment Plan (SIP)",
        "beginner": (
            "A SIP is like a monthly subscription — but instead of paying for Netflix, "
            "you invest a fixed amount into a mutual fund every month. Even ₹500/month "
            "can grow significantly over 10–20 years because of compounding. "
            "You do not need to time the market — you invest regardless of whether "
            "the market is up or down."
        ),
        "intermediate": (
            "SIP works through Rupee Cost Averaging: when markets fall, your fixed "
            "investment buys more units; when markets rise, it buys fewer. Over time "
            "this averages out your purchase cost. SIPs in equity mutual funds are "
            "regulated by SEBI. Returns are not guaranteed — historical equity SIP "
            "returns over 10+ years have typically ranged from 10–15% CAGR, "
            "but past performance does not guarantee future results."
        ),
        "advanced": (
            "SIPs create a disciplined investment habit while managing sequence-of-returns "
            "risk. The future value formula is: FV = P × ((1+r)^n - 1)/r × (1+r), "
            "where P = monthly amount, r = monthly return rate, n = months. "
            "Tax treatment: ELSS SIPs qualify for ₹1.5L deduction under Section 80C. "
            "Equity fund gains held >1 year are taxed as LTCG at 10% above ₹1L threshold."
        ),
    },

    "compound_interest": {
        "title": "Compound Interest",
        "beginner": (
            "Compound interest means you earn interest on your interest. "
            "If you invest ₹10,000 at 10% per year, after year 1 you have ₹11,000. "
            "In year 2, you earn 10% on ₹11,000 — not just the original ₹10,000. "
            "This is why starting early makes such a huge difference. "
            "Albert Einstein reportedly called it the 'eighth wonder of the world.'"
        ),
        "intermediate": (
            "The formula is A = P × (1 + r/n)^(n×t), where P = principal, "
            "r = annual rate, n = compounding frequency, t = years. "
            "More frequent compounding means slightly higher returns. "
            "Monthly compounding (n=12) gives a higher Effective Annual Rate (EAR) "
            "than annual compounding (n=1) at the same nominal rate."
        ),
        "advanced": (
            "EAR = (1 + r/n)^n - 1. As n → ∞ (continuous compounding), "
            "A = P × e^(r×t). The difference between simple and compound interest "
            "grows exponentially with time — this is why long-duration investments "
            "dramatically outperform short-term ones at the same rate."
        ),
    },

    "emi": {
        "title": "Equated Monthly Instalment (EMI)",
        "beginner": (
            "An EMI is the fixed amount you pay every month to repay a loan. "
            "It is split into two parts: interest (what the bank charges) and "
            "principal (repayment of the actual loan). In the early months, "
            "most of your EMI goes to interest. Towards the end, most goes to principal. "
            "This is called an amortising loan."
        ),
        "intermediate": (
            "EMI formula: EMI = P × r × (1+r)^n / ((1+r)^n - 1). "
            "A higher interest rate or longer tenure increases total interest paid. "
            "Making prepayments reduces the outstanding principal, which reduces "
            "future interest and can shorten the loan tenure significantly."
        ),
        "advanced": (
            "EMI is calculated using present value of an annuity. "
            "The total interest paid = EMI × n - P. "
            "An amortization schedule shows the exact breakdown each month. "
            "In India, home loans allow tax deductions: principal under Section 80C "
            "(up to ₹1.5L), interest under Section 24(b) (up to ₹2L for self-occupied)."
        ),
    },

    "diversification": {
        "title": "Diversification",
        "beginner": (
            "Diversification means spreading your money across different types of "
            "investments — stocks, bonds, gold, fixed deposits — so that if one "
            "investment performs badly, the others can cushion the impact. "
            "Think of it as 'don't put all your eggs in one basket.'"
        ),
        "intermediate": (
            "Diversification reduces unsystematic (company-specific) risk but cannot "
            "eliminate systematic (market-wide) risk. A well-diversified portfolio "
            "includes assets with low or negative correlation — when equities fall, "
            "bonds or gold may hold their value. Index funds provide instant "
            "diversification across hundreds of companies at low cost."
        ),
        "advanced": (
            "Modern Portfolio Theory (Markowitz) shows that an optimal portfolio "
            "maximises return for a given level of risk. The efficient frontier "
            "represents the best possible risk-return combinations. Correlation "
            "coefficient between assets determines diversification benefit. "
            "Adding assets with correlation < 1 reduces portfolio standard deviation."
        ),
    },

    "inflation": {
        "title": "Inflation",
        "beginner": (
            "Inflation means prices rise over time — ₹100 today buys less in 10 years. "
            "India's average inflation (CPI) has historically been around 5–7% per year. "
            "This is why keeping all savings in a savings account (earning 3–4%) "
            "actually means you are losing purchasing power in real terms."
        ),
        "intermediate": (
            "Real return = ((1 + nominal return) / (1 + inflation)) - 1. "
            "If your FD earns 6.5% and inflation is 6%, your real return is only ~0.47%. "
            "Long-term equity investments historically outpace inflation in India, "
            "though with higher short-term volatility."
        ),
        "advanced": (
            "India uses CPI (Consumer Price Index) as the primary inflation benchmark. "
            "The RBI targets 4% CPI (±2% band). WPI (Wholesale Price Index) measures "
            "wholesale prices. For long-term financial planning, use a conservative "
            "inflation assumption of 6–7% for India. TIPS/inflation-linked bonds "
            "provide explicit inflation protection but are less common in India "
            "compared to sovereign gold bonds or REITs."
        ),
    },

    "mutual_fund": {
        "title": "Mutual Funds",
        "beginner": (
            "A mutual fund pools money from many investors and uses it to buy "
            "a basket of stocks, bonds or other assets, managed by a professional "
            "fund manager. When you invest ₹1,000, you buy 'units' — like slices. "
            "All mutual funds in India are regulated by SEBI."
        ),
        "intermediate": (
            "Categories: Equity (high risk/return), Debt (lower risk/return), "
            "Hybrid (mix), Index funds (passive, tracks Nifty/Sensex). "
            "Key metrics: NAV (Net Asset Value), Expense Ratio, AUM, Sharpe Ratio, "
            "Alpha, Beta. Lower expense ratio = more returns stay with you. "
            "Index funds typically have expense ratios of 0.05–0.20%."
        ),
        "advanced": (
            "SEBI's categorisation mandates standard fund categories. "
            "Direct plans have lower expense ratios than Regular plans. "
            "Tax: Equity funds — LTCG (>1 yr) 10% above ₹1L; STCG (<1 yr) 15%. "
            "Debt funds — taxed at slab rate regardless of holding period (post-2023). "
            "ELSS (Equity Linked Savings Scheme) has 3-year lock-in with 80C benefit."
        ),
    },

    "emergency_fund": {
        "title": "Emergency Fund",
        "beginner": (
            "An emergency fund is 3–6 months of your monthly expenses kept in a "
            "liquid account (like a savings account or liquid mutual fund). "
            "It protects you if you lose your job, face a medical emergency, "
            "or have an unexpected big expense — without needing to take a loan "
            "or sell investments at a bad time."
        ),
        "intermediate": (
            "Keep emergency funds in liquid instruments: high-yield savings accounts, "
            "liquid mutual funds (overnight or ultra-short duration), or sweep-in FDs. "
            "Do NOT invest emergency funds in equities — their value can fall exactly "
            "when you need the money most. 6 months is better than 3 months if you "
            "are self-employed or in a volatile industry."
        ),
        "advanced": (
            "Optimal emergency fund size depends on income stability, dependents, "
            "insurance coverage and fixed obligations. Post-tax liquid fund returns "
            "are roughly equivalent to savings account rates (5–7%). "
            "Consider maintaining a 'buffer' sweep FD that earns FD rates but "
            "auto-breaks when the savings account balance falls below a threshold."
        ),
    },

    "nps": {
        "title": "National Pension System (NPS)",
        "beginner": (
            "NPS is a government-backed retirement savings scheme in India. "
            "You invest regularly and the money is managed in market-linked funds. "
            "At retirement (age 60), you must use at least 40% to buy an annuity "
            "(monthly pension), and you can withdraw the rest as a lump sum."
        ),
        "intermediate": (
            "NPS offers two tiers: Tier I (locked-in retirement account with tax benefits) "
            "and Tier II (flexible savings, no tax benefit). "
            "Tax: contributions to Tier I get deductions under 80C (₹1.5L) and "
            "an additional ₹50,000 under Section 80CCD(1B). "
            "Fund managers include SBI, LIC, HDFC, ICICI, UTI, Kotak."
        ),
        "advanced": (
            "NPS allows asset allocation across E (Equity, max 75%), C (Corporate Bonds), "
            "G (Government Securities) and A (Alternative Assets). "
            "Active choice vs Auto choice (lifecycle fund). "
            "Partial withdrawal allowed after 3 years for specific purposes. "
            "Annuity returns are currently 5–7% — relatively low compared to SWP "
            "from mutual funds, which is why some financial planners prefer a "
            "mutual fund-based retirement corpus strategy for the flexible portion."
        ),
    },

    "ppf": {
        "title": "Public Provident Fund (PPF)",
        "beginner": (
            "PPF is a government savings scheme with a 15-year lock-in period. "
            "It currently earns around 7.1% per year (rate set by government quarterly). "
            "It is completely tax-free — contributions, interest and withdrawal are "
            "all exempt from tax. Maximum investment is ₹1.5 lakh per year."
        ),
        "intermediate": (
            "PPF is EEE status (Exempt-Exempt-Exempt): 80C deduction on investment, "
            "tax-free interest, tax-free maturity. After 15 years, you can extend "
            "in 5-year blocks. Partial withdrawals allowed from year 7. "
            "Loan against PPF available from year 3 to year 6."
        ),
        "advanced": (
            "PPF interest is compounded annually and credited on 31st March. "
            "To maximise interest, invest before 5th of each month (interest calculated "
            "on minimum balance between 5th and end of month). "
            "PPF is not market-linked — suitable for conservative portion of portfolio. "
            "Combine with ELSS for a balanced 80C strategy: PPF (guaranteed) + "
            "ELSS (equity growth potential)."
        ),
    },
}

DISCLAIMER = (
    "\n\n---\n"
    "⚠️ **Important:** This is educational financial information, not regulated investment advice. "
    "Projections use illustrative assumptions and are not guaranteed. "
    "Consult a SEBI-registered investment advisor before making investment decisions. "
    "Tax information is based on general understanding and may not apply to your specific situation."
)


# ---------------------------------------------------------------------------
# INTENT DETECTOR
# ---------------------------------------------------------------------------

def detect_intent(message: str) -> str:
    """
    Identify the user's intent from their message.

    Returns one of:
        'emi'              — loan EMI calculation
        'sip'              — SIP future value
        'sip_reverse'      — how much to invest monthly
        'compound'         — compound interest
        'cagr'             — CAGR calculation
        'real_return'      — inflation-adjusted return
        'savings_goal'     — savings goal planner
        'budget'           — budget planning
        'dcf'              — DCF valuation
        'explain_<topic>'  — explain a concept
        'unknown'          — cannot determine
    """
    msg = message.lower()

    # EMI
    if any(w in msg for w in ["emi", "loan", "home loan", "car loan", "mortgage",
                               "instalment", "installment", "borrow", "repay"]):
        return "emi"

    # SIP reverse
    if any(w in msg for w in ["how much to invest", "how much should i invest",
                               "need to invest", "monthly investment needed",
                               "target corpus", "want to reach", "corpus of"]):
        return "sip_reverse"

    # SIP explanation (must check before general SIP calc)
    if any(w in msg for w in ["what is sip", "explain sip", "tell me about sip",
                               "what are sips", "how does sip work"]):
        return "explain_sip"

    # SIP
    if any(w in msg for w in ["sip", "mutual fund", "systematic investment",
                               "monthly invest", "invest monthly", "invest every month"]):
        return "sip"

    # Compound interest
    if any(w in msg for w in ["compound", "compounding", "interest on interest",
                               "fd", "fixed deposit", "ppf"]):
        return "compound"

    # CAGR
    if any(w in msg for w in ["cagr", "growth rate", "annual growth",
                               "grew from", "went from"]):
        return "cagr"

    # Real / inflation-adjusted return
    if any(w in msg for w in ["inflation", "real return", "purchasing power",
                               "after inflation"]):
        return "real_return"

    # Savings goal
    if any(w in msg for w in ["save for", "goal", "target", "how long to save",
                               "how many months", "when will i reach",
                               "how many years to save"]):
        return "savings_goal"

    # Budget
    if any(w in msg for w in ["budget", "50/30/20", "50 30 20", "income",
                               "expense", "spending", "salary", "earn",
                               "how to manage", "monthly income"]):
        return "budget"

    # DCF
    if any(w in msg for w in ["dcf", "discounted cash flow", "valuation",
                               "intrinsic value", "fair value"]):
        return "dcf"

    # Concept explanations
    for topic in CONCEPTS:
        if topic.replace("_", " ") in msg or topic in msg:
            return f"explain_{topic}"

    # Specific explanation triggers
    if any(w in msg for w in ["explain", "what is", "what are", "how does",
                               "tell me about", "describe"]):
        # Check which topic follows
        for topic in CONCEPTS:
            if topic.replace("_", " ") in msg:
                return f"explain_{topic}"
        return "explain_general"

    return "unknown"


# ---------------------------------------------------------------------------
# NUMBER EXTRACTOR
# ---------------------------------------------------------------------------

def extract_numbers(message: str) -> list:
    """
    Extract all numeric values from a message.
    Handles: 1000, 1,000, 1.5, 1.5L, 1L, 10K, 50000, ₹5000,
             "5 lakh", "2 crore", "10 thousand"
    Returns a list of floats in the order they appear.
    """
    msg = message.replace(",", "")
    msg = re.sub(r'₹\s*', '', msg)

    numbers = []
    used_positions = set()

    # 1. Match "5 lakh", "2 crore", "10 thousand" (word form with optional space)
    word_map = [
        (r'(\d+(?:\.\d+)?)\s+lakh', 100000),
        (r'(\d+(?:\.\d+)?)\s+lakhs', 100000),
        (r'(\d+(?:\.\d+)?)\s+crore', 10000000),
        (r'(\d+(?:\.\d+)?)\s+crores', 10000000),
        (r'(\d+(?:\.\d+)?)\s+thousand', 1000),
    ]
    for pattern, multiplier in word_map:
        for match in re.finditer(pattern, msg, re.IGNORECASE):
            start = match.start()
            if start not in used_positions:
                numbers.append((start, float(match.group(1)) * multiplier))
                used_positions.add(start)

    # 2. Match shorthand: 1.5L, 2Cr, 10K (no space)
    for match in re.finditer(r'(\d+(?:\.\d+)?)\s*([lLcCkK][rR]?)\b', msg):
        start = match.start()
        if start not in used_positions:
            num    = float(match.group(1))
            suffix = match.group(2).lower()
            if suffix.startswith('l'):
                numbers.append((start, num * 100000))
            elif suffix.startswith('c'):
                numbers.append((start, num * 10000000))
            elif suffix == 'k':
                numbers.append((start, num * 1000))
            used_positions.add(start)

    # 3. Plain numbers not already captured
    for match in re.finditer(r'\b(\d+(?:\.\d+)?)\b', msg):
        start = match.start()
        if start not in used_positions:
            numbers.append((start, float(match.group(1))))

    # Sort by position and return values only
    numbers.sort(key=lambda x: x[0])
    return [v for _, v in numbers]


# ---------------------------------------------------------------------------
# RESPONSE FORMATTERS
# ---------------------------------------------------------------------------

def _fmt_inr(amount: float) -> str:
    """Format a number as Indian Rupees with lakh/crore notation."""
    if amount >= 10000000:
        return f"₹{amount/10000000:.2f} Cr"
    elif amount >= 100000:
        return f"₹{amount/100000:.2f} L"
    elif amount >= 1000:
        return f"₹{amount:,.0f}"
    else:
        return f"₹{amount:.2f}"


def format_emi_response(result: dict, original_message: str) -> str:
    """Format EMI calculation result as markdown."""
    if "error" in result:
        return f"❌ I couldn't calculate that: {result['error']}"

    p  = _fmt_inr(result['principal'])
    r  = result['annual_rate_pct']
    n  = result['tenure_months']
    yr = round(n / 12, 1)

    response = f"""### 🏦 EMI Calculation

| Field | Value |
|---|---|
| **Loan Amount** | {p} |
| **Annual Interest Rate** | {r}% |
| **Tenure** | {n} months ({yr} years) |
| **Monthly EMI** | **{_fmt_inr(result['monthly_emi'])}** |
| **Total Amount Paid** | {_fmt_inr(result['total_payment'])} |
| **Total Interest Paid** | {_fmt_inr(result['total_interest'])} |
| **Interest as % of Principal** | {round(result['total_interest']/result['principal']*100, 1)}% |

**Formula:** EMI = P × r × (1+r)ⁿ / ((1+r)ⁿ - 1)

**What this means:** You will pay {_fmt_inr(result['monthly_emi'])} every month for {yr} years. \
Of the total {_fmt_inr(result['total_payment'])} you pay, \
{_fmt_inr(result['total_interest'])} ({round(result['total_interest']/result['principal']*100, 1)}%) \
is interest — the cost of borrowing.

**Tip:** Making even one extra EMI per year can significantly reduce your total interest and loan tenure. \
Prepayments reduce the outstanding principal, which is what interest is calculated on."""

    return response + DISCLAIMER


def format_sip_response(result: dict, reverse: bool = False) -> str:
    """Format SIP calculation result as markdown."""
    if "error" in result:
        return f"❌ {result['error']}"

    if reverse:
        m = _fmt_inr(result['required_monthly_sip'])
        t = _fmt_inr(result['target_corpus'])
        inv = _fmt_inr(result['total_invested'])
        yrs = result['tenure_years']
        r   = result['annual_return_pct']

        response = f"""### 📈 SIP Required — Monthly Investment Calculator

| Field | Value |
|---|---|
| **Target Corpus** | {t} |
| **Investment Period** | {yrs} years |
| **Expected Annual Return** | {r}% |
| **Required Monthly SIP** | **{m}** |
| **Total Amount Invested** | {inv} |

**How to read this:** To accumulate {t} in {yrs} years at an assumed {r}% annual return, \
you need to invest {m} every month through a SIP.

**Important assumption:** The {r}% return is an illustrative assumption. Actual mutual fund returns vary and are not guaranteed."""
    else:
        fv  = _fmt_inr(result['future_value'])
        inv = _fmt_inr(result['total_invested'])
        ret = _fmt_inr(result['total_returns'])
        m   = _fmt_inr(result['monthly_investment'])
        yrs = result['tenure_years']
        r   = result['annual_return_pct']
        wr  = result['wealth_ratio']

        response = f"""### 📈 SIP Future Value Calculator

| Field | Value |
|---|---|
| **Monthly Investment** | {m} |
| **Investment Period** | {yrs} years |
| **Expected Annual Return** | {r}% |
| **Total Amount Invested** | {inv} |
| **Estimated Returns** | {ret} |
| **Estimated Future Value** | **{fv}** |
| **Wealth Ratio** | {wr}× (every ₹1 invested becomes ₹{wr}) |

**Formula:** FV = P × ((1+r)ⁿ - 1) / r × (1+r)

**Power of compounding:** You invested {inv} but your money grew to {fv}. \
The {ret} in returns came from your returns earning returns over time — this is compounding at work.

**Important assumption:** The {r}% return is illustrative. Equity mutual fund returns in India \
have historically been in the 10–14% range over long periods, but past performance \
does not guarantee future results."""

    return response + DISCLAIMER


def format_budget_response(result: dict) -> str:
    """Format budget allocation result as markdown."""
    if "error" in result:
        return f"❌ {result['error']}"

    inc     = _fmt_inr(result['monthly_income'])
    needs   = _fmt_inr(result['needs']['amount'])
    wants   = _fmt_inr(result['wants']['amount'])
    savings = _fmt_inr(result['savings']['amount'])

    n_examples = " · ".join(result['needs']['examples'][:4])
    w_examples = " · ".join(result['wants']['examples'][:4])
    s_examples = " · ".join(result['savings']['examples'][:4])

    return f"""### 💰 50/30/20 Budget Plan

**Monthly Income:** {inc}

| Category | Amount | % | Examples |
|---|---|---|---|
| 🏠 **Needs** | {needs} | 50% | {n_examples} |
| 🎉 **Wants** | {wants} | 30% | {w_examples} |
| 💎 **Savings/Debt** | {savings} | 20% | {s_examples} |

**How to use this:**
- Track your actual spending for one month and compare it to these targets
- If your needs exceed 50%, look for ways to reduce fixed costs
- The 20% savings should be automated — set up a standing instruction on salary day

**India context:** With a ₹{result['monthly_income']:,.0f} income, putting {savings} into SIPs and PPF every month, \
compounded over 20 years, can build substantial long-term wealth.

{result['note']}{DISCLAIMER}"""


def format_compound_response(result: dict) -> str:
    if "error" in result:
        return f"❌ {result['error']}"
    p   = _fmt_inr(result['principal'])
    fa  = _fmt_inr(result['final_amount'])
    ie  = _fmt_inr(result['interest_earned'])
    n   = result['compounds_per_year']
    freq = {1: "annually", 2: "semi-annually", 4: "quarterly", 12: "monthly"}.get(n, f"{n}× per year")

    return f"""### 📊 Compound Interest

| Field | Value |
|---|---|
| **Principal** | {p} |
| **Annual Rate** | {result['annual_rate_pct']}% |
| **Tenure** | {result['years']} years |
| **Compounding** | {freq} |
| **Effective Annual Rate** | {result['effective_annual_rate']}% |
| **Interest Earned** | {ie} |
| **Final Amount** | **{fa}** |
| **Total Return** | {result['total_return_pct']}% |

**Formula:** A = P × (1 + r/n)^(n×t)

**Key insight:** Compounding {freq} gives an effective annual rate of {result['effective_annual_rate']}% — \
higher than the stated {result['annual_rate_pct']}% because interest is added more frequently, \
and you earn interest on that interest sooner.{DISCLAIMER}"""


def format_generic_result(result: dict, label: str) -> str:
    if "error" in result:
        return f"❌ {result['error']}"
    lines = [f"### {label}\n"]
    for k, v in result.items():
        if k == "disclaimer":
            continue
        if isinstance(v, float):
            lines.append(f"- **{k.replace('_', ' ').title()}:** {v}")
        elif isinstance(v, str):
            lines.append(f"- **{k.replace('_', ' ').title()}:** {v}")
    if "disclaimer" in result:
        lines.append(f"\n*{result['disclaimer']}*")
    return "\n".join(lines) + DISCLAIMER


# ---------------------------------------------------------------------------
# MAIN AGENT FUNCTION
# ---------------------------------------------------------------------------

def respond(message: str, context: dict = None) -> dict:
    """
    Process a personal finance query and return a structured response.

    Parameters
    ----------
    message : str
        The user's natural language message.
    context : dict, optional
        Conversation context from previous turns (not yet used in Phase 1).

    Returns
    -------
    dict with:
        intent         : str   — detected intent
        response_text  : str   — markdown-formatted response
        calculator_used: str   — which calculator was called (or None)
        result_data    : dict  — raw calculator output (or None)
        needs_more_info: bool  — True if the agent needs clarification
        clarification  : str   — what additional info is needed
    """
    intent = detect_intent(message)
    numbers = extract_numbers(message)

    # ------------------------------------------------------------------
    # CONCEPT EXPLANATIONS
    # ------------------------------------------------------------------
    if intent.startswith("explain_"):
        topic = intent.replace("explain_", "")

        if topic == "general":
            return {
                "intent": intent,
                "response_text": (
                    "I can explain financial concepts including: "
                    + ", ".join(c.replace("_", " ").title() for c in CONCEPTS)
                    + ".\n\nI can also help with calculations: EMI, SIP projections, "
                    "compound interest, CAGR, inflation-adjusted returns, savings goals, "
                    "and budget planning.\n\nWhat would you like to know?"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": False,
            }

        if topic in CONCEPTS:
            c = CONCEPTS[topic]
            # Detect level
            msg_lower = message.lower()
            if any(w in msg_lower for w in ["advanced", "technical", "detailed", "in depth"]):
                explanation = c["advanced"]
                level = "Advanced"
            elif any(w in msg_lower for w in ["intermediate", "more detail", "deeper"]):
                explanation = c["intermediate"]
                level = "Intermediate"
            else:
                explanation = c["beginner"]
                level = "Beginner"

            response_text = (
                f"### {c['title']} — {level} Explanation\n\n{explanation}\n\n"
                f"*Want a more detailed explanation? Ask me for the intermediate or advanced level.*"
                f"{DISCLAIMER}"
            )
            return {
                "intent": intent,
                "response_text": response_text,
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": False,
            }

    # ------------------------------------------------------------------
    # EMI CALCULATION
    # ------------------------------------------------------------------
    if intent == "emi":
        if len(numbers) < 3:
            return {
                "intent": intent,
                "response_text": (
                    "To calculate your EMI, I need three things:\n"
                    "1. **Loan amount** (e.g. ₹5 lakh or ₹500000)\n"
                    "2. **Annual interest rate** (e.g. 8.5%)\n"
                    "3. **Tenure** in months or years (e.g. 60 months or 5 years)\n\n"
                    "Example: *Calculate EMI for a ₹5 lakh loan at 8.5% for 5 years*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: loan amount, interest rate, tenure",
            }

        # Detect tenure in years vs months
        msg_lower = message.lower()
        tenure = int(numbers[2])
        if "year" in msg_lower and tenure <= 30:
            tenure = tenure * 12  # convert years to months

        result = emi(numbers[0], numbers[1], tenure)
        return {
            "intent": intent,
            "response_text": format_emi_response(result, message),
            "calculator_used": "emi",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # SIP FUTURE VALUE
    # ------------------------------------------------------------------
    if intent == "sip":
        if len(numbers) < 3:
            return {
                "intent": intent,
                "response_text": (
                    "To calculate your SIP growth, I need:\n"
                    "1. **Monthly investment amount** (e.g. ₹5000)\n"
                    "2. **Expected annual return** (e.g. 12%)\n"
                    "3. **Investment period** in years (e.g. 10 years)\n\n"
                    "Example: *What will ₹5000/month SIP at 12% for 10 years grow to?*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: monthly amount, expected return %, tenure in years",
            }
        result = sip_future_value(numbers[0], numbers[1], numbers[2])
        return {
            "intent": intent,
            "response_text": format_sip_response(result),
            "calculator_used": "sip_future_value",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # REVERSE SIP
    # ------------------------------------------------------------------
    if intent == "sip_reverse":
        if len(numbers) < 3:
            return {
                "intent": intent,
                "response_text": (
                    "To find the monthly SIP needed, I need:\n"
                    "1. **Target corpus** (e.g. ₹50 lakh)\n"
                    "2. **Expected annual return** (e.g. 12%)\n"
                    "3. **Investment period** in years (e.g. 15 years)\n\n"
                    "Example: *How much SIP monthly to reach ₹50 lakh in 15 years at 12%?*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: target corpus, expected return %, tenure in years",
            }
        result = sip_required_monthly(numbers[0], numbers[1], numbers[2])
        return {
            "intent": intent,
            "response_text": format_sip_response(result, reverse=True),
            "calculator_used": "sip_required_monthly",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # COMPOUND INTEREST
    # ------------------------------------------------------------------
    if intent == "compound":
        if len(numbers) < 3:
            return {
                "intent": intent,
                "response_text": (
                    "For compound interest, I need:\n"
                    "1. **Principal amount** (e.g. ₹1 lakh)\n"
                    "2. **Annual interest rate** (e.g. 7%)\n"
                    "3. **Number of years** (e.g. 10)\n\n"
                    "Optionally: compounding frequency — monthly (12), quarterly (4), annual (1)\n\n"
                    "Example: *Calculate compound interest on ₹1 lakh at 7% for 10 years monthly*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: principal, rate, years",
            }
        # Detect compounding frequency
        msg_lower = message.lower()
        freq = 1
        if "monthly" in msg_lower:
            freq = 12
        elif "quarterly" in msg_lower:
            freq = 4
        elif "semi" in msg_lower:
            freq = 2

        result = compound_interest(numbers[0], numbers[1], numbers[2], freq)
        return {
            "intent": intent,
            "response_text": format_compound_response(result),
            "calculator_used": "compound_interest",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # BUDGET
    # ------------------------------------------------------------------
    if intent == "budget":
        if not numbers:
            return {
                "intent": intent,
                "response_text": (
                    "I'll help you build a budget using the 50/30/20 rule.\n\n"
                    "What is your monthly take-home income (after tax)?\n\n"
                    "Example: *I earn ₹40,000 per month*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: monthly take-home income",
            }
        result = budget_50_30_20(numbers[0])
        return {
            "intent": intent,
            "response_text": format_budget_response(result),
            "calculator_used": "budget_50_30_20",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # CAGR
    # ------------------------------------------------------------------
    if intent == "cagr":
        if len(numbers) < 3:
            return {
                "intent": intent,
                "response_text": (
                    "To calculate CAGR, I need:\n"
                    "1. **Starting value** (e.g. ₹1 lakh)\n"
                    "2. **Ending value** (e.g. ₹2 lakh)\n"
                    "3. **Number of years** (e.g. 7)\n\n"
                    "Example: *Investment grew from ₹1 lakh to ₹2 lakh in 7 years — what is the CAGR?*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: beginning value, ending value, years",
            }
        result = cagr(numbers[0], numbers[1], numbers[2])
        return {
            "intent": intent,
            "response_text": format_generic_result(result, "📊 CAGR Calculation"),
            "calculator_used": "cagr",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # REAL RETURN
    # ------------------------------------------------------------------
    if intent == "real_return":
        if len(numbers) < 2:
            return {
                "intent": intent,
                "response_text": (
                    "To calculate the real (inflation-adjusted) return:\n"
                    "1. **Nominal return %** (e.g. 10%)\n"
                    "2. **Inflation rate %** (e.g. 6%)\n\n"
                    "Example: *My investment returns 10% but inflation is 6% — what is my real return?*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: nominal return %, inflation %",
            }
        result = real_return(numbers[0], numbers[1])
        resp = format_generic_result(result, "📉 Inflation-Adjusted Return")
        if "interpretation" in result:
            resp = f"### 📉 Inflation-Adjusted Return\n\n{result['interpretation']}\n\n" \
                   f"**Real return: {result.get('real_return_pct', 'N/A')}%**{DISCLAIMER}"
        return {
            "intent": intent,
            "response_text": resp,
            "calculator_used": "real_return",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # SAVINGS GOAL
    # ------------------------------------------------------------------
    if intent == "savings_goal":
        if len(numbers) < 3:
            return {
                "intent": intent,
                "response_text": (
                    "To calculate your savings timeline:\n"
                    "1. **Target amount** (e.g. ₹5 lakh)\n"
                    "2. **Current savings** (e.g. ₹50,000 or 0 if starting fresh)\n"
                    "3. **Monthly savings** (e.g. ₹8,000)\n"
                    "4. **Expected annual return** (e.g. 7%)\n\n"
                    "Example: *I want to save ₹5 lakh. I have ₹50,000 now and can save ₹8,000/month at 7% return.*"
                ),
                "calculator_used": None,
                "result_data": None,
                "needs_more_info": True,
                "clarification": "Need: target, current savings, monthly savings, return %",
            }
        annual_ret = numbers[3] if len(numbers) >= 4 else 7.0
        result = savings_goal(numbers[0], numbers[1], numbers[2], annual_ret)
        resp = format_generic_result(result, "🎯 Savings Goal Planner")
        if "months_to_goal" in result and "error" not in result:
            m = result["months_to_goal"]
            y = result["years_to_goal"]
            fc = _fmt_inr(result.get("final_corpus", numbers[0]))
            resp = (
                f"### 🎯 Savings Goal Planner\n\n"
                f"You will reach your target in approximately **{m} months ({y} years)**.\n\n"
                f"| Field | Value |\n|---|---|\n"
                f"| **Months to Goal** | {m} |\n"
                f"| **Years to Goal** | {y} |\n"
                f"| **Total Contributed** | {_fmt_inr(result['total_contributed'])} |\n"
                f"| **Returns Earned** | {_fmt_inr(result['total_returns'])} |\n"
                f"| **Final Corpus** | {fc} |"
                f"{DISCLAIMER}"
            )
        return {
            "intent": intent,
            "response_text": resp,
            "calculator_used": "savings_goal",
            "result_data": result,
            "needs_more_info": False,
        }

    # ------------------------------------------------------------------
    # FALLBACK — unknown intent
    # ------------------------------------------------------------------
    return {
        "intent": "unknown",
        "response_text": (
            "I'm your Personal Finance Assistant. Here's what I can help with:\n\n"
            "**Calculations:**\n"
            "- EMI for any loan\n"
            "- SIP future value and required monthly investment\n"
            "- Compound interest (FD, PPF, savings)\n"
            "- CAGR between two investment values\n"
            "- Inflation-adjusted real returns\n"
            "- Savings goal timeline\n"
            "- 50/30/20 budget planning\n\n"
            "**Explanations:**\n"
            "- SIP, Mutual Funds, Compounding, EMI\n"
            "- Inflation, Diversification, Emergency Fund\n"
            "- NPS, PPF (India-specific)\n\n"
            "Try asking: *'Calculate EMI for ₹5 lakh at 8.5% for 5 years'* "
            "or *'What is SIP?'* or *'I earn ₹40,000 monthly — help me budget'*"
        ),
        "calculator_used": None,
        "result_data": None,
        "needs_more_info": False,
    }

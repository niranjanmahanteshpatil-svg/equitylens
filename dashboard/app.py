"""
dashboard/app.py — EquityLens Home Page
========================================
Landing page for the multi-page Streamlit application.
Navigate using the sidebar.

Run with:
    streamlit run dashboard/app.py
(from the equitylens/ project root with .venv active)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from core.granite import granite_available

st.set_page_config(
    page_title="EquityLens",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* ── Layout ────────────────────────────────────────────────── */
    .block-container { padding-top: 2rem; }

    /* Equal-height columns: make Streamlit column wrappers flex containers */
    [data-testid="column"] {
        display: flex;
        flex-direction: column;
    }

    /* ── Feature card shell ─────────────────────────────────────── */
    .feature-card {
        background: #0f1117;          /* dark surface matching Streamlit dark bg */
        border: 1px solid #2d3748;    /* subtle dark border */
        border-radius: 12px;
        padding: 1.75rem 1.5rem;
        flex: 1;                      /* stretch to fill equal-height column */
        display: flex;
        flex-direction: column;
        gap: 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.35);
        transition: border-color 0.2s;
    }
    .feature-card:hover {
        border-color: #3b82f6;
    }

    /* ── Card header ────────────────────────────────────────────── */
    .fc-icon {
        font-size: 1.6rem;
        line-height: 1;
        margin-bottom: 0.6rem;
        display: block;
    }
    .fc-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #f1f5f9;              /* near-white — high contrast on dark bg */
        letter-spacing: 0.01em;
        margin: 0 0 0.6rem 0;
        line-height: 1.3;
    }
    .fc-desc {
        font-size: 0.875rem;
        color: #94a3b8;              /* muted slate — readable secondary text */
        line-height: 1.6;
        margin: 0 0 1rem 0;
    }

    /* ── Section label inside card ──────────────────────────────── */
    .fc-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #3b82f6;              /* IBM-blue accent */
        margin: 0.9rem 0 0.4rem 0;
    }

    /* ── Feature list ────────────────────────────────────────────── */
    .fc-list {
        list-style: none;
        padding: 0;
        margin: 0 0 1rem 0;
    }
    .fc-list li {
        font-size: 0.84rem;
        color: #cbd5e1;              /* light slate — clearly visible */
        line-height: 1.6;
        padding: 0.15rem 0;
        padding-left: 1.1rem;
        position: relative;
    }
    .fc-list li::before {
        content: "▸";
        position: absolute;
        left: 0;
        color: #3b82f6;              /* blue bullet */
        font-size: 0.75rem;
        top: 0.22rem;
    }

    /* ── Footer tag line inside card ────────────────────────────── */
    .fc-footer {
        margin-top: auto;            /* push to bottom of card */
        padding-top: 0.9rem;
        border-top: 1px solid #1e293b;
        font-size: 0.78rem;
        color: #64748b;
        line-height: 1.5;
    }
    .fc-footer b {
        color: #94a3b8;
    }

    /* ── Header badges ──────────────────────────────────────────── */
    .granite-badge {
        display: inline-block;
        background: #1d4ed8;
        color: #eff6ff;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 20px;
        margin-left: 8px;
        vertical-align: middle;
        letter-spacing: 0.03em;
    }
    .granite-off {
        display: inline-block;
        background: #374151;
        color: #d1d5db;
        font-size: 0.7rem;
        font-weight: 500;
        padding: 3px 9px;
        border-radius: 20px;
        margin-left: 8px;
        vertical-align: middle;
    }

    /* ── Responsive grid: 1-column on narrow viewports ─────────── */
    @media (max-width: 768px) {
        [data-testid="column"] { min-width: 100% !important; }
        .feature-card { margin-bottom: 1rem; }
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------

granite_on = granite_available()
granite_html = (
    '<span class="granite-badge">IBM Granite ✓</span>'
    if granite_on else
    '<span class="granite-off">IBM Granite: WML pending</span>'
)

st.markdown(f"# 🔎 EquityLens {granite_html}", unsafe_allow_html=True)
st.markdown(
    "**Explainable Sequential AI Investment Research Analyst & Personal Finance Assistant**  \n"
    "IBM University Engagement PS-4 · Sequential Task Agent · Powered by IBM Bob & IBM Granite"
)
st.divider()

# ---------------------------------------------------------------------------
# FEATURE CARDS
# ---------------------------------------------------------------------------

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
<div class="feature-card">
  <span class="fc-icon">📊</span>
  <div class="fc-title">Equity Research</div>
  <div class="fc-desc">Analyse any publicly listed company using a 7-stage sequential AI pipeline with enforced validation gates.</div>
  <div class="fc-label">What it does</div>
  <ul class="fc-list">
    <li>Fetches live financial data from Yahoo Finance</li>
    <li>Validates data quality — 3-tier PASS / WARN / FAIL gate</li>
    <li>Calculates 12 financial ratios using Python</li>
    <li>Benchmarks against competitor companies</li>
    <li>Analyses news sentiment from recent headlines</li>
    <li>Generates a structured research report</li>
  </ul>
  <div class="fc-footer"><b>Try:</b> AAPL &nbsp;·&nbsp; MSFT &nbsp;·&nbsp; RELIANCE.NS &nbsp;·&nbsp; TCS.NS</div>
</div>
""", unsafe_allow_html=True)

with col2:
    st.markdown("""
<div class="feature-card">
  <span class="fc-icon">💰</span>
  <div class="fc-title">Personal Finance Assistant</div>
  <div class="fc-desc">Conversational financial guidance powered by a deterministic calculation engine. India-aware context.</div>
  <div class="fc-label">Calculators</div>
  <ul class="fc-list">
    <li>EMI — loan repayment with amortization</li>
    <li>SIP future value &amp; required monthly investment</li>
    <li>Compound interest (any frequency)</li>
    <li>Inflation-adjusted real returns</li>
    <li>Savings goal planner</li>
    <li>50 / 30 / 20 budget framework</li>
  </ul>
  <div class="fc-footer"><b>India-aware:</b> SIP &nbsp;·&nbsp; PPF &nbsp;·&nbsp; NPS &nbsp;·&nbsp; SEBI context &nbsp;·&nbsp; INR</div>
</div>
""", unsafe_allow_html=True)

with col3:
    granite_status = "Connected ✓" if granite_on else "WML association pending — rule-based fallback active"
    st.markdown(f"""
<div class="feature-card">
  <span class="fc-icon">🤖</span>
  <div class="fc-title">AI Analyst Chat</div>
  <div class="fc-desc">Ask financial questions in plain English. The orchestrator routes your query to the right agent automatically.</div>
  <div class="fc-label">Ask about</div>
  <ul class="fc-list">
    <li>Company analysis and valuation</li>
    <li>Financial concept explanations</li>
    <li>Investment education (stocks, MFs, bonds)</li>
    <li>Personal finance guidance</li>
  </ul>
  <div class="fc-footer"><b>IBM Granite:</b> {granite_status}</div>
</div>
""", unsafe_allow_html=True)

with col4:
    from core.quantum_service import quantum_available as _q_avail
    q_on = _q_avail()
    q_status = "IBM Quantum connected ✓" if q_on else "Local CPU simulation — no account needed"
    st.markdown(f"""
<div class="feature-card">
  <span class="fc-icon">⚛️</span>
  <div class="fc-title">Quantum Lab</div>
  <div class="fc-desc">Experimental quantum portfolio optimization using QAOA. Compare quantum-inspired vs classical Markowitz.</div>
  <div class="fc-label">What it does</div>
  <ul class="fc-list">
    <li>Encode portfolio as a QUBO optimization problem</li>
    <li>Run QAOA quantum circuit (4-qubit, p=1)</li>
    <li>Compare against classical brute-force &amp; Markowitz</li>
    <li>Visualise measurement probability distribution</li>
    <li>Connect to IBM Quantum hardware (optional)</li>
  </ul>
  <div class="fc-footer"><b>Backend:</b> {q_status}</div>
</div>
""", unsafe_allow_html=True)

st.divider()

# ---------------------------------------------------------------------------
# QUICK START
# ---------------------------------------------------------------------------

st.markdown("### Quick Start")
st.markdown("""
Use the **sidebar** (← left) to navigate between sections.

| Page | Purpose |
|---|---|
| 📊 **Equity Research** | Enter a stock symbol and run a full 7-stage analysis pipeline |
| 💰 **Personal Finance** | EMI, SIP, budget, savings goal calculators + explanations |
| 🤖 **AI Analyst Chat** | Conversational interface — ask anything financial |
| ⚛️ **Quantum Lab** | Experimental QAOA portfolio optimization vs classical Markowitz |
""")

st.divider()

# ---------------------------------------------------------------------------
# IBM TECHNOLOGY STATUS
# ---------------------------------------------------------------------------

st.markdown("### IBM Technology Status")
tech_col1, tech_col2, tech_col3, tech_col4 = st.columns(4)

with tech_col1:
    st.markdown("**IBM Bob**  \n✅ Development environment — used to build this entire application")

with tech_col2:
    st.markdown("**IBM Granite (core/granite.py)**  \n"
                + ("✅ Credentials loaded — WML service association needed to activate inference"
                   if granite_on else
                   "⚙️ Credentials not yet configured — see `.env.example`"))

with tech_col3:
    st.markdown("**IBM Cloud / watsonx.ai**  \n"
                "⚙️ Watson Machine Learning service association required  \n"
                "Once associated, Granite NLP activates automatically")

with tech_col4:
    from core.quantum_service import quantum_available as _q_check
    st.markdown("**IBM Quantum (core/quantum_service.py)**  \n"
                + ("✅ Token configured — backend discovery active"
                   if _q_check() else
                   "⚛️ Local simulation active — add `IBM_QUANTUM_TOKEN` to `.env` for QPU access"))

st.divider()
st.caption(
    "EquityLens · IBM University Engagement PS-4 · Sequential Task Agent — Investment Analyst · "
    "Built with IBM Bob, IBM Granite, IBM Quantum and Python  \n"
    "⚠️ This platform provides educational financial information only. "
    "It does not constitute regulated investment advice."
)

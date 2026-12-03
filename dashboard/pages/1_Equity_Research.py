"""
dashboard/pages/1_Equity_Research.py — EquityLens Equity Research Page
=======================================================================
Full 7-stage sequential analysis pipeline.
"""

import time
import threading
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go

from core.models import AnalysisRequest
from core.granite import granite_available
from agents.orchestrator import run as run_pipeline

st.set_page_config(page_title="Equity Research · EquityLens", page_icon="📊", layout="wide")

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    .stage-pass { color: #16a34a; font-weight: 600; }
    .stage-warn { color: #d97706; font-weight: 600; }
    .stage-fail { color: #dc2626; font-weight: 600; }
    .stage-wait { color: #9ca3af; }
</style>
""", unsafe_allow_html=True)

granite_on = granite_available()
st.title("📊 Equity Research")
st.markdown(
    "Enter a company symbol to run a full 7-stage sequential AI analysis pipeline. "
    "Supports US exchanges and Indian markets (append `.NS` for NSE, `.BO` for BSE)."
)
st.caption("Examples: `AAPL` · `MSFT` · `TSLA` · `RELIANCE.NS` · `TCS.NS` · `INFY.NS`")
st.divider()

# ---------------------------------------------------------------------------
# INPUT
# ---------------------------------------------------------------------------

col_input, col_config, col_peers = st.columns([2, 1, 2])

with col_input:
    symbol_input = st.text_input(
        label="Company symbol",
        placeholder="e.g. AAPL, RELIANCE.NS",
        max_chars=15,
    ).strip().upper()

with col_config:
    years = st.selectbox("Analysis period", [1, 2, 3, 4, 5], index=3,
                         help="Years of historical financial data")

with col_peers:
    peers_input = st.text_input(
        "Competitor symbols (optional)",
        placeholder="e.g. MSFT, GOOGL",
        help="Leave blank for auto-selection",
    )

analyse_button = st.button("▶  Run Analysis", type="primary", disabled=(symbol_input == ""))

STAGES = [
    ("Data Acquisition",        "Fetching financial data from Yahoo Finance"),
    ("Data Validation",         "Checking data quality and completeness"),
    ("Financial Analysis",      "Calculating KPIs and financial ratios"),
    ("Competitor Benchmarking", "Comparing against peer companies"),
    ("Market Sentiment",        "Analysing relevant news headlines"),
    ("Risk & Trend Analysis",   "Identifying risks and historical patterns"),
    ("Investment Report",       "Assembling the final research report"),
]


def _fmt(value, suffix="", prefix="", billions=False):
    if value is None:
        return "N/A"
    if billions:
        return f"{prefix}{value/1e9:.1f}B{suffix}"
    return f"{prefix}{value:.2f}{suffix}"


if analyse_button and symbol_input:
    competitor_symbols = [s.strip().upper() for s in peers_input.split(",") if s.strip()] \
        if peers_input.strip() else []

    request = AnalysisRequest(symbol=symbol_input, years=years,
                              competitor_symbols=competitor_symbols)

    st.divider()
    st.subheader(f"Analysis Pipeline — {symbol_input}")

    # Stage progress display
    placeholders = []
    for i, (name, desc) in enumerate(STAGES):
        ph = st.empty()
        ph.markdown(f"<span class='stage-wait'>⏳ {i+1}. {name}</span> — {desc}",
                    unsafe_allow_html=True)
        placeholders.append(ph)

    # Run pipeline in background thread
    state_holder = [None]
    err_holder   = [None]

    def _run():
        try:
            state_holder[0] = run_pipeline(request)
        except Exception as e:
            err_holder[0] = str(e)

    t = threading.Thread(target=_run)
    t.start()
    t.join()

    if err_holder[0]:
        st.error(f"Pipeline error: {err_holder[0]}")
        st.stop()

    state = state_holder[0]
    log_text = "\n".join(state.execution_log)

    # Update stage indicators
    for i, (name, desc) in enumerate(STAGES):
        if f"[ERROR] {name}" in log_text:
            placeholders[i].markdown(
                f"<span class='stage-fail'>❌ {i+1}. {name}</span> — {desc}",
                unsafe_allow_html=True)
        elif f"[WARN] {name}" in log_text:
            placeholders[i].markdown(
                f"<span class='stage-warn'>⚠️  {i+1}. {name}</span> — {desc} · warnings",
                unsafe_allow_html=True)
        elif f"[INFO] {name}: Completed" in log_text:
            placeholders[i].markdown(
                f"<span class='stage-pass'>✅ {i+1}. {name}</span> — {desc}",
                unsafe_allow_html=True)

    if state.pipeline_status != "completed":
        st.error(
            f"⚠️ Pipeline stopped at **{state.current_stage}**. "
            "Check the symbol and try again."
        )
        with st.expander("Error details"):
            if state.validation_report:
                for issue in state.validation_report.issues[:5]:
                    st.markdown(f"- {issue}")
        st.stop()

    st.success(f"✅ Analysis complete for **{request.company_name or symbol_input}**")

    # -----------------------------------------------------------------------
    # RESULTS TABS
    # -----------------------------------------------------------------------

    report  = state.final_report or {}
    metrics = state.financial_metrics
    bench   = state.benchmark_result
    sent    = state.sentiment_result
    risk    = state.risk_analysis
    val     = state.validation_report

    t1, t2, t3, t4, t5, t6 = st.tabs([
        "📊 Overview", "📈 Financials", "🏆 Benchmark",
        "📰 Sentiment", "⚠️ Risks", "🗂️ Log"
    ])

    with t1:
        ov = report.get("overview", {})
        st.markdown(f"### {ov.get('company_name', symbol_input)}")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"""
| Field | Value |
|---|---|
| **Symbol** | {ov.get('symbol','N/A')} |
| **Source** | {ov.get('data_source','Yahoo Finance')} |
| **Reporting Period** | {ov.get('reporting_period','N/A')} |
| **Analysis Date** | {ov.get('analysis_date','N/A')} |
| **Validation** | {ov.get('validation_status','N/A')} |
""")
        with c2:
            if val and val.data:
                st.markdown(f"""
| Metric | Value |
|---|---|
| **Revenue** | {_fmt(val.data.revenue, billions=True, prefix='$')} |
| **Net Income** | {_fmt(val.data.net_income, billions=True, prefix='$')} |
| **Market Cap** | {_fmt(val.data.market_cap, billions=True, prefix='$')} |
| **Stock Price** | {_fmt(val.data.stock_price, prefix='$')} |
| **Free Cash Flow** | {_fmt(metrics.free_cash_flow if metrics else None, billions=True, prefix='$')} |
""")
        st.markdown("### Research Summary")
        for pt in report.get("summary", []):
            st.markdown(f"- {pt}")

    with t2:
        st.markdown("### Key Financial Ratios")
        if metrics:
            st.markdown("#### Profitability")
            c1,c2,c3,c4,c5 = st.columns(5)
            c1.metric("Gross Margin",     _fmt(metrics.gross_margin_pct, "%"),    help="Gross Profit / Revenue × 100")
            c2.metric("Operating Margin", _fmt(metrics.operating_margin_pct, "%"),help="Operating Income / Revenue × 100")
            c3.metric("Net Margin",       _fmt(metrics.net_margin_pct, "%"),       help="Net Income / Revenue × 100")
            c4.metric("ROE",              _fmt(metrics.return_on_equity_pct, "%"), help="Net Income / Total Equity × 100")
            c5.metric("ROCE",             _fmt(metrics.return_on_capital_employed_pct, "%"), help="Operating Income / Capital Employed × 100")

            st.markdown("#### Liquidity · Leverage · Valuation")
            d1,d2,d3,d4,d5 = st.columns(5)
            d1.metric("Current Ratio",  _fmt(metrics.current_ratio),          help="Current Assets / Current Liabilities")
            d2.metric("Debt/Equity",    _fmt(metrics.debt_to_equity),          help="Total Debt / Total Equity")
            d3.metric("Interest Cover", _fmt(metrics.interest_coverage, "×"),  help="Operating Income / Interest Expense")
            d4.metric("P/E Ratio",      _fmt(metrics.pe_ratio, "×"),           help="Price / Earnings Per Share")
            d5.metric("P/B Ratio",      _fmt(metrics.pb_ratio, "×"),           help="Price / Book Value Per Share")

            st.markdown("#### Cash Flow")
            st.metric("Free Cash Flow", _fmt(metrics.free_cash_flow, billions=True, prefix="$"),
                      help="Operating CF − CapEx")

            if metrics.trend_notes:
                st.markdown("#### Trend Observations")
                for n in metrics.trend_notes:
                    st.markdown(f"- {n}")
        else:
            st.warning("Financial metrics could not be calculated.")

    with t3:
        st.markdown("### Competitor Comparison")
        if bench and bench.peer_symbols:
            all_syms = [bench.target_symbol] + bench.peer_symbols
            mlabels  = {
                "net_margin_pct":"Net Margin(%)",
                "operating_margin_pct":"Op. Margin(%)",
                "return_on_equity_pct":"ROE(%)",
                "current_ratio":"Current Ratio",
                "debt_to_equity":"D/E",
                "pe_ratio":"P/E",
                "pb_ratio":"P/B",
            }
            rows = []
            for mk, ml in mlabels.items():
                row = [ml]
                for sym in all_syms:
                    v = bench.comparison_table.get(mk,{}).get(sym)
                    row.append("N/A" if v is None else f"{v:.2f}")
                rows.append(row)

            fig = go.Figure(data=[go.Table(
                header=dict(values=["Metric"]+all_syms,
                            fill_color="#1e3a5f",
                            font=dict(color="white",size=13), align="left"),
                cells=dict(values=list(zip(*rows)),
                           fill_color=[["#f8fafc" if i%2==0 else "white"]*len(rows)
                                       for i in range(len(all_syms)+1)],
                           align="left", font=dict(size=12)),
            )])
            fig.update_layout(margin=dict(t=10,b=10))
            st.plotly_chart(fig, use_container_width=True)
            st.markdown("#### Observations")
            for obs in bench.observations:
                st.markdown(f"- {obs}")
        else:
            st.info("Competitor data not available for this symbol.")

    with t4:
        st.markdown("### Market Sentiment")
        if sent:
            icons = {"POSITIVE":"🟢","NEGATIVE":"🔴","NEUTRAL":"⚪","MIXED":"🟡"}
            sc1,sc2 = st.columns([1,2])
            with sc1:
                st.metric("Sentiment", f"{icons.get(sent.overall_sentiment,'')} {sent.overall_sentiment}")
                st.metric("Score", f"{sent.sentiment_score:+.2f}", help="-1.0 to +1.0")
                st.metric("Headlines", sent.headline_count)
            with sc2:
                st.markdown("**Key themes:**")
                for th in sent.key_themes:
                    st.markdown(f"- {th}")
            if not granite_on:
                st.caption("Rule-based keyword analysis. IBM Granite NLP activates when WML is associated.")
            if val and val.data.news_headlines:
                with st.expander("View headlines"):
                    for h in val.data.news_headlines:
                        st.markdown(f"- {h}")
        else:
            st.warning("Sentiment data not available.")

    with t5:
        st.markdown("### Risk Indicators")
        if risk:
            sev = {"HIGH":"🔴","MEDIUM":"🟡","LOW":"🟢"}
            st.metric("Overall Risk Level", risk.overall_risk_level)
            st.divider()
            if risk.risk_factors:
                st.markdown("#### Risk Factors")
                for r in risk.risk_factors:
                    st.markdown(f"{sev.get(r['severity'],'')} **{r['severity']}** — {r['factor']}")
            else:
                st.success("No significant risk factors identified.")
            if risk.positive_trends:
                st.markdown("#### Positive Signals")
                for tr in risk.positive_trends:
                    st.markdown(f"✅ {tr}")
            if risk.negative_trends:
                st.markdown("#### Areas to Monitor")
                for tr in risk.negative_trends:
                    st.markdown(f"⚠️ {tr}")
            st.caption("Risk signals are based on reported financial data and do not predict future stock prices.")
        else:
            st.warning("Risk analysis not available.")

    with t6:
        st.markdown("### Pipeline Execution Log")
        st.markdown(f"*{len(state.execution_log)} entries*")
        st.code("\n".join(state.execution_log), language=None)

else:
    st.info("👆 Enter a company symbol above and click **▶ Run Analysis** to begin.", icon="📊")

st.divider()
st.caption("EquityLens · Equity Research · Data source: Yahoo Finance · Educational purposes only")

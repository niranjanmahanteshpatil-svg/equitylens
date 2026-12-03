"""
dashboard/pages/2_Personal_Finance.py — EquityLens Personal Finance Assistant
==============================================================================
Conversational personal finance calculator and education page.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from agents.personal_finance import respond
from financial_engine.personal_finance import (
    emi, sip_future_value, compound_interest,
    budget_50_30_20, savings_goal
)

st.set_page_config(
    page_title="Personal Finance · EquityLens",
    page_icon="💰",
    layout="wide"
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    .user-bubble {
        background: #e8f0fe; border-radius: 12px 12px 4px 12px;
        padding: 0.75rem 1rem; margin: 0.4rem 0; max-width: 80%;
        margin-left: auto; text-align: right;
    }
    .bot-bubble {
        background: #f7f8fa; border: 1px solid #e5e7eb;
        border-radius: 4px 12px 12px 12px;
        padding: 0.75rem 1rem; margin: 0.4rem 0; max-width: 90%;
    }
    .calc-card {
        background: #f7f8fa; border: 1px solid #e5e7eb;
        border-radius: 8px; padding: 1.2rem; margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("💰 Personal Finance Assistant")
st.markdown(
    "Ask me anything about personal finance — calculations, concepts, budgeting, "
    "investments and financial planning. India-aware: SIP, PPF, NPS, SEBI context."
)
st.divider()

# ---------------------------------------------------------------------------
# TWO COLUMN LAYOUT: Chat left, Quick Calculators right
# ---------------------------------------------------------------------------

chat_col, calc_col = st.columns([3, 2])

# ---------------------------------------------------------------------------
# LEFT — CHAT INTERFACE
# ---------------------------------------------------------------------------

with chat_col:
    st.markdown("### 💬 Chat")

    # Initialise chat history in session state
    if "pf_messages" not in st.session_state:
        st.session_state.pf_messages = [
            {
                "role": "assistant",
                "content": (
                    "Hello! I'm your Personal Finance Assistant.\n\n"
                    "I can help you with:\n"
                    "- **EMI calculations** — *'Calculate EMI for ₹5 lakh at 8.5% for 5 years'*\n"
                    "- **SIP projections** — *'What will ₹5000/month SIP at 12% for 10 years grow to?'*\n"
                    "- **Budget planning** — *'I earn ₹40,000 monthly — help me budget'*\n"
                    "- **Concept explanations** — *'What is SIP?'* or *'Explain compounding'*\n"
                    "- **Savings goals** — *'How long to save ₹5 lakh saving ₹8000/month at 7%?'*\n\n"
                    "What would you like to know?"
                )
            }
        ]

    # Display chat history
    for msg in st.session_state.pf_messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="user-bubble">👤 {msg["content"]}</div>',
                unsafe_allow_html=True
            )
        else:
            with st.container():
                st.markdown(msg["content"])

    # Suggested questions
    st.markdown("**Quick questions:**")
    q_cols = st.columns(2)
    suggestions = [
        "Calculate EMI for 5 lakh at 8.5% for 5 years",
        "What will 5000 SIP at 12% for 10 years grow to?",
        "I earn 40000 monthly help me budget",
        "What is SIP?",
        "Explain compound interest",
        "How long to save 5 lakh saving 8000 monthly at 7%?",
    ]
    for idx, suggestion in enumerate(suggestions):
        with q_cols[idx % 2]:
            if st.button(suggestion, key=f"sugg_{idx}", use_container_width=True):
                st.session_state._pf_pending = suggestion

    # Text input
    user_input = st.chat_input("Ask a personal finance question...")

    # Handle pending suggestion button click
    pending = st.session_state.pop("_pf_pending", None)
    if pending:
        user_input = pending

    if user_input:
        # Add user message
        st.session_state.pf_messages.append({"role": "user", "content": user_input})

        # Get agent response
        with st.spinner("Calculating..."):
            result = respond(user_input)
            response_text = result["response_text"]

        # Add assistant response
        st.session_state.pf_messages.append({"role": "assistant", "content": response_text})

        # Rerun to display updated history
        st.rerun()

    # Clear chat button
    if len(st.session_state.pf_messages) > 1:
        if st.button("🗑️ Clear conversation", key="clear_pf"):
            st.session_state.pf_messages = [st.session_state.pf_messages[0]]
            st.rerun()

# ---------------------------------------------------------------------------
# RIGHT — QUICK CALCULATORS
# ---------------------------------------------------------------------------

with calc_col:
    st.markdown("### 🔢 Quick Calculators")

    calc_tab1, calc_tab2, calc_tab3, calc_tab4 = st.tabs(["EMI", "SIP", "Budget", "Savings Goal"])

    # ---- EMI CALCULATOR ----
    with calc_tab1:
        st.markdown("**Loan EMI Calculator**")
        loan_amt  = st.number_input("Loan Amount (₹)", min_value=1000, value=500000, step=10000, key="emi_p")
        loan_rate = st.number_input("Annual Interest Rate (%)", min_value=0.1, max_value=36.0, value=8.5, step=0.1, key="emi_r")
        loan_yrs  = st.number_input("Tenure (years)", min_value=1, max_value=30, value=5, key="emi_y")

        if st.button("Calculate EMI", key="calc_emi", use_container_width=True):
            result = emi(loan_amt, loan_rate, int(loan_yrs * 12))
            if "error" not in result:
                st.metric("Monthly EMI", f"₹{result['monthly_emi']:,.2f}")
                c1, c2 = st.columns(2)
                c1.metric("Total Payment", f"₹{result['total_payment']/100000:.2f}L")
                c2.metric("Total Interest", f"₹{result['total_interest']/100000:.2f}L")
                interest_pct = round(result['total_interest']/result['principal']*100, 1)
                st.caption(f"Interest is {interest_pct}% of your principal over {loan_yrs} years.")

                # Simple bar chart
                import plotly.graph_objects as go
                fig = go.Figure(go.Bar(
                    x=["Principal", "Interest"],
                    y=[result['principal'], result['total_interest']],
                    marker_color=["#2563eb", "#dc2626"],
                    text=[f"₹{result['principal']/100000:.1f}L",
                          f"₹{result['total_interest']/100000:.1f}L"],
                    textposition="outside"
                ))
                fig.update_layout(
                    title="Principal vs Interest",
                    yaxis_title="Amount (₹)",
                    height=250,
                    margin=dict(t=40,b=20,l=20,r=20)
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.error(result["error"])

    # ---- SIP CALCULATOR ----
    with calc_tab2:
        st.markdown("**SIP Future Value**")
        sip_amt  = st.number_input("Monthly Investment (₹)", min_value=100, value=5000, step=500, key="sip_m")
        sip_rate = st.number_input("Expected Annual Return (%)", min_value=1.0, max_value=30.0, value=12.0, step=0.5, key="sip_r")
        sip_yrs  = st.number_input("Investment Period (years)", min_value=1, max_value=40, value=10, key="sip_y")

        if st.button("Calculate SIP", key="calc_sip", use_container_width=True):
            result = sip_future_value(sip_amt, sip_rate, sip_yrs)
            if "error" not in result:
                fv  = result['future_value']
                inv = result['total_invested']
                ret = result['total_returns']
                st.metric("Future Value",
                          f"₹{fv/100000:.2f}L" if fv < 10000000 else f"₹{fv/10000000:.2f}Cr")
                c1,c2 = st.columns(2)
                c1.metric("Invested", f"₹{inv/100000:.2f}L")
                c2.metric("Returns",  f"₹{ret/100000:.2f}L")
                st.caption(f"Wealth ratio: {result['wealth_ratio']}× — every ₹1 grew to ₹{result['wealth_ratio']}")

                import plotly.graph_objects as go
                fig = go.Figure(go.Pie(
                    labels=["Amount Invested", "Returns"],
                    values=[inv, ret],
                    hole=0.4,
                    marker_colors=["#2563eb","#16a34a"]
                ))
                fig.update_layout(height=250, margin=dict(t=10,b=10,l=10,r=10))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.error(result["error"])

    # ---- BUDGET CALCULATOR ----
    with calc_tab3:
        st.markdown("**50/30/20 Budget Rule**")
        income = st.number_input("Monthly Take-Home Income (₹)", min_value=1000, value=40000, step=1000, key="bud_inc")

        if st.button("Build Budget", key="calc_budget", use_container_width=True):
            result = budget_50_30_20(income)
            if "error" not in result:
                n = result['needs']['amount']
                w = result['wants']['amount']
                s = result['savings']['amount']
                st.metric("🏠 Needs (50%)",     f"₹{n:,.0f}")
                st.metric("🎉 Wants (30%)",     f"₹{w:,.0f}")
                st.metric("💎 Savings (20%)",   f"₹{s:,.0f}")
                st.caption(f"Save ₹{s:,.0f}/month. In 10 years at 12%, that grows to ~₹{sip_future_value(s,12,10).get('future_value',0)/100000:.1f}L")
            else:
                st.error(result["error"])

    # ---- SAVINGS GOAL ----
    with calc_tab4:
        st.markdown("**Savings Goal Planner**")
        sg_target  = st.number_input("Target Amount (₹)", min_value=1000, value=500000, step=10000, key="sg_t")
        sg_current = st.number_input("Current Savings (₹)", min_value=0, value=0, step=1000, key="sg_c")
        sg_monthly = st.number_input("Monthly Savings (₹)", min_value=100, value=5000, step=500, key="sg_m")
        sg_return  = st.number_input("Expected Return (%/year)", min_value=0.0, max_value=20.0, value=7.0, step=0.5, key="sg_r")

        if st.button("Plan Goal", key="calc_sg", use_container_width=True):
            result = savings_goal(sg_target, sg_current, sg_monthly, sg_return)
            if "error" not in result:
                if result['months_to_goal'] == 0:
                    st.success("You have already reached your goal!")
                else:
                    st.metric("Time to Goal",
                              f"{result['months_to_goal']} months ({result['years_to_goal']} years)")
                    c1,c2 = st.columns(2)
                    c1.metric("Total Contributed", f"₹{result['total_contributed']/100000:.2f}L")
                    c2.metric("Returns Earned",    f"₹{result['total_returns']/100000:.2f}L")
            else:
                st.error(result["error"])

st.divider()
st.caption(
    "⚠️ All calculations use illustrative assumptions. "
    "This is educational information, not regulated financial or investment advice. "
    "Consult a SEBI-registered advisor for personalised guidance."
)

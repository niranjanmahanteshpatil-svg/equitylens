"""
dashboard/pages/3_AI_Chat.py — EquityLens AI Analyst Chat
==========================================================
Conversational interface powered by IBM Granite (when available)
with a rule-based fallback when Granite is not yet connected.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from core.granite import granite_available, ask_granite
from core.gemini import (
    gemini_available,
    ask_gemini_result,
    gemini_model_info,
)
from agents.personal_finance import respond as pf_respond, detect_intent
from agents.personal_finance import CONCEPTS

st.set_page_config(
    page_title="AI Chat · EquityLens",
    page_icon="🤖",
    layout="wide"
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    .granite-active {
        background: #dbeafe; border: 1px solid #93c5fd;
        border-radius: 6px; padding: 0.5rem 1rem;
        font-size: 0.85rem; color: #1e40af; margin-bottom: 1rem;
    }
    .granite-pending {
        background: #fef9c3; border: 1px solid #fde047;
        border-radius: 6px; padding: 0.5rem 1rem;
        font-size: 0.85rem; color: #713f12; margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

granite_on = granite_available()
gemini_on = gemini_available()
st.title("🤖 AI Analyst Chat")

provider_options = ["Auto"]
if granite_on:
    provider_options.append("IBM Granite")
if gemini_on:
    provider_options.append("Google Gemini")
provider_options.append("Rule-based fallback")

model_choice = st.sidebar.selectbox(
    "AI model",
    provider_options,
    index=0,
    help="Select a provider or use Auto routing.",
)

if granite_on:
    st.markdown(
        '<div class="granite-active">🔵 <strong>IBM Granite ready.</strong> '
        'Once WML is associated, all responses will use IBM Granite 3.3 8B Instruct.</div>',
        unsafe_allow_html=True
    )
else:
    st.markdown(
        '<div class="granite-pending">⚙️ <strong>IBM Granite: WML association pending.</strong> '
        'Responses use rule-based logic + the financial calculation engine. '
        'Full Granite NLP activates automatically once WML is associated.</div>',
        unsafe_allow_html=True
    )

st.markdown(
    "Ask me anything financial. I route your question to the right agent — "
    "equity research, personal finance, or financial education."
)
st.divider()

# ---------------------------------------------------------------------------
# CHAT HISTORY
# ---------------------------------------------------------------------------

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! I'm the EquityLens AI Analyst.\n\n"
                "I can help you with:\n\n"
                "**📊 Equity Research**\n"
                "- *'Analyse Apple'* or *'What is TSLA's P/E ratio?'*\n"
                "- *'Compare Microsoft and Google'*\n\n"
                "**💰 Personal Finance**\n"
                "- *'Calculate EMI for ₹10 lakh at 9% for 10 years'*\n"
                "- *'What will ₹3000/month SIP at 12% grow to in 15 years?'*\n"
                "- *'Help me budget on ₹50,000/month income'*\n\n"
                "**📚 Financial Education**\n"
                "- *'Explain diversification'*\n"
                "- *'What is a P/E ratio?'*\n"
                "- *'How does SIP work?'*\n\n"
                "What would you like to know?"
            )
        }
    ]

# ---------------------------------------------------------------------------
# ROUTE & RESPOND
# ---------------------------------------------------------------------------

def route_and_respond(message: str, choice: str):
    """Route the request and return text plus the provider/model actually used."""
    msg_lower = message.lower()
    pf_result = pf_respond(message)

    # Numerical results always come from the deterministic Python engine.
    if pf_result["calculator_used"]:
        calc_text = pf_result["response_text"]
        if choice == "Google Gemini" and gemini_on:
            prompt = (
                f"A user asked: {message}\n\n"
                f"This result came from a deterministic Python calculation:\n"
                f"{calc_text}\n\n"
                "Explain its real-life meaning in simple English without changing "
                "or inventing any numbers. Add one educational practical tip."
            )
            result = ask_gemini_result(prompt=prompt, max_tokens=300)
            if result["success"]:
                return (
                    calc_text + f"\n\n**Gemini explanation:** {result['text']}",
                    f"Google Gemini · {result['model_used']}",
                )
            return (
                calc_text
                + f"\n\n**Gemini unavailable:** {result['error']}",
                "Python calculation engine",
            )

        if choice in ("Auto", "IBM Granite") and granite_on:
            try:
                explanation_prompt = (
                    f"A user asked: {message}\n\n"
                    f"The deterministic result is:\n{calc_text}\n\n"
                    "Explain what this means in plain English without changing "
                    "or inventing the numbers."
                )
                addition = ask_granite(
                    explanation_prompt,
                    max_new_tokens=150,
                )
                return (
                    calc_text + f"\n\n**IBM Granite insight:** {addition}",
                    "IBM Granite",
                )
            except Exception as exc:
                return (
                    calc_text
                    + f"\n\n**IBM Granite unavailable:** {exc}",
                    "Python calculation engine",
                )

        return calc_text, "Python calculation engine"

    # Concept explanations can use the selected provider.
    if choice == "Google Gemini" and gemini_on:
        prompt = (
            "You are a friendly personal finance and financial education assistant "
            "for Indian users.\n\n"
            f"Answer clearly and accurately: {message}\n\n"
            "Use plain English. Do not invent values or provide regulated investment "
            "advice or guaranteed returns."
        )
        result = ask_gemini_result(prompt=prompt, max_tokens=400)
        if result["success"]:
            return (
                result["text"],
                f"Google Gemini · {result['model_used']}",
            )
        return (
            f"**Gemini unavailable:** {result['error']}",
            "No provider response",
        )

    if choice in ("Auto", "IBM Granite") and granite_on:
        try:
            prompt = (
                "You are a helpful financial education assistant. "
                f"Answer this clearly and accurately: {message}\n\n"
                "Do not give specific buy/sell advice. Keep the response under "
                "300 words. Use plain English."
            )
            return (
                ask_granite(prompt, max_new_tokens=400),
                "IBM Granite",
            )
        except Exception as exc:
            return (
                f"**IBM Granite unavailable:** {exc}",
                "No provider response",
            )

    intent = detect_intent(message)
    if intent != "unknown":
        fallback = pf_respond(message)
        return fallback["response_text"], "Personal Finance Agent"

    if choice == "Google Gemini" and gemini_on:
        return (
            "Gemini is available, but no provider response was returned.",
            "No provider response",
        )

    equity_keywords = [
        "analyse", "analyze", "analysis", "stock", "share", "company",
        "pe ratio", "p/e", "market cap", "earnings", "revenue", "profit",
        "balance sheet", "cash flow", "valuation", "equity", "nifty", "sensex",
        "nse", "bse", "reliance", "tcs", "infosys", "hdfc", "apple", "microsoft",
        "tesla", "google", "amazon",
    ]
    if any(keyword in msg_lower for keyword in equity_keywords):
        return (
            "For detailed company analysis, use the **📊 Equity Research** page "
            "or upload the annual report in **📄 Annual Report Analyzer**.",
            "EquityLens routing agent",
        )

    for topic in CONCEPTS:
        if topic.replace("_", " ") in msg_lower or topic in msg_lower:
            result = pf_respond(f"explain {topic}")
            return result["response_text"], "Personal Finance Agent"

    return (
        "I can help with EMI and SIP calculations, budgets, savings goals, "
        "financial concepts, and links to the Equity Research pipeline.",
        "EquityLens routing agent",
    )


# ---------------------------------------------------------------------------
# DISPLAY CHAT HISTORY
# ---------------------------------------------------------------------------

for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("model_used"):
            st.caption(f"Answered by: {msg['model_used']}")

# ---------------------------------------------------------------------------
# SUGGESTED QUESTIONS
# ---------------------------------------------------------------------------

with st.expander("💡 Try these questions"):
    suggestions = [
        "What is SIP?",
        "Explain diversification",
        "Calculate EMI for 10 lakh at 9% for 10 years",
        "What will 5000 SIP at 12% for 15 years grow to?",
        "Explain the difference between PPF and NPS",
        "What is a P/E ratio?",
        "Help me budget on 50000 monthly income",
        "What is compound interest?",
    ]
    cols = st.columns(2)
    for idx, s in enumerate(suggestions):
        with cols[idx % 2]:
            if st.button(s, key=f"chat_sugg_{idx}", use_container_width=True):
                st.session_state._chat_pending = s

# ---------------------------------------------------------------------------
# INPUT
# ---------------------------------------------------------------------------

user_input = st.chat_input("Ask anything financial...")
pending = st.session_state.pop("_chat_pending", None)
if pending:
    user_input = pending

if user_input:
    st.session_state.chat_messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response, model_used = route_and_respond(user_input, model_choice)
        st.markdown(response)
        st.caption(f"Answered by: {model_used}")

    st.session_state.chat_messages.append({
        "role": "assistant",
        "content": response,
        "model_used": model_used,
    })

# Clear chat
if len(st.session_state.chat_messages) > 1:
    if st.button("🗑️ Clear conversation"):
        st.session_state.chat_messages = [st.session_state.chat_messages[0]]
        st.rerun()

st.divider()
st.caption(
    "⚠️ This AI assistant provides educational financial information only. "
    "It does not constitute regulated investment advice. "
    "Consult a SEBI-registered investment advisor for personalised guidance."
)

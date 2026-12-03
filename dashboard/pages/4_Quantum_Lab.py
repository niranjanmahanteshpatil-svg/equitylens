"""
dashboard/pages/4_Quantum_Lab.py — EquityLens Quantum Lab
==========================================================
Experimental quantum portfolio optimization using QAOA.
Runs entirely on local CPU simulation — no IBM Quantum account required.

5 tabs:
  🧪 Optimizer     — configure assets and run optimization
  ⚖️  Comparison    — quantum vs classical side-by-side
  📊 Probability   — QAOA measurement probability histogram
  🖥️  Backend Info  — IBM Quantum backend status (if credentials set)
  📚 Concepts      — educational explainer
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import time

from quantum.portfolio_qubo import Asset, PortfolioSpec, build_qubo
from quantum.classical_optimizer import brute_force_binary, markowitz_optimize
from quantum.qaoa_optimizer import qaoa_optimize, get_probability_distribution
from quantum.comparison import run_comparison
from core.quantum_service import quantum_available, list_backends

st.set_page_config(
    page_title="Quantum Lab · EquityLens",
    page_icon="⚛️",
    layout="wide",
)

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }

    /* Quantum accent: teal instead of blue */
    .q-badge {
        display: inline-block;
        background: #0d9488;
        color: #f0fdfa;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 20px;
        margin-left: 8px;
        vertical-align: middle;
        letter-spacing: 0.03em;
    }
    .q-warn {
        background: #f59e0b;
        color: #1c1917;
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 20px;
        margin-left: 8px;
        vertical-align: middle;
    }
    .disclaimer-box {
        background: #1e293b;
        border-left: 3px solid #f59e0b;
        border-radius: 6px;
        padding: 0.75rem 1rem;
        font-size: 0.82rem;
        color: #cbd5e1;
        margin-bottom: 1rem;
    }
    .result-card {
        background: #0f172a;
        border: 1px solid #1e3a5f;
        border-radius: 10px;
        padding: 1.2rem;
        margin-bottom: 0.5rem;
    }
    .metric-label {
        font-size: 0.75rem;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .metric-value {
        font-size: 1.4rem;
        font-weight: 700;
        color: #e2e8f0;
        line-height: 1.2;
    }
    .metric-sub {
        font-size: 0.78rem;
        color: #94a3b8;
    }
    .agree-banner {
        background: #064e3b;
        border: 1px solid #059669;
        border-radius: 8px;
        padding: 0.6rem 1rem;
        color: #6ee7b7;
        font-size: 0.85rem;
    }
    .disagree-banner {
        background: #422006;
        border: 1px solid #d97706;
        border-radius: 8px;
        padding: 0.6rem 1rem;
        color: #fcd34d;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------

ibm_q_on = quantum_available()
badge_html = (
    '<span class="q-badge">IBM Quantum ✓</span>' if ibm_q_on
    else '<span class="q-warn">IBM Quantum: local simulation mode</span>'
)
st.markdown(f"# ⚛️ Quantum Lab {badge_html}", unsafe_allow_html=True)
st.markdown(
    "**Experimental quantum portfolio optimization** using QAOA and classical Markowitz.  \n"
    "Educational research feature — does not constitute investment advice."
)
st.markdown(
    '<div class="disclaimer-box">'
    '⚠️ <strong>Simulation disclaimer:</strong> All results on this page are produced by a '
    'local classical simulation of a quantum circuit running on your CPU. '
    'No real quantum hardware is used unless you explicitly configure IBM Quantum credentials '
    'and confirm a hardware job. Simulated results demonstrate the algorithm structure '
    'but do not involve quantum noise or actual qubit operations.'
    '</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# DEFAULT ASSETS
# ---------------------------------------------------------------------------

DEFAULT_ASSETS = [
    {"symbol": "Asset A", "return_pct": 12.0, "vol_pct": 15.0},
    {"symbol": "Asset B", "return_pct": 8.0,  "vol_pct": 8.0},
    {"symbol": "Asset C", "return_pct": 18.0, "vol_pct": 25.0},
    {"symbol": "Asset D", "return_pct": 6.0,  "vol_pct": 5.0},
]

# ---------------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🧪 Optimizer",
    "⚖️ Quantum vs Classical",
    "📊 Probability Chart",
    "🖥️ Backend Info",
    "📚 Concepts",
])


# ============================================================================
# TAB 1 — OPTIMIZER
# ============================================================================

with tab1:
    st.markdown("### Configure Your Portfolio Problem")
    st.markdown(
        "Define up to 6 hypothetical assets. The optimizer will find the best "
        "binary selection (each asset: **in or out**) given your risk appetite."
    )

    # --- Asset input table ---
    st.markdown("**Asset Parameters** (hypothetical — not real market data)")

    num_assets = st.slider("Number of assets", min_value=2, max_value=6, value=4, key="n_assets")

    asset_data = []
    cols = st.columns([2, 2, 2])
    cols[0].markdown("**Symbol**")
    cols[1].markdown("**Expected Return (%/yr)**")
    cols[2].markdown("**Volatility (%/yr)**")

    for i in range(num_assets):
        default = DEFAULT_ASSETS[i] if i < len(DEFAULT_ASSETS) else {
            "symbol": f"Asset {chr(65+i)}",
            "return_pct": 10.0,
            "vol_pct": 12.0,
        }
        c1, c2, c3 = st.columns([2, 2, 2])
        sym = c1.text_input("", value=default["symbol"], key=f"sym_{i}", label_visibility="collapsed")
        ret = c2.number_input("", min_value=0.1, max_value=50.0, value=default["return_pct"],
                              step=0.5, key=f"ret_{i}", label_visibility="collapsed")
        vol = c3.number_input("", min_value=0.1, max_value=80.0, value=default["vol_pct"],
                              step=0.5, key=f"vol_{i}", label_visibility="collapsed")
        asset_data.append({"symbol": sym, "return_pct": ret, "vol_pct": vol})

    st.divider()

    # --- Optimization parameters ---
    param_col1, param_col2, param_col3 = st.columns(3)
    with param_col1:
        risk_appetite = st.slider(
            "Risk Appetite (λ)",
            min_value=0.0, max_value=1.0, value=0.5, step=0.05,
            help="0 = minimise risk only  |  1 = maximise return only",
        )
    with param_col2:
        max_assets = st.slider(
            "Maximum assets to select",
            min_value=1, max_value=num_assets, value=min(2, num_assets),
        )
    with param_col3:
        shots = st.selectbox("QAOA shots", [512, 1024, 2048, 4096], index=1,
                             help="More shots = better statistics but slower")

    run_col, _ = st.columns([1, 3])
    run_btn = run_col.button("⚛️ Run Quantum Optimization", type="primary", use_container_width=True)

    if run_btn:
        # Build spec
        assets = [
            Asset(
                symbol=d["symbol"],
                expected_return=d["return_pct"] / 100,
                volatility=d["vol_pct"] / 100,
            )
            for d in asset_data
        ]
        spec = PortfolioSpec(assets=assets, risk_appetite=risk_appetite, max_assets=max_assets)

        # Store spec in session for other tabs
        st.session_state["last_spec"] = spec
        st.session_state["last_asset_data"] = asset_data

        with st.spinner("⚛️ Running QAOA on local statevector simulator…"):
            result = run_comparison(spec, qaoa_shots=shots)
        st.session_state["last_result"] = result

    # --- Display results ---
    if "last_result" in st.session_state:
        result = st.session_state["last_result"]
        qaoa = result["qaoa"]
        classical = result["classical_binary"]

        st.divider()
        st.markdown("### Results")

        # Summary banner
        if result["agreement"]:
            st.markdown(
                f'<div class="agree-banner">✅ {result["summary"]}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="disagree-banner">⚠️ {result["summary"]}</div>',
                unsafe_allow_html=True,
            )
        st.write("")

        # Metric cards
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            if qaoa and qaoa.get("feasible"):
                selected_names = ", ".join(a.symbol for a in qaoa["selected_assets"])
                st.markdown(
                    '<div class="result-card">'
                    '<div class="metric-label">QAOA Selected Assets</div>'
                    f'<div class="metric-value">{selected_names}</div>'
                    '<div class="metric-sub">Quantum-inspired selection</div>'
                    '</div>', unsafe_allow_html=True,
                )
        with m2:
            if qaoa and qaoa.get("expected_return") is not None:
                st.markdown(
                    '<div class="result-card">'
                    '<div class="metric-label">Expected Return</div>'
                    f'<div class="metric-value">{qaoa["expected_return"]}%</div>'
                    '<div class="metric-sub">Annualised (hypothetical)</div>'
                    '</div>', unsafe_allow_html=True,
                )
        with m3:
            if qaoa and qaoa.get("portfolio_risk") is not None:
                st.markdown(
                    '<div class="result-card">'
                    '<div class="metric-label">Portfolio Volatility</div>'
                    f'<div class="metric-value">{qaoa["portfolio_risk"]}%</div>'
                    '<div class="metric-sub">Annualised standard deviation</div>'
                    '</div>', unsafe_allow_html=True,
                )
        with m4:
            if qaoa:
                st.markdown(
                    '<div class="result-card">'
                    '<div class="metric-label">QAOA Execution Time</div>'
                    f'<div class="metric-value">{qaoa["execution_time_ms"]:.0f} ms</div>'
                    f'<div class="metric-sub">{qaoa.get("n_qubits", "?")} qubits · '
                    f'p={qaoa.get("circuit_depth", 1)} · {qaoa.get("shots", shots)} shots</div>'
                    '</div>', unsafe_allow_html=True,
                )

        # Disclaimer
        if qaoa:
            st.markdown(
                f'<div class="disclaimer-box">{qaoa.get("disclaimer", "")}</div>',
                unsafe_allow_html=True,
            )


# ============================================================================
# TAB 2 — QUANTUM VS CLASSICAL COMPARISON
# ============================================================================

with tab2:
    st.markdown("### Quantum vs Classical Comparison")

    if "last_result" not in st.session_state:
        st.info("Run the optimizer in the **🧪 Optimizer** tab first.")
    else:
        result = st.session_state["last_result"]
        qaoa = result["qaoa"]
        classical = result["classical_binary"]
        markowitz = result["classical_markowitz"]

        # Side-by-side comparison table
        rows = []

        rows.append({
            "Method": "Classical Brute-Force",
            "Type": "Classical (exact binary)",
            "Selected Assets": ", ".join(a.symbol for a in classical["selected_assets"]) if classical["feasible"] else "—",
            "Exp. Return (%)": classical.get("expected_return", "—"),
            "Volatility (%)":  classical.get("portfolio_risk", "—"),
            "Time (ms)":       classical.get("execution_time_ms", "—"),
            "Feasible":        "✅" if classical["feasible"] else "❌",
        })

        rows.append({
            "Method": "Markowitz Optimizer",
            "Type": "Classical (continuous weights)",
            "Selected Assets": ", ".join(
                f'{a["symbol"]} {a["weight_pct"]}%' for a in markowitz.get("allocations", [])
                if a["weight_pct"] > 1
            ),
            "Exp. Return (%)": markowitz.get("expected_return", "—"),
            "Volatility (%)":  markowitz.get("portfolio_risk", "—"),
            "Time (ms)":       markowitz.get("execution_time_ms", "—"),
            "Feasible":        "✅" if markowitz.get("feasible") else "❌",
        })

        if qaoa:
            rows.append({
                "Method": "QAOA",
                "Type": qaoa.get("backend", "Local Simulation"),
                "Selected Assets": ", ".join(a.symbol for a in qaoa["selected_assets"]) if qaoa["feasible"] else "—",
                "Exp. Return (%)": qaoa.get("expected_return", "—"),
                "Volatility (%)":  qaoa.get("portfolio_risk", "—"),
                "Time (ms)":       qaoa.get("execution_time_ms", "—"),
                "Feasible":        "✅" if qaoa["feasible"] else "❌",
            })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.divider()

        # Bar chart: Return vs Risk
        st.markdown("#### Return vs Risk — All Methods")
        chart_rows = [r for r in rows if r["Feasible"] == "✅"]
        if chart_rows:
            fig = go.Figure()
            colors = ["#3b82f6", "#10b981", "#a855f7"]
            for idx, row in enumerate(chart_rows):
                try:
                    ret_val = float(row["Exp. Return (%)"])
                    risk_val = float(row["Volatility (%)"])
                except (ValueError, TypeError):
                    continue
                fig.add_trace(go.Scatter(
                    x=[risk_val], y=[ret_val],
                    mode="markers+text",
                    name=row["Method"],
                    text=[row["Method"]],
                    textposition="top center",
                    marker=dict(size=18, color=colors[idx % len(colors)]),
                ))
            fig.update_layout(
                xaxis_title="Volatility (Risk) %",
                yaxis_title="Expected Return %",
                plot_bgcolor="#0f172a",
                paper_bgcolor="#0f172a",
                font=dict(color="#e2e8f0"),
                xaxis=dict(gridcolor="#1e293b"),
                yaxis=dict(gridcolor="#1e293b"),
                height=380,
                legend=dict(bgcolor="#1e293b"),
            )
            st.plotly_chart(fig, use_container_width=True)

        # Markowitz allocation pie
        if markowitz.get("allocations"):
            st.markdown("#### Markowitz Continuous Allocation")
            alloc = [a for a in markowitz["allocations"] if a["weight_pct"] > 0.5]
            if alloc:
                fig2 = px.pie(
                    values=[a["weight_pct"] for a in alloc],
                    names=[a["symbol"] for a in alloc],
                    color_discrete_sequence=px.colors.sequential.Teal,
                )
                fig2.update_layout(
                    paper_bgcolor="#0f172a",
                    font=dict(color="#e2e8f0"),
                    height=300,
                )
                st.plotly_chart(fig2, use_container_width=True)


# ============================================================================
# TAB 3 — PROBABILITY DISTRIBUTION CHART
# ============================================================================

with tab3:
    st.markdown("### QAOA Measurement Probability Distribution")
    st.markdown(
        "This chart shows how likely each portfolio combination (bit string) is to "
        "appear when the QAOA circuit is measured. The optimal portfolio should have "
        "the highest probability — the quantum algorithm 'amplifies' good solutions."
    )

    if "last_spec" not in st.session_state:
        st.info("Run the optimizer in the **🧪 Optimizer** tab first.")
    else:
        spec = st.session_state["last_spec"]
        with st.spinner("Sampling probability distribution…"):
            Q = build_qubo(spec)
            # Use stored QAOA angles if available, otherwise defaults
            result = st.session_state.get("last_result", {})
            qaoa = result.get("qaoa", {})
            g = qaoa.get("gamma_opt", 0.5) if qaoa else 0.5
            b = qaoa.get("beta_opt", 0.5) if qaoa else 0.5
            probs = get_probability_distribution(Q, gamma=g, beta=b, shots=4096)

        # Build labels: show asset symbols for each bit string
        assets = spec.assets
        n = spec.n()

        def bitstring_label(bs: str) -> str:
            bits = [int(c) for c in reversed(bs)]
            selected = [assets[i].symbol for i in range(n) if i < len(bits) and bits[i] == 1]
            return f"{bs}\n[{', '.join(selected) if selected else 'empty'}]"

        labels = [bitstring_label(bs) for bs in probs.keys()]
        values = list(probs.values())

        # Colour: highlight the QAOA-selected portfolio
        qaoa_bv = qaoa.get("binary_vector", []) if qaoa else []
        optimal_bs = "".join(str(b) for b in reversed(qaoa_bv)) if qaoa_bv else ""
        bar_colors = [
            "#0d9488" if bs == optimal_bs else "#1e3a5f"
            for bs in probs.keys()
        ]

        fig = go.Figure(go.Bar(
            x=labels[:16],           # show top 16 for readability
            y=values[:16],
            marker_color=bar_colors[:16],
            text=[f"{v:.2%}" for v in values[:16]],
            textposition="outside",
        ))
        fig.update_layout(
            xaxis_title="Portfolio bit string [assets selected]",
            yaxis_title="Measurement probability",
            plot_bgcolor="#0f172a",
            paper_bgcolor="#0f172a",
            font=dict(color="#e2e8f0", size=10),
            xaxis=dict(gridcolor="#1e293b", tickangle=-45),
            yaxis=dict(gridcolor="#1e293b"),
            height=460,
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            "🟢 Teal bar = QAOA-selected portfolio.  "
            "Higher bar = measured more often.  "
            "In a perfect quantum optimizer, the optimal solution would dominate."
        )


# ============================================================================
# TAB 4 — BACKEND INFO
# ============================================================================

with tab4:
    st.markdown("### IBM Quantum Backend Status")

    if not ibm_q_on:
        st.markdown("""
**IBM Quantum credentials not configured.**

To connect to IBM Quantum hardware:

1. Create a free account at [quantum.ibm.com](https://quantum.ibm.com)
2. Copy your API token from your account profile
3. Add these two lines to your `.env` file:
   ```
   IBM_QUANTUM_TOKEN=your_token_here
   IBM_QUANTUM_INSTANCE=ibm-q/open/main
   ```
4. Restart the Streamlit app

**Without these credentials**, all Quantum Lab features work using local CPU simulation.
The local simulator is completely free and does not require any account.
        """)

        # Still show what backends would look like
        st.markdown("#### What you would see (example layout):")
        example_data = [
            {"Backend": "ibm_brisbane", "Qubits": 127, "Status": "online",
             "Queue": 15, "Simulator": False},
            {"Backend": "ibm_torino", "Qubits": 133, "Status": "online",
             "Queue": 8, "Simulator": False},
            {"Backend": "ibm_q_qasm_simulator", "Qubits": 32, "Status": "online",
             "Queue": 0, "Simulator": True},
        ]
        st.dataframe(pd.DataFrame(example_data), use_container_width=True, hide_index=True)
        st.caption("Example data only — connect IBM Quantum to see live backend status.")

    else:
        with st.spinner("Fetching backend list from IBM Quantum…"):
            backends = list_backends()

        if not backends:
            st.warning("Connected but no backends returned — check your instance identifier.")
        else:
            df = pd.DataFrame(backends)
            df.columns = [c.replace("_", " ").title() for c in df.columns]
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.caption(f"Retrieved {len(backends)} backends. Refresh page to update status.")

        st.divider()
        st.markdown(
            "**⚠️ QPU Usage Notice**  \n"
            "IBM Quantum free tier provides **10 minutes of QPU time per month**.  \n"
            "All optimizations on this page use **local simulation** unless you explicitly "
            "configure a hardware job. Queue wait times on free backends can range from "
            "minutes to several hours."
        )


# ============================================================================
# TAB 5 — CONCEPTS
# ============================================================================

with tab5:
    st.markdown("### Quantum Computing in Finance — Concepts")

    with st.expander("⚛️ What is a Qubit?", expanded=True):
        st.markdown("""
A **bit** in a classical computer can be exactly **0** or **1**.

A **qubit** in a quantum computer can be 0, 1, or — through **superposition** — 
*both at the same time* until it is measured.

> 🎯 Analogy: A classical bit is a coin lying flat (heads=1, tails=0). 
> A qubit is a **spinning coin** — it is "both" until it lands.

When you measure a qubit, it collapses to 0 or 1. The quantum algorithm is 
designed so that *good answers collapse more often than bad ones*.
        """)

    with st.expander("📐 What is QUBO?"):
        st.markdown(r"""
**QUBO (Quadratic Unconstrained Binary Optimization)** is how we express 
a portfolio problem in a form a quantum computer understands.

The goal: find a binary vector **x** (each asset: 0=exclude, 1=include) 
that **minimizes** the objective:

$$\text{minimize} \quad \mathbf{x}^T Q \mathbf{x}$$

The matrix **Q** encodes:
- **Diagonal**: single-asset return and risk terms
- **Off-diagonal**: correlation between asset pairs
- **Penalty rows**: enforce the "max K assets" constraint

The quantum computer searches all 2ⁿ possible binary combinations simultaneously 
using superposition, and amplifies the combinations with the lowest objective value.
        """)

    with st.expander("🔄 What is QAOA?"):
        st.markdown("""
**QAOA (Quantum Approximate Optimization Algorithm)** was introduced in 2014.

It is a **hybrid quantum-classical** algorithm:

1. **Quantum circuit** — encodes the QUBO problem as quantum gates
2. **Classical optimizer** — tunes the circuit parameters (γ, β)
3. **Measurement** — the most-measured state is the proposed solution

The word *approximate* means QAOA gives a good-but-not-always-perfect answer. 
Deeper circuits (more layers, higher "p") give better approximations but need 
more qubits and are harder to run on real hardware.

> 🎓 For this educational tool we use **p=1** (one layer) which keeps the 
> circuit short enough to run in seconds on a laptop simulator.
        """)

    with st.expander("⚖️ Quantum vs Classical: Honest Comparison"):
        st.markdown("""
| | Classical (Brute Force) | QAOA (Quantum) |
|---|---|---|
| **Finds exact answer?** | ✅ Yes (tries all 2ⁿ) | ❌ Approximate |
| **Fast for small n?** | ✅ Yes | ⚠️ Slower for n<20 |
| **Scalable to large n?** | ❌ Exponential blowup | 🔬 Research ongoing |
| **Hardware needed?** | CPU only | Quantum processor |
| **Currently available?** | Always | IBM Quantum (free tier) |

**Honest statement on quantum advantage:**  
For portfolio sizes useful in practice (n > 50 assets), classical computers 
already use sophisticated heuristics that QAOA cannot currently beat.  
Quantum advantage for portfolio optimization is an **active research area**, 
not a solved problem. This tool demonstrates the *algorithm structure*, 
not a production-grade advantage.
        """)

    with st.expander("🔬 How to get IBM Quantum access"):
        st.markdown("""
**IBM Quantum free tier** is available to anyone:

1. Go to [quantum.ibm.com](https://quantum.ibm.com) and create a free account
2. Copy your **API Token** from your account page
3. Add to your `.env` file:
   ```
   IBM_QUANTUM_TOKEN=paste_your_token_here
   IBM_QUANTUM_INSTANCE=ibm-q/open/main
   ```
4. Restart the app — the Backend Info tab will show live QPU status

**Free tier limits:**
- 10 minutes of QPU time per month
- Access to small public backends (127+ qubits)
- No charge for simulator usage
- Queue wait times vary (minutes to hours)

> ⚠️ This EquityLens tool will **always ask for your explicit confirmation** 
> before submitting anything to real hardware.
        """)

# ---------------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------------

st.divider()
st.caption(
    "⚛️ EquityLens Quantum Lab · Experimental Research Feature · "
    "Qiskit 2.6.2 · qiskit-ibm-runtime 0.52.1 · Local CPU Simulation  \n"
    "⚠️ This module provides educational demonstrations only. "
    "It does not constitute investment advice. "
    "Hypothetical datasets are used throughout — not real market data."
)

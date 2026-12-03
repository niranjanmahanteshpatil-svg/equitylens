# EquityLens — Competition Demo Script
# IBM University Engagement PS-4: Sequential Task Agent – Investment Analyst
# ==========================================================================
#
# PURPOSE
# -------
# This is your rehearsed walkthrough for the competition judges.
# A strong demo is 3–4 minutes long, confident, and covers:
#   1. The problem you're solving (30 seconds)
#   2. The technical architecture (45 seconds)
#   3. Live demonstration — Equity Research (90 seconds)
#   4. Quantum Lab highlight (45 seconds)
#   5. Close — IBM technology summary (15 seconds)
#
# BEFORE YOU START
# ----------------
# - App running at http://localhost:8501
# - Browser open on the HOME PAGE
# - Have these symbols ready: AAPL  and  RELIANCE.NS
# - Zoom browser to 90% so the full layout is visible
# - Close all other browser tabs



# ===========================================================================
# SECTION 1 — OPENING (30 seconds)
# ===========================================================================

"""
"Today's students face a real problem.

Financial information is everywhere — but it's fragmented, often misleading,
and driven by social media hype rather than evidence.

EquityLens solves this. It's an explainable sequential AI investment analyst
that transforms raw financial data into structured, validated research —
powered by IBM Bob, IBM Granite, and IBM Quantum."
"""

# SHOW: Home page with all 4 feature cards visible
# POINT TO: The 4 cards — Equity Research, Personal Finance, AI Chat, Quantum Lab
# SAY: "Four capabilities in one platform."



# ===========================================================================
# SECTION 2 — ARCHITECTURE (45 seconds)
# ===========================================================================

"""
"The core of EquityLens is a genuine sequential task agent.

Not a chatbot. Not a form with labels. A real pipeline where each stage
depends on the previous stage's output — and where bad data stops the
pipeline before it can produce a misleading result.

Seven stages: Data Acquisition → Validation → Financial Analysis →
Competitor Benchmarking → Sentiment → Risk Analysis → Report.

The validation gate is the key insight: if critical data is missing or
unreliable, the pipeline halts and tells the user exactly why —
rather than silently producing garbage output."
"""

# SHOW: Scroll down to show the Quick Start table
# POINT TO: The 4-row navigation table
# SAY: "Let me show you this live."



# ===========================================================================
# SECTION 3 — LIVE DEMO: EQUITY RESEARCH (90 seconds)
# ===========================================================================

# --- Step 3A: Navigate ---
# Click "📊 Equity Research" in sidebar

"""
"I'll analyse Apple — ticker AAPL."
"""

# TYPE: AAPL in the symbol field
# LEAVE: other settings as default
# CLICK: ▶ Run Analysis button

# --- Step 3B: Pipeline progress ---
"""
"Watch the pipeline execute — each stage fires in sequence.
Stage 1 fetches live data from Yahoo Finance.
Stage 2 validates it — you can see the PASS / WARN / FAIL status per field.
Stage 3 calculates 12 financial ratios using pure Python — no AI generating numbers.
Stages 4 through 7 run automatically."
"""

# POINT TO: The progress indicators as they appear
# WAIT: for all 7 stages to complete (typically 15–30 seconds)

# --- Step 3C: Results ---
# Click the "📊 Financials" tab

"""
"Every ratio is calculated deterministically in Python.
P/E ratio, Return on Equity, Debt-to-Equity — all computed, not invented.
IBM Granite interprets what these numbers mean in plain English —
but it never generates the numbers themselves.
That separation between calculation and interpretation is a key design principle."
"""

# Click the "🏆 Benchmark" tab

"""
"The Competitor Benchmarking agent automatically identified Microsoft and Google
as Apple's comparable peers and ran the same analysis on each."
"""

# Click the "📰 Sentiment" tab

"""
"News sentiment from recent Yahoo Finance headlines —
classified and summarised, not fabricated."
"""

# --- Step 3D: Optional — Indian market ---
# (Only if time permits — adds 20 seconds)
"""
"EquityLens also supports Indian market symbols.
RELIANCE.NS gives you live Reliance Industries data from NSE —
the same 7-stage pipeline, the same validation gate."
"""



# ===========================================================================
# SECTION 4 — QUANTUM LAB (45 seconds)
# ===========================================================================

# Click "⚛️ Quantum Lab" in sidebar

"""
"EquityLens also includes an experimental Quantum Lab.

This demonstrates how quantum computing can be applied to portfolio
optimization — a leading use case for near-term quantum hardware.

I've defined four hypothetical assets with different risk-return profiles.
I'll set risk appetite to 0.5 — balanced — and select a maximum of 2 assets."
"""

# CLICK: ⚛️ Run Quantum Optimization
# WAIT: 10–15 seconds for QAOA to run

"""
"The QAOA quantum circuit runs on a local statevector simulator —
4 qubits, one layer of quantum gates, 1024 measurement shots.

Notice the green banner: classical and quantum optimizers agree.
Both independently selected Asset A and Asset B — 10% expected return,
8.5% volatility — the best risk-adjusted portfolio for these inputs."
"""

# Click "⚖️ Quantum vs Classical" tab

"""
"Here's the side-by-side comparison.
Classical brute-force, Markowitz continuous optimizer, and QAOA —
all three ran, all three agree.

This is an educational demonstration, and I'm honest about that.
Quantum advantage over classical methods at this portfolio size
is an open research question — not a solved one.
The value here is demonstrating the algorithm architecture
and showing how quantum computing integrates into a financial platform."
"""



# ===========================================================================
# SECTION 5 — CLOSE (15 seconds)
# ===========================================================================

"""
"EquityLens uses three IBM technologies:

IBM Bob — the development environment used to build every line of this application.
IBM Granite — NLP interpretation of financial data via watsonx.ai REST API.
IBM Quantum — experimental QAOA portfolio optimization via Qiskit and qiskit-ibm-runtime.

116 unit tests. 7-stage sequential pipeline. 4 integrated modules.
Built from scratch using IBM Bob."
"""

# SHOW: Home page IBM Technology Status section at the bottom
# END demo.



# ===========================================================================
# JUDGE QUESTIONS — PREPARED ANSWERS
# ===========================================================================

JUDGE_QUESTIONS = {

    "Is this a real sequential agent or just a chatbot with stages?": """
Each agent in EquityLens receives a structured input dataclass, processes it,
and returns a structured output dataclass. The Orchestrator enforces execution order —
agent N cannot start until agent N-1 returns a result.
The Validation Agent can halt the pipeline entirely if data quality fails.
You can see this live in the execution log tab — each stage has a timestamp,
input summary, output summary, and status.
""",

    "How do you prevent IBM Granite from making up financial numbers?": """
Granite never sees raw numbers before Python calculates them.
The Financial Analysis Agent runs all 12 ratios using deterministic Python functions
in financial_engine/ratios.py. Only after Python produces a number does Granite
receive it — to explain what it means in plain English.
This is enforced by the data contracts: Granite receives a dict of validated results,
not raw financial statements.
""",

    "What happens if a company has missing or bad data?": """
The Data Validation Agent assigns one of three statuses to each field:
PASS, WARN, or CRITICAL_FAIL.
If any critical field — revenue, net income, total assets, or total equity —
is missing, the pipeline sets status to CRITICAL_FAIL and halts.
The user sees exactly which fields failed and why.
I tested this with the symbol XXXFAKE999 — it fails at Stage 1 cleanly
with a clear error message rather than producing misleading output.
""",

    "Does the Quantum Lab use real quantum hardware?": """
No — by default it uses Qiskit's local statevector simulator running on the CPU.
This is free, instant, and completely accurate for demonstrating the algorithm.
The integration with IBM Quantum hardware is built in core/quantum_service.py —
it uses QiskitRuntimeService with qiskit-ibm-runtime 0.52.1.
Real hardware submission is gated behind an explicit confirmation flag
so we never accidentally consume the free 10-minute QPU allocation.
Every result carries a clear simulation disclaimer.
""",

    "Why QAOA for portfolio optimization?": """
Portfolio selection is a combinatorial optimization problem:
given N assets, find the best binary combination — each asset in or out.
With N assets there are 2^N possible combinations.
QAOA is designed exactly for this class of problem — it encodes the objective
as a QUBO matrix and uses quantum superposition to explore many combinations simultaneously.
For this educational demo I use N=4 (16 combinations), which is trivially classical —
the interesting research question is whether QAOA can outperform classical heuristics
at N=50 or N=100, which is an open problem in quantum finance research.
""",

    "What is the social motivation for this project?": """
Students and young professionals face career uncertainty and financial pressure.
At the same time, financial information is fragmented — driven by social media hype,
FOMO and anecdotal advice rather than structured analysis.
EquityLens makes institutional-quality financial research accessible to anyone
with a stock symbol and a browser.
The personal finance module addresses a specific gap: students who need to understand
SIP, EMI, PPF and budgeting in an Indian context — with a conversational interface
rather than a spreadsheet.
""",

    "What would you build next?": """
Three things:
First, activate IBM Granite fully once the Watson Machine Learning service association
is complete — that unlocks richer NLP for sentiment and report generation.
Second, add multi-year trend analysis — currently we use the most recent fiscal year.
Third, extend the Quantum Lab to p=2 or p=3 QAOA layers and run on real IBM QPU hardware
to produce a statistically meaningful classical vs quantum comparison.
""",
}



# ===========================================================================
# DEMO CHECKLIST — Run through before competition day
# ===========================================================================

CHECKLIST = [
    "[ ] App running: http://localhost:8501",
    "[ ] Home page loads with all 4 cards visible",
    "[ ] AAPL analysis completes all 7 stages",
    "[ ] Financials tab shows ratio values (not all None)",
    "[ ] Benchmark tab shows competitor data",
    "[ ] Sentiment tab shows headlines",
    "[ ] XXXFAKE999 shows CRITICAL_FAIL, does not crash",
    "[ ] RELIANCE.NS completes successfully",
    "[ ] Personal Finance: EMI for 10 lakh at 9% for 10 years calculates correctly",
    "[ ] Quantum Lab: default 4 assets, Run → green agreement banner",
    "[ ] Quantum vs Classical tab shows comparison table and scatter chart",
    "[ ] Probability Chart tab renders histogram",
    "[ ] AI Chat: 'What is SIP?' returns a sensible explanation",
    "[ ] All 116 tests pass: pytest tests/test_ratios.py tests/test_personal_finance.py tests/test_quantum.py -q",
]

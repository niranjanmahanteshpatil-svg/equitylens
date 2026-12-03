# EquityLens

**Explainable Sequential AI Investment Research Analyst & Personal Finance Assistant**

IBM University Engagement — Problem Statement No. 4: Sequential Task Agent – Investment Analyst

Built with **IBM Bob** · **IBM Granite** · **IBM Quantum** · **Python** · **Streamlit**

---

## What is EquityLens?

EquityLens transforms fragmented financial information into structured, validated and explainable investment research — and provides conversational personal finance guidance for students and young professionals navigating financial decisions.

### Four core capabilities

| Capability | Description |
|---|---|
| **Equity Research** | 7-stage sequential AI pipeline that analyses any publicly listed company |
| **Personal Finance Assistant** | Conversational calculator and education agent with India-aware context |
| **AI Analyst Chat** | Conversational interface that routes queries to the right agent automatically |
| **Quantum Lab** | Experimental QAOA quantum portfolio optimization vs classical Markowitz baseline |

---

## Sequential Pipeline Architecture

EquityLens is built as a genuine sequential task agent — each stage only starts after the previous stage completes and passes its quality gate. This is not a chatbot with labels; it is a structured pipeline with enforced execution order.

```
User Request
     ↓
[1] Data Acquisition Agent      ← Fetches live data from Yahoo Finance
     ↓
[2] Data Validation Agent       ← 3-tier quality gate (PASS / WARN / CRITICAL_FAIL)
     ↓ (halts here if CRITICAL_FAIL)
[3] Financial Analysis Agent    ← Calculates 12 financial ratios using Python
     ↓
[4] Competitor Benchmarking     ← Compares against peer companies
     ↓
[5] Market Sentiment Agent      ← Analyses news headlines
     ↓
[6] Risk & Trend Analysis       ← Identifies risk factors and trends
     ↓
[7] Investment Report Agent     ← Assembles the final structured report
     ↓
Dashboard Display
```

Every stage logs timestamped entries to the execution log, visible in the dashboard.

### Quantum Lab Pipeline (Standalone Experimental Module)

```
User configures assets + risk appetite
     ↓
[Q1] QUBO Encoder               ← Portfolio problem → binary optimization matrix
     ↓
[Q2] Classical Brute-Force      ← Exact solution (tries all 2ⁿ combinations)
     ↓
[Q3] Markowitz Optimizer        ← Classical continuous weights via SciPy SLSQP
     ↓
[Q4] QAOA Optimizer             ← Quantum circuit on local CPU simulator
     │   ├─ Build quantum circuit (Hadamard + cost + mixer layers)
     │   ├─ Tune angles γ, β (SciPy Nelder-Mead outer loop)
     │   └─ Sample final distribution (Qiskit StatevectorSampler)
     ↓
[Q5] Comparison & Agreement     ← Classical vs quantum result vs Markowitz
     ↓
Dashboard (4 tabs: Results · Comparison · Probability Chart · Backend Info)
```

---

## Project Structure

```
equitylens/
├── agents/
│   ├── orchestrator.py             # Central pipeline coordinator
│   ├── data_acquisition.py         # Yahoo Finance data retrieval
│   ├── data_validation.py          # Data quality assessment (3-tier)
│   ├── financial_analysis.py       # KPI extraction and ratio calculation
│   ├── competitor_benchmarking.py  # Peer comparison
│   ├── market_sentiment.py         # News sentiment analysis
│   ├── risk_trend_analysis.py      # Risk identification
│   ├── investment_report.py        # Report assembly
│   └── personal_finance.py         # Personal finance guidance agent
│
├── core/
│   ├── models.py                   # Data contracts between agents (8 dataclasses)
│   ├── logger.py                   # Timestamped execution logging
│   ├── granite.py                  # IBM Granite via watsonx.ai REST API
│   └── quantum_service.py          # IBM Quantum auth, backend discovery, job management
│
├── quantum/                        # Quantum Lab module (Qiskit 2.6.2)
│   ├── portfolio_qubo.py           # QUBO matrix encoder (Asset, PortfolioSpec)
│   ├── classical_optimizer.py      # Brute-force binary + Markowitz SciPy baseline
│   ├── qaoa_optimizer.py           # QAOA circuit builder + local StatevectorSampler
│   └── comparison.py               # Unified quantum vs classical result runner
│
├── financial_engine/
│   ├── ratios.py                   # 12 equity financial ratio functions
│   └── personal_finance.py         # 9 personal finance calculators
│
├── dashboard/
│   ├── app.py                      # Home page (4 feature cards)
│   └── pages/
│       ├── 1_Equity_Research.py    # Full 7-stage pipeline UI
│       ├── 2_Personal_Finance.py   # Calculator + chat UI
│       ├── 3_AI_Chat.py            # AI analyst chat (Granite-ready)
│       └── 4_Quantum_Lab.py        # Quantum Lab (5 tabs)
│
├── tests/
│   ├── test_ratios.py              # 54 unit tests — financial ratios
│   ├── test_personal_finance.py    # 39 unit tests — personal finance calculators
│   └── test_quantum.py             # 23 unit tests — QUBO, QAOA, classical optimizer
│
├── .env.example                    # Credentials template
├── requirements.txt                # Python dependencies
└── README.md
```

---

## Financial Calculations (Pure Python — No AI)

All numbers are produced by deterministic Python functions. IBM Granite interprets results; it never generates them.

### Equity Ratios (`financial_engine/ratios.py`)

| Ratio | Category |
|---|---|
| Gross Margin, Operating Margin, Net Margin | Profitability |
| Return on Equity (ROE), Return on Capital Employed (ROCE) | Profitability |
| Current Ratio, Quick Ratio | Liquidity |
| Debt-to-Equity, Interest Coverage | Leverage |
| P/E Ratio, P/B Ratio | Valuation |
| Free Cash Flow | Cash Flow |

### Personal Finance Calculators (`financial_engine/personal_finance.py`)

| Calculator | Purpose |
|---|---|
| EMI | Loan repayment with amortization schedule |
| SIP Future Value | Corpus from monthly investments |
| SIP Required Monthly | Monthly investment needed for a target |
| Compound Interest | With any compounding frequency |
| CAGR | Annualised growth between two values |
| Real Return | Inflation-adjusted purchasing power gain |
| Savings Goal | Time to reach a target amount |
| 50/30/20 Budget | Needs / Wants / Savings allocation |
| Simplified DCF | Intrinsic value from projected cash flows |

---

## IBM Technology Integration

### IBM Bob
Used as the primary development environment throughout the project. Every file, test and architectural decision was implemented using IBM Bob.

### IBM Granite (`core/granite.py`)
Integrated via the **watsonx.ai REST API** using direct HTTP calls (`requests` library). This approach was chosen because the `ibm-watsonx-ai` Python SDK currently declares a Python version ceiling that excludes Python 3.15.x. The REST API is SDK-independent and delivers identical functionality.

**Integration points:**
- Sentiment analysis — Granite provides natural language understanding beyond keyword matching
- Financial metrics interpretation — Granite explains what numbers mean in plain English
- AI Analyst Chat — Granite routes and responds to conversational queries

**Status:** Credentials loaded. Watson Machine Learning service association required to activate model inference. The dashboard displays a live status badge and falls back gracefully to rule-based logic.

### IBM Cloud / watsonx.ai
- API Key: configured via `.env` (never committed to source control)
- Project ID: configured via `.env`
- Region: `https://us-south.ml.cloud.ibm.com`
- Model: `ibm/granite-3-3-8b-instruct`

### IBM Quantum (`core/quantum_service.py`)
Integrated via **qiskit-ibm-runtime 0.52.1** (`QiskitRuntimeService`). The Quantum Lab module runs on a local CPU statevector simulator by default — no IBM Quantum account is required to use it. Real hardware execution is available as an optional extension.

**Integration points:**
- Portfolio QUBO encoding (`quantum/portfolio_qubo.py`)
- QAOA circuit execution via Qiskit `StatevectorSampler` (local simulation)
- Backend discovery and job management (`core/quantum_service.py`)
- Hardware submission gated behind explicit confirmation flag

**Free tier:** IBM Quantum provides 10 minutes/month of QPU time at no cost. All Quantum Lab demonstrations use local simulation unless hardware is explicitly requested.

---

## Data Sources

| Source | Used for | Notes |
|---|---|---|
| Yahoo Finance (via `yfinance`) | Live financial statements, price data, news | Free, no registration required |
| NSE/BSE via yfinance | Indian market data | Append `.NS` (NSE) or `.BO` (BSE) to symbol |
| Hypothetical datasets | Quantum Lab portfolio optimization | Clearly labelled — not real market data |

Data is never fabricated. If a field cannot be retrieved, it is recorded as `None` and the Validation Agent flags it explicitly.

---

## Installation

### Prerequisites
- Python 3.11 – 3.15
- pip

### Setup

```bash
# Clone or download the project
cd equitylens

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate          # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure credentials
copy .env.example .env
# Edit .env with your IBM Cloud API key and Project ID
# Optionally add IBM_QUANTUM_TOKEN for real QPU access

# Run the application
streamlit run dashboard/app.py
```

Open **http://localhost:8501** in your browser.

---

## Running Tests

```bash
# All unit tests (excludes live credential test)
pytest tests/test_ratios.py tests/test_personal_finance.py tests/test_quantum.py -v

# Quick summary
pytest tests/test_ratios.py tests/test_personal_finance.py tests/test_quantum.py -q
```

**Expected result: 116 passed**

| Test file | Tests | Coverage |
|---|---|---|
| `test_ratios.py` | 54 | 12 financial ratio functions |
| `test_personal_finance.py` | 39 | 9 personal finance calculators |
| `test_quantum.py` | 23 | QUBO encoding, QAOA circuit, classical optimizer, comparison |
| **Total** | **116** | |

---

## Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```
# IBM Granite / watsonx.ai
IBM_API_KEY=your_ibm_cloud_api_key
IBM_PROJECT_ID=your_watsonx_project_id
IBM_REGION=https://us-south.ml.cloud.ibm.com

# IBM Quantum (optional — Quantum Lab works without this using local simulation)
IBM_QUANTUM_TOKEN=your_ibm_quantum_api_token
IBM_QUANTUM_INSTANCE=ibm-q/open/main

APP_ENV=development
```

**Never commit `.env` to Git.** It is listed in `.gitignore`.

---

## Usage — Equity Research

1. Open the app → click **📊 Equity Research** in the sidebar
2. Enter a stock symbol: `AAPL`, `MSFT`, `RELIANCE.NS`, `TCS.NS`
3. Set the analysis period and optional competitor symbols
4. Click **▶ Run Analysis**
5. Watch the 7-stage pipeline execute sequentially
6. Explore results across 6 tabs: Overview, Financials, Benchmark, Sentiment, Risks, Log

## Usage — Personal Finance

1. Click **💰 Personal Finance** in the sidebar
2. Type a question in the chat: *"Calculate EMI for ₹5 lakh at 8.5% for 5 years"*
3. Or use the Quick Calculators panel on the right
4. Ask for explanations: *"What is SIP?"*, *"Explain compounding"*

## Usage — AI Chat

1. Click **🤖 AI Analyst Chat** in the sidebar
2. Ask anything financial in plain English
3. The system routes your query to the appropriate agent

## Usage — Quantum Lab

1. Click **⚛️ Quantum Lab** in the sidebar
2. Define 2–6 hypothetical assets with expected return and volatility
3. Set your risk appetite (λ) and maximum number of assets to select
4. Click **⚛️ Run Quantum Optimization**
5. View the QAOA result, classical comparison, and probability distribution chart
6. Check the **Concepts** tab for explanations of QUBO, QAOA and quantum computing basics

---

## Validation Architecture

The Data Validation Agent implements a 3-tier quality gate:

| Status | Meaning | Pipeline action |
|---|---|---|
| `PASS` | All required fields present and plausible | Continue normally |
| `WARN` | Some non-critical fields missing | Continue with warning displayed |
| `CRITICAL_FAIL` | Required fields missing | **Pipeline halted** — user notified |

Required fields that trigger `CRITICAL_FAIL`: `revenue`, `net_income`, `total_assets`, `total_equity`

---

## Safety and Disclaimers

EquityLens is an **educational financial research platform**. It does not:
- Guarantee investment returns
- Issue buy or sell recommendations
- Execute financial transactions
- Provide regulated investment advice
- Fabricate financial data
- Present simulated quantum results as real hardware results

The Quantum Lab uses hypothetical datasets and local simulation only. Quantum results are clearly labelled with a simulation disclaimer. No IBM Quantum hardware jobs are submitted without explicit user confirmation.

All projections use clearly stated assumptions. Users are advised to consult a SEBI-registered investment advisor (India) or qualified financial professional before making investment decisions.

---

## Known Limitations

| Limitation | Detail |
|---|---|
| `ibm-watsonx-ai` SDK | Incompatible with Python 3.15 — mitigated by direct REST API |
| Yahoo Finance data | Some fields (e.g. `interest_expense`) may not be available for all companies |
| Indian market symbols | Require `.NS` or `.BO` suffix; not all symbols are covered by Yahoo Finance |
| Real-time prices | Yahoo Finance provides delayed prices, not real-time streaming |
| IBM Granite | Requires Watson Machine Learning service association in watsonx.ai project |
| QAOA circuit depth | Uses p=1 (one layer) for speed — deeper circuits would improve approximation quality |
| Quantum advantage | QAOA does not outperform classical methods for portfolio sizes used here — this is an educational demonstration |

---

## Competition Information

**Event:** IBM University Engagement  
**Problem Statement:** No. 4 — Sequential Task Agent – Investment Analyst  
**Technologies:** IBM Bob · IBM Granite · IBM Quantum · IBM Cloud · Python · Streamlit · Qiskit  
**Test results:** 116/116 unit tests passing

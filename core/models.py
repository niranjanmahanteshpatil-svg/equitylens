"""
core/models.py — EquityLens Data Contracts
===========================================
Every dataclass in this file defines the exact shape of data that flows
between agents in the sequential pipeline.

If you need to add a new field, add it here first, then update the agent
that produces it and the agent that consumes it.

Nothing in this file performs any calculation or makes any network call.
It is purely a set of agreed data structures.
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


# ---------------------------------------------------------------------------
# 1. ANALYSIS REQUEST
#    Shape: User → Orchestrator
#    What the user submitted to start an analysis run.
# ---------------------------------------------------------------------------

@dataclass
class AnalysisRequest:
    """Captures everything the user specified before the pipeline starts."""

    # The stock ticker symbol the user entered (e.g. "AAPL", "TSLA")
    symbol: str

    # Human-readable company name — filled in by the Acquisition Agent
    # once confirmed; starts as None
    company_name: Optional[str] = None

    # How many years of historical data to retrieve (default: 4 years)
    years: int = 4

    # Stock ticker symbols of competitor companies the user wants to compare
    # e.g. ["MSFT", "GOOGL"]
    competitor_symbols: list = field(default_factory=list)

    # Timestamp when the user triggered the analysis
    requested_at: str = field(default_factory=lambda: datetime.now().isoformat())


# ---------------------------------------------------------------------------
# 2. RAW FINANCIAL DATA
#    Shape: Data Acquisition Agent → Data Validation Agent
#    Raw data fetched from Yahoo Finance before any validation.
# ---------------------------------------------------------------------------

@dataclass
class RawFinancialData:
    """Holds unvalidated data exactly as received from the data source."""

    # The ticker symbol this data belongs to
    symbol: str

    # Annual income statement figures (in USD)
    # None means the value could not be retrieved
    revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    operating_income: Optional[float] = None
    net_income: Optional[float] = None
    interest_expense: Optional[float] = None

    # Balance sheet figures
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    total_equity: Optional[float] = None
    current_assets: Optional[float] = None
    current_liabilities: Optional[float] = None
    total_debt: Optional[float] = None

    # Cash flow figures
    operating_cash_flow: Optional[float] = None
    capital_expenditure: Optional[float] = None

    # Market / valuation figures
    market_cap: Optional[float] = None
    shares_outstanding: Optional[float] = None
    stock_price: Optional[float] = None
    earnings_per_share: Optional[float] = None
    book_value_per_share: Optional[float] = None

    # Metadata — where and when this data came from
    # e.g. "Yahoo Finance via yfinance 1.8.0"
    source: str = "Yahoo Finance"

    # ISO date string of when this data was retrieved (e.g. "2026-12-02")
    retrieved_at: str = field(default_factory=lambda: datetime.now().date().isoformat())

    # The fiscal year this data refers to (e.g. "2024-09-28")
    reporting_period: Optional[str] = None

    # List of news headlines retrieved alongside the financial data
    news_headlines: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. VALIDATION REPORT
#    Shape: Data Validation Agent → Financial Analysis Agent
#    Validated data plus a quality assessment.
# ---------------------------------------------------------------------------

@dataclass
class ValidationReport:
    """
    Wraps the original raw data with a validation verdict and issue list.
    The Orchestrator will stop the pipeline if status == "CRITICAL_FAIL".
    """

    # The raw data that was validated
    data: RawFinancialData = field(default_factory=RawFinancialData)

    # Overall validation verdict: "PASS", "WARN", or "CRITICAL_FAIL"
    # PASS         → all required fields present and plausible
    # WARN         → some non-critical fields missing; analysis can continue
    # CRITICAL_FAIL → required fields missing; pipeline must stop
    status: str = "PASS"

    # Human-readable list of issues found
    # e.g. ["net_income is None", "reporting_period is older than 18 months"]
    issues: list = field(default_factory=list)

    # Fields that were missing
    missing_fields: list = field(default_factory=list)

    # Fields whose values looked implausible (e.g. negative revenue)
    suspect_fields: list = field(default_factory=list)

    # True if the data is older than 18 months
    is_stale: bool = False


# ---------------------------------------------------------------------------
# 4. FINANCIAL METRICS
#    Shape: Financial Analysis Agent → Benchmarking Agent + Risk Agent
#    Calculated KPIs and ratios derived from validated data.
# ---------------------------------------------------------------------------

@dataclass
class FinancialMetrics:
    """Computed ratios and KPIs. All values may be None if inputs were missing."""

    symbol: str = ""

    # --- Profitability ---
    revenue_growth_pct: Optional[float] = None      # Year-over-year revenue growth %
    gross_margin_pct: Optional[float] = None         # Gross profit / Revenue × 100
    operating_margin_pct: Optional[float] = None     # Operating income / Revenue × 100
    net_margin_pct: Optional[float] = None           # Net income / Revenue × 100
    return_on_equity_pct: Optional[float] = None     # Net income / Total equity × 100
    return_on_capital_employed_pct: Optional[float] = None

    # --- Liquidity ---
    current_ratio: Optional[float] = None            # Current assets / Current liabilities
    quick_ratio: Optional[float] = None              # (Current assets - Inventory) / Current liabilities

    # --- Leverage ---
    debt_to_equity: Optional[float] = None           # Total debt / Total equity
    interest_coverage: Optional[float] = None        # Operating income / Interest expense

    # --- Valuation ---
    pe_ratio: Optional[float] = None                 # Stock price / Earnings per share
    pb_ratio: Optional[float] = None                 # Stock price / Book value per share

    # --- Cash flow ---
    free_cash_flow: Optional[float] = None           # Operating cash flow - CapEx

    # --- Trend notes (plain English observations) ---
    trend_notes: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# 5. BENCHMARK RESULT
#    Shape: Competitor Benchmarking Agent → Investment Report Agent
# ---------------------------------------------------------------------------

@dataclass
class BenchmarkResult:
    """Comparison of the target company against its peers."""

    # The company being analysed
    target_symbol: str = ""

    # List of competitor symbols that were successfully benchmarked
    peer_symbols: list = field(default_factory=list)

    # Dictionary mapping each metric name to a dict of {symbol: value}
    # e.g. {"pe_ratio": {"AAPL": 29.1, "MSFT": 32.4, "GOOGL": 24.8}}
    comparison_table: dict = field(default_factory=dict)

    # Plain English observations about relative strengths and weaknesses
    observations: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# 6. SENTIMENT RESULT
#    Shape: Market Sentiment Agent → Investment Report Agent
# ---------------------------------------------------------------------------

@dataclass
class SentimentResult:
    """News sentiment summary for the target company."""

    symbol: str = ""

    # Overall sentiment: "POSITIVE", "NEGATIVE", "NEUTRAL", or "MIXED"
    overall_sentiment: str = "NEUTRAL"

    # Score from -1.0 (very negative) to +1.0 (very positive)
    sentiment_score: float = 0.0

    # Key themes found in the news (e.g. ["strong earnings", "regulatory risk"])
    key_themes: list = field(default_factory=list)

    # Number of headlines analysed
    headline_count: int = 0


# ---------------------------------------------------------------------------
# 7. RISK ANALYSIS
#    Shape: Risk and Trend Analysis Agent → Investment Report Agent
# ---------------------------------------------------------------------------

@dataclass
class RiskAnalysis:
    """Identified risks and trend observations."""

    symbol: str = ""

    # List of risk factors with their severity: "HIGH", "MEDIUM", "LOW"
    # e.g. [{"factor": "High debt-to-equity", "severity": "HIGH"}]
    risk_factors: list = field(default_factory=list)

    # Positive trend observations
    positive_trends: list = field(default_factory=list)

    # Negative trend observations
    negative_trends: list = field(default_factory=list)

    # Overall risk level: "HIGH", "MEDIUM", "LOW"
    overall_risk_level: str = "MEDIUM"


# ---------------------------------------------------------------------------
# 8. WORKFLOW STATE
#    Owned by: Orchestrator Agent
#    Tracks the status of the entire pipeline run.
# ---------------------------------------------------------------------------

@dataclass
class WorkflowState:
    """
    The Orchestrator's internal record of a pipeline run.
    Updated after each agent completes or fails.
    """

    request: AnalysisRequest = field(default_factory=AnalysisRequest)

    # Tracks which stage we are currently in
    current_stage: str = "not_started"

    # Overall pipeline status
    pipeline_status: str = "not_started"  # "running", "completed", "failed"

    # Outputs from each agent — None until that agent runs
    raw_data: Optional[RawFinancialData] = None
    validation_report: Optional[ValidationReport] = None
    financial_metrics: Optional[FinancialMetrics] = None
    benchmark_result: Optional[BenchmarkResult] = None
    sentiment_result: Optional[SentimentResult] = None
    risk_analysis: Optional[RiskAnalysis] = None
    final_report: Optional[dict] = None
    gemini_research: Optional[dict] = None

    # Log of events during this run
    # e.g. ["[10:03:01] Data Acquisition: SUCCESS", "[10:03:02] Validation: WARN — 2 issues"]
    execution_log: list = field(default_factory=list)

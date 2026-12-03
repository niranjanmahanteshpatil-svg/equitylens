"""
agents/orchestrator.py — EquityLens Orchestrator Agent
=======================================================
The central coordinator of the EquityLens sequential pipeline.

Responsibilities:
  - Accept an AnalysisRequest from the user/dashboard
  - Invoke all 7 agents in the correct sequential order
  - Enforce validation gates (halt on CRITICAL_FAIL)
  - Catch and log unexpected agent failures without crashing
  - Maintain and return the complete WorkflowState

This is the ONLY module that knows the execution order.
Individual agents are unaware of each other.

Usage:
    from agents.orchestrator import run
    state = run(request)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import AnalysisRequest, WorkflowState
from core.logger import log

from agents import (
    data_acquisition,
    data_validation,
    financial_analysis,
    competitor_benchmarking,
    market_sentiment,
    risk_trend_analysis,
    investment_report,
    gemini_research,
)


def run(request: AnalysisRequest) -> WorkflowState:
    """
    Execute the full EquityLens sequential analysis pipeline.

    Parameters
    ----------
    request : AnalysisRequest
        Symbol, years, and optional competitor symbols from the user.

    Returns
    -------
    WorkflowState
        Complete state including all agent outputs, execution log,
        and final pipeline status.
        pipeline_status = "completed" → success
        pipeline_status = "failed"    → check execution_log for reason
    """
    # ------------------------------------------------------------------
    # INITIALISE WORKFLOW STATE
    # ------------------------------------------------------------------
    state = WorkflowState(request=request)
    state.pipeline_status = "running"
    log(state, "Orchestrator",
        f"Pipeline started for symbol: {request.symbol}, "
        f"period: {request.years} year(s).")

    # ------------------------------------------------------------------
    # STAGE 1 — DATA ACQUISITION
    # ------------------------------------------------------------------
    state.current_stage = "data_acquisition"
    try:
        raw_data = data_acquisition.run(request, state)
        state.raw_data = raw_data
        log(state, "Orchestrator", "Stage 1 complete: Data Acquisition.")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 1 FAILED — Data Acquisition raised an unexpected error: {e}",
            level="ERROR")
        state.pipeline_status = "failed"
        return state

    # ------------------------------------------------------------------
    # STAGE 2 — DATA VALIDATION
    # ------------------------------------------------------------------
    state.current_stage = "data_validation"
    try:
        validation_report = data_validation.run(raw_data, state)
        state.validation_report = validation_report

        # VALIDATION GATE: halt pipeline on critical failure
        if validation_report.status == "CRITICAL_FAIL":
            log(state, "Orchestrator",
                f"Pipeline halted at validation gate. "
                f"Critical issues: {validation_report.missing_fields}",
                level="ERROR")
            state.pipeline_status = "failed"
            return state

        log(state, "Orchestrator",
            f"Stage 2 complete: Data Validation ({validation_report.status}).")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 2 FAILED — Data Validation raised an unexpected error: {e}",
            level="ERROR")
        state.pipeline_status = "failed"
        return state

    # ------------------------------------------------------------------
    # STAGE 3 — FINANCIAL ANALYSIS
    # ------------------------------------------------------------------
    state.current_stage = "financial_analysis"
    try:
        metrics = financial_analysis.run(validation_report, state)
        state.financial_metrics = metrics
        log(state, "Orchestrator", "Stage 3 complete: Financial Analysis.")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 3 FAILED — Financial Analysis: {e}", level="ERROR")
        # Non-fatal: continue with None metrics
        log(state, "Orchestrator",
            "Continuing pipeline with limited financial data.", level="WARN")

    # ------------------------------------------------------------------
    # STAGE 4 — COMPETITOR BENCHMARKING
    # ------------------------------------------------------------------
    state.current_stage = "competitor_benchmarking"
    try:
        if state.financial_metrics:
            benchmark = competitor_benchmarking.run(
                state.financial_metrics, request, state
            )
            state.benchmark_result = benchmark
            log(state, "Orchestrator", "Stage 4 complete: Competitor Benchmarking.")
        else:
            log(state, "Orchestrator",
                "Skipping benchmarking — financial metrics unavailable.", level="WARN")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 4 FAILED — Competitor Benchmarking: {e}", level="ERROR")
        log(state, "Orchestrator",
            "Continuing without benchmark data.", level="WARN")

    # ------------------------------------------------------------------
    # STAGE 5 — MARKET SENTIMENT
    # ------------------------------------------------------------------
    state.current_stage = "market_sentiment"
    try:
        sentiment = market_sentiment.run(validation_report, state)
        state.sentiment_result = sentiment
        log(state, "Orchestrator", "Stage 5 complete: Market Sentiment.")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 5 FAILED — Market Sentiment: {e}", level="ERROR")
        log(state, "Orchestrator",
            "Continuing without sentiment data.", level="WARN")

    # ------------------------------------------------------------------
    # STAGE 6 — RISK & TREND ANALYSIS
    # ------------------------------------------------------------------
    state.current_stage = "risk_trend_analysis"
    try:
        if state.financial_metrics and state.sentiment_result:
            risk = risk_trend_analysis.run(
                state.financial_metrics, state.sentiment_result, state
            )
            state.risk_analysis = risk
            log(state, "Orchestrator", "Stage 6 complete: Risk & Trend Analysis.")
        else:
            log(state, "Orchestrator",
                "Skipping risk analysis — required inputs unavailable.", level="WARN")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 6 FAILED — Risk & Trend Analysis: {e}", level="ERROR")
        log(state, "Orchestrator",
            "Continuing without risk analysis.", level="WARN")

    # ------------------------------------------------------------------
    # STAGE 7 — INVESTMENT REPORT
    # ------------------------------------------------------------------
    state.current_stage = "investment_report"
    try:
        report = investment_report.run(state, request)
        state.final_report = report
        log(state, "Orchestrator", "Stage 7 complete: Investment Report.")
    except Exception as e:
        log(state, "Orchestrator",
            f"Stage 7 FAILED — Investment Report: {e}", level="ERROR")

    # ------------------------------------------------------------------
    # OPTIONAL STAGE 8 — GEMINI INDEPENDENT RESEARCH
    # ------------------------------------------------------------------
    state.current_stage = "gemini_research"
    if gemini_research.gemini_available():
        try:
            independent_review = gemini_research.run(state, request)
            state.gemini_research = independent_review
            if independent_review.get("success"):
                log(state, "Orchestrator",
                    "Optional Stage 8 complete: Gemini Independent Research.")
            else:
                log(state, "Orchestrator",
                    f"Optional Stage 8 unavailable: "
                    f"{independent_review.get('error')}",
                    level="WARN")
        except Exception as e:
            log(state, "Orchestrator",
                f"Optional Stage 8 FAILED — Gemini Independent Research: {e}",
                level="WARN")
    else:
        log(state, "Orchestrator",
            "Optional Stage 8 skipped — GEMINI_API_KEY is not configured.",
            level="WARN")

    # ------------------------------------------------------------------
    # FINALISE
    # ------------------------------------------------------------------
    state.current_stage  = "completed"
    state.pipeline_status = "completed"
    log(state, "Orchestrator",
        f"Pipeline completed successfully for {request.symbol}. "
        f"Total log entries: {len(state.execution_log)}.")

    return state

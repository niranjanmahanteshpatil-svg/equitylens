"""
Gemini Independent Research Agent

Provides an independent, evidence-grounded equity perspective.
It receives verified pipeline data and does not retrieve or fabricate facts.
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.gemini import ask_gemini_result, gemini_available, CHAT_MODEL
from core.logger import log


PROMPT_TEMPLATE = """
You are an independent equity research analyst for an educational platform.

Analyze the supplied verified data for {symbol}. Do not use any figure that is
not present in the source facts or calculations below.

Separate these sections exactly:
- source_facts
- calculations
- ai_interpretations
- bull_case
- bear_case
- business_quality
- competitive_observation
- risk_assessment
- valuation_observations
- missing_evidence
- research_conclusion
- disagreements

Rules:
- Return valid JSON only.
- source_facts must contain only supplied source facts.
- calculations must contain only values derived arithmetically from supplied facts.
- ai_interpretations must describe qualified analysis, not new facts.
- Do not give buy/sell recommendations or predict prices.
- Clearly list missing evidence.
- If source and calculation values conflict, list the conflict under disagreements.
- Do not claim external knowledge not supplied by the request.

Source facts:
{source_facts}

Calculated metrics:
{calculations}
"""


def _safe_dict(value):
    if value is None:
        return {}
    if hasattr(value, "__dict__"):
        return {
            key: item
            for key, item in vars(value).items()
            if not key.startswith("_")
        }
    if isinstance(value, dict):
        return value
    return {}


def run(state, request):
    log(state, "Gemini Research",
        "Stage started: independent evidence-grounded research.")

    if not gemini_available():
        log(state, "Gemini Research",
            "Skipped because GEMINI_API_KEY is not configured.", level="WARN")
        return {
            "success": False,
            "provider": "Google Gemini",
            "error": "GEMINI_API_KEY is not configured.",
        }

    raw = state.validation_report.data if state.validation_report else None
    metrics = state.financial_metrics

    source_facts = {
        "symbol": request.symbol,
        "company_name": request.company_name,
        "source": raw.source if raw else "Yahoo Finance",
        "reporting_period": raw.reporting_period if raw else None,
        "revenue": raw.revenue if raw else None,
        "operating_income": raw.operating_income if raw else None,
        "net_income": raw.net_income if raw else None,
        "total_assets": raw.total_assets if raw else None,
        "total_liabilities": raw.total_liabilities if raw else None,
        "total_equity": raw.total_equity if raw else None,
        "total_debt": raw.total_debt if raw else None,
        "operating_cash_flow": raw.operating_cash_flow if raw else None,
        "capital_expenditure": raw.capital_expenditure if raw else None,
        "market_cap": raw.market_cap if raw else None,
        "stock_price": raw.stock_price if raw else None,
    }

    calculations = _safe_dict(metrics)
    prompt = PROMPT_TEMPLATE.format(
        symbol=request.symbol,
        source_facts=json.dumps(source_facts, ensure_ascii=False, indent=2),
        calculations=json.dumps(calculations, ensure_ascii=False, indent=2),
    )

    result = ask_gemini_result(
        prompt=prompt,
        model=CHAT_MODEL,
        max_tokens=4096,
        temperature=0.1,
        json_output=True,
    )

    if not result["success"]:
        log(state, "Gemini Research",
            f"Provider failed: {result['error']}", level="WARN")
        return {
            "success": False,
            "provider": "Google Gemini",
            "model_used": result["model_used"],
            "error": result["error"],
            "latency_ms": result["latency_ms"],
        }

    try:
        report = json.loads(result["text"])
    except json.JSONDecodeError as exc:
        log(state, "Gemini Research",
            f"Returned invalid JSON: {exc}", level="WARN")
        return {
            "success": False,
            "provider": "Google Gemini",
            "model_used": result["model_used"],
            "error": "Gemini returned invalid JSON.",
            "raw_text": result["text"],
            "latency_ms": result["latency_ms"],
        }

    report.update({
        "success": True,
        "provider": "Google Gemini",
        "model_used": result["model_used"],
        "latency_ms": result["latency_ms"],
        "usage": result["usage"],
        "source_facts": source_facts,
        "calculations": calculations,
    })
    log(state, "Gemini Research",
        f"Independent review complete using {result['model_used']}.")
    return report

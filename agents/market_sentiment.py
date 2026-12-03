"""
agents/market_sentiment.py — EquityLens Market Sentiment Agent
==============================================================
Analyses financial news headlines to produce a structured sentiment summary.

Phase 7: Rule-based keyword classifier (baseline layer).
Phase 10: IBM Granite will enhance this with natural language understanding.

Input:  ValidationReport (contains news_headlines in raw data), WorkflowState
Output: SentimentResult

IMPORTANT: Sentiment reflects news tone — not company financial performance.
           These are independent signals. The Investment Report Agent
           will contextualise both together.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import ValidationReport, SentimentResult, WorkflowState
from core.logger import log, log_stage_start, log_stage_complete


# ---------------------------------------------------------------------------
# KEYWORD LEXICONS
# These lists are the basis of the rule-based classifier.
# Each word is lowercased for case-insensitive matching.
# ---------------------------------------------------------------------------

POSITIVE_KEYWORDS = [
    # Earnings & growth
    "beat", "beats", "record", "growth", "grew", "surged", "surge",
    "outperformed", "outperform", "raised", "upgrade", "upgraded",
    "strong", "stronger", "best", "high", "highest", "top",
    # Products & innovation
    "launch", "launches", "launched", "new", "innovation", "innovative",
    "expansion", "expands", "expanded", "partnership", "deal", "deals",
    # Market & investor sentiment
    "rally", "rallied", "gains", "gain", "buy", "bullish", "positive",
    "confidence", "confident", "optimistic", "momentum", "recovery",
    "rebound", "profit", "profits", "revenue", "demand", "investment",
]

NEGATIVE_KEYWORDS = [
    # Earnings & decline
    "miss", "missed", "misses", "decline", "declined", "fell", "fall",
    "drop", "dropped", "loss", "losses", "cut", "cuts", "slashed",
    "downgrade", "downgraded", "weak", "weaker", "worst", "low", "lowest",
    # Legal & regulatory
    "lawsuit", "sued", "fine", "fined", "penalty", "penalised", "ban",
    "banned", "investigation", "probe", "antitrust", "regulator",
    "regulation", "compliance", "breach", "violation",
    # Market & investor concern
    "sell", "bearish", "negative", "concern", "concerns", "worried",
    "worry", "risk", "risks", "warning", "warns", "layoff", "layoffs",
    "job cuts", "restructuring", "debt", "default", "recession",
    "slowdown", "uncertainty",
]

# Theme detection — maps a theme label to its trigger keywords
THEME_KEYWORDS = {
    "Strong earnings":          ["beat", "record", "profit", "earnings"],
    "Revenue growth":           ["revenue", "growth", "grew", "surged"],
    "Product launch":           ["launch", "launches", "new product", "unveiled"],
    "Market expansion":         ["expansion", "expands", "market", "international"],
    "AI / technology":          ["ai", "artificial intelligence", "machine learning", "cloud"],
    "Regulatory risk":          ["lawsuit", "antitrust", "regulation", "investigation", "fine"],
    "Earnings miss":            ["miss", "missed", "below expectations", "shortfall"],
    "Layoffs / restructuring":  ["layoff", "layoffs", "job cuts", "restructuring"],
    "Leadership change":        ["ceo", "cfo", "appointed", "resigned", "departure"],
    "Analyst upgrade":          ["upgrade", "upgraded", "buy rating", "overweight"],
    "Analyst downgrade":        ["downgrade", "downgraded", "sell rating", "underweight"],
    "Dividend / buyback":       ["dividend", "buyback", "repurchase", "shareholder return"],
}


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def _score_headline(headline: str) -> int:
    """
    Score a single headline: +1 per positive keyword, -1 per negative keyword.
    Returns an integer — positive = bullish, negative = bearish, 0 = neutral.
    """
    text = headline.lower()
    score = 0
    for word in POSITIVE_KEYWORDS:
        if word in text:
            score += 1
    for word in NEGATIVE_KEYWORDS:
        if word in text:
            score -= 1
    return score


def _detect_themes(headlines: list) -> list:
    """
    Identify which themes appear across all headlines.
    Returns a list of theme label strings.
    """
    combined_text = " ".join(headlines).lower()
    found_themes = []
    for theme_label, trigger_words in THEME_KEYWORDS.items():
        if any(trigger in combined_text for trigger in trigger_words):
            found_themes.append(theme_label)
    return found_themes


def _score_to_label(total_score: int, headline_count: int) -> tuple:
    """
    Convert a total raw score to a sentiment label and normalised score.

    Returns
    -------
    (label: str, normalised_score: float)
    label           : "POSITIVE", "NEGATIVE", "NEUTRAL", or "MIXED"
    normalised_score: float in [-1.0, +1.0]
    """
    if headline_count == 0:
        return "NEUTRAL", 0.0

    # Normalise: divide by headline count so scale is comparable
    # Cap at ±1.0
    normalised = max(-1.0, min(1.0, total_score / headline_count))
    normalised = round(normalised, 2)

    if normalised >= 0.3:
        label = "POSITIVE"
    elif normalised <= -0.3:
        label = "NEGATIVE"
    elif abs(normalised) < 0.1:
        label = "NEUTRAL"
    else:
        label = "MIXED"

    return label, normalised


# ---------------------------------------------------------------------------
# MAIN AGENT FUNCTION
# ---------------------------------------------------------------------------

def run(report: ValidationReport, state: WorkflowState) -> SentimentResult:
    """
    Execute the Market Sentiment Agent.

    Parameters
    ----------
    report : ValidationReport
        Contains the validated raw data, including news_headlines.
    state  : WorkflowState
        Orchestrator state for logging.

    Returns
    -------
    SentimentResult
        overall_sentiment, sentiment_score, key_themes, headline_count.
    """
    log_stage_start(state, "Market Sentiment")

    symbol    = report.data.symbol
    headlines = report.data.news_headlines
    result    = SentimentResult(symbol=symbol)

    # ------------------------------------------------------------------
    # CASE: No headlines available
    # ------------------------------------------------------------------
    if not headlines:
        log(state, "Market Sentiment",
            "No headlines available — returning neutral sentiment.", level="WARN")
        result.overall_sentiment = "NEUTRAL"
        result.sentiment_score   = 0.0
        result.headline_count    = 0
        result.key_themes        = ["Insufficient news data for sentiment analysis."]
        log_stage_complete(state, "Market Sentiment")
        return result

    # ------------------------------------------------------------------
    # STEP 1 — Score each headline
    # ------------------------------------------------------------------
    total_score  = 0
    scored_lines = []

    for headline in headlines:
        score = _score_headline(headline)
        total_score += score
        polarity = "+" if score > 0 else ("-" if score < 0 else "0")
        scored_lines.append(f"[{polarity}{abs(score)}] {headline}")
        log(state, "Market Sentiment",
            f"Headline scored {score:+d}: \"{headline[:60]}...\"" if len(headline) > 60
            else f"Headline scored {score:+d}: \"{headline}\"")

    # ------------------------------------------------------------------
    # STEP 2 — Convert score to label
    # ------------------------------------------------------------------
    label, normalised_score = _score_to_label(total_score, len(headlines))

    # ------------------------------------------------------------------
    # STEP 3 — Detect themes
    # ------------------------------------------------------------------
    themes = _detect_themes(headlines)
    if not themes:
        themes = ["No dominant theme detected in current headlines."]

    # ------------------------------------------------------------------
    # STEP 4 — Populate result
    # ------------------------------------------------------------------
    result.overall_sentiment = label
    result.sentiment_score   = normalised_score
    result.headline_count    = len(headlines)
    result.key_themes        = themes

    # ------------------------------------------------------------------
    # STEP 5 — Log summary
    # ------------------------------------------------------------------
    log(state, "Market Sentiment",
        f"Analysed {len(headlines)} headlines. "
        f"Raw score: {total_score:+d}. "
        f"Normalised: {normalised_score:+.2f}. "
        f"Label: {label}.")
    log(state, "Market Sentiment",
        f"Themes detected: {themes}")
    log(state, "Market Sentiment",
        "NOTE: Sentiment reflects news tone, not financial performance. "
        "These are independent signals.")

    log_stage_complete(state, "Market Sentiment")
    return result

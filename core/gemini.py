"""
core/gemini.py — Google Gemini Integration
===========================================
Provides a clean, reusable interface to Google Gemini models via the
official google-genai SDK (v1.14.0).

WHAT THIS FILE DOES:
--------------------
1. Loads your GEMINI_API_KEY from the .env file
2. gemini_available()  — checks if the key is configured (no network call)
3. ask_gemini()        — sends a text prompt, returns a string response
4. analyze_document()  — uploads a PDF/image file and asks Gemini to read it
5. gemini_model_info() — returns the active model names being used

MODEL SELECTION:
----------------
  gemini-2.0-flash    — fast, capable, used for chat and explanations
  gemini-1.5-pro      — long context (2M tokens), used for PDF analysis

CREDENTIALS:
------------
Set in your .env file (never in source code):
  GEMINI_API_KEY=your_key_here

HOW IT DIFFERS FROM granite.py:
---------------------------------
  granite.py uses raw requests.post() because the ibm-watsonx-ai SDK
  has a Python 3.15 ceiling. google-genai has no such ceiling — we use
  the official SDK directly.
"""

import os
import time
import pathlib
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# MODEL CONFIGURATION
# ---------------------------------------------------------------------------

# Fast model — used for chat, explanations, and financial Q&A
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")

# Long-context model — used for PDF / annual report analysis
DOCUMENT_MODEL = os.getenv("GEMINI_DOCUMENT_MODEL", "gemini-3.5-flash-lite")

# Default generation parameters
DEFAULT_TEMPERATURE = 0.3   # low = focused, factual responses
DEFAULT_MAX_TOKENS  = 2048
REQUEST_TIMEOUT_SECONDS = int(os.getenv("GEMINI_REQUEST_TIMEOUT_SECONDS", "60"))

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


# ---------------------------------------------------------------------------
# AVAILABILITY CHECK
# ---------------------------------------------------------------------------

def gemini_available() -> bool:
    """
    Return True if GEMINI_API_KEY is set in the environment.
    Does NOT make a network call.
    """
    return bool(os.getenv("GEMINI_API_KEY"))


# ---------------------------------------------------------------------------
# INTERNAL — build a configured Gemini client
# ---------------------------------------------------------------------------

def _get_client():
    """
    Create and return a configured google.genai.Client instance.
    Raises EnvironmentError if GEMINI_API_KEY is missing.
    """
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is not set. "
            "Add it to your .env file: GEMINI_API_KEY=your_key_here"
        )
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=REQUEST_TIMEOUT_SECONDS * 1000
        ),
    )


def _usage_metadata(response) -> dict:
    """Convert SDK usage metadata to a small, JSON-safe dictionary."""
    metadata = getattr(response, "usage_metadata", None)
    if metadata is None:
        return {}
    return {
        key: getattr(metadata, key)
        for key in (
            "prompt_token_count",
            "candidates_token_count",
            "total_token_count",
        )
        if getattr(metadata, key, None) is not None
    }


def _is_retryable_error(error: Exception) -> bool:
    status = getattr(error, "status_code", None)
    if status is None:
        status = getattr(error, "code", None)
    return status in _RETRYABLE_STATUS_CODES


# ---------------------------------------------------------------------------
# TEXT GENERATION
# ---------------------------------------------------------------------------

def ask_gemini(
    prompt: str,
    model: str = CHAT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    temperature: float = DEFAULT_TEMPERATURE,
    system_instruction: Optional[str] = None,
) -> str:
    """
    Send a text prompt to Gemini and return the response as a string.

    Parameters
    ----------
    prompt             : str   — the question or instruction
    model              : str   — Gemini model ID (default: gemini-2.0-flash)
    max_tokens         : int   — maximum tokens to generate
    temperature        : float — 0.0 = deterministic, 1.0 = creative
    system_instruction : str   — optional system role instruction

    Returns
    -------
    str — Gemini's response text

    Raises
    ------
    EnvironmentError — if GEMINI_API_KEY not set
    RuntimeError     — if the API call fails
    """
    from google import genai
    from google.genai import types

    result = ask_gemini_result(
        prompt=prompt,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system_instruction=system_instruction,
    )
    if not result["success"]:
        raise RuntimeError(result["error"])
    return result["text"]


def ask_gemini_result(
    prompt: str,
    model: str = CHAT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    temperature: float = DEFAULT_TEMPERATURE,
    system_instruction: Optional[str] = None,
    json_output: bool = False,
    retries: int = 2,
) -> dict:
    """Send a Gemini text request and return status, model, usage and latency."""
    from google.genai import types

    client = _get_client()
    t_start = time.perf_counter()

    for attempt in range(retries + 1):
        try:
            config_kwargs = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
                "system_instruction": system_instruction,
            }
            if json_output:
                config_kwargs["response_mime_type"] = "application/json"

            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(**config_kwargs),
            )
            latency_ms = round((time.perf_counter() - t_start) * 1000, 2)
            return {
                "text": response.text.strip() if response.text else "",
                "model_used": model,
                "success": True,
                "error": None,
                "latency_ms": latency_ms,
                "usage": _usage_metadata(response),
            }
        except Exception as e:
            if attempt < retries and _is_retryable_error(e):
                time.sleep(2 ** attempt)
                continue

            latency_ms = round((time.perf_counter() - t_start) * 1000, 2)
            status = getattr(e, "status_code", None) or getattr(e, "code", None)
            if status == 429:
                message = (
                    "Gemini rate limit reached. Please wait before retrying "
                    "the request."
                )
            elif status in _RETRYABLE_STATUS_CODES:
                message = (
                    f"Gemini service temporarily unavailable ({status}). "
                    "Please retry shortly."
                )
            else:
                message = f"Gemini API call failed ({model}): {e}"

            return {
                "text": "",
                "model_used": model,
                "success": False,
                "error": message,
                "latency_ms": latency_ms,
                "usage": {},
            }


# ---------------------------------------------------------------------------
# DOCUMENT ANALYSIS (PDF / Annual Report)
# ---------------------------------------------------------------------------

def analyze_document(
    file_path: str,
    prompt: str,
    model: str = DOCUMENT_MODEL,
    max_tokens: int = 4096,
) -> dict:
    """
    Upload a document (PDF) to Gemini and ask it a question about the contents.

    HOW IT WORKS:
    1. The file is uploaded to Google's Files API (temporary, auto-deleted after 48h)
    2. Gemini reads the full document content
    3. Your prompt is answered in the context of the entire document
    4. The uploaded file reference is returned so it can be reused

    Parameters
    ----------
    file_path : str  — local path to the PDF or image file
    prompt    : str  — what to ask about the document
    model     : str  — model to use (default: gemini-1.5-pro for long docs)
    max_tokens: int  — max response tokens

    Returns
    -------
    dict with keys:
      text          : str   — Gemini's response
      file_uri      : str   — Google Files API URI (for reuse)
      file_name     : str   — original filename
      model_used    : str   — model that processed the document
      success       : bool
      error         : str or None
    """
    from google.genai import types

    if not os.path.exists(file_path):
        return {
            "text": "", "file_uri": None, "file_name": file_path,
            "model_used": model, "success": False,
            "error": f"File not found: {file_path}",
        }

    file_name = pathlib.Path(file_path).name
    if pathlib.Path(file_path).suffix.lower() != ".pdf":
        return {
            "text": "", "file_uri": None, "file_name": file_name,
            "model_used": model, "success": False,
            "error": "Only PDF documents are supported.",
        }

    file_size = os.path.getsize(file_path)
    max_pdf_bytes = 20 * 1024 * 1024
    if file_size > max_pdf_bytes:
        return {
            "text": "", "file_uri": None, "file_name": file_name,
            "model_used": model, "success": False,
            "error": "PDF exceeds the 20 MB upload limit.",
        }

    client = _get_client()
    uploaded = None
    t_start = time.perf_counter()
    try:
        # Upload the file to Google's Files API
        with open(file_path, "rb") as f:
            uploaded = client.files.upload(
                file=f,
                config=types.UploadFileConfig(
                    display_name=file_name,
                    mime_type="application/pdf",
                ),
            )

        # Ask Gemini to analyse the uploaded document
        response = client.models.generate_content(
            model=model,
            contents=[
                types.Part.from_uri(
                    file_uri=uploaded.uri,
                    mime_type="application/pdf",
                ),
                prompt,
            ],
            config=types.GenerateContentConfig(
                max_output_tokens=max_tokens,
                temperature=0.1,   # very low — we want factual extraction
                response_mime_type="application/json",
            ),
        )

        return {
            "text":       response.text.strip() if response.text else "",
            "file_uri":   uploaded.uri,
            "file_name":  file_name,
            "model_used": model,
            "success":    True,
            "error":      None,
            "latency_ms": round((time.perf_counter() - t_start) * 1000, 2),
            "usage":      _usage_metadata(response),
        }

    except Exception as e:
        status = getattr(e, "status_code", None) or getattr(e, "code", None)
        if status == 429:
            error = "Gemini rate limit reached. Please wait before retrying."
        elif status in _RETRYABLE_STATUS_CODES:
            error = f"Gemini service temporarily unavailable ({status})."
        else:
            error = str(e)
        return {
            "text":       "",
            "file_uri":   None,
            "file_name":  file_name,
            "model_used": model,
            "success":    False,
            "error":      error,
            "latency_ms": round((time.perf_counter() - t_start) * 1000, 2),
            "usage":      {},
        }
    finally:
        if uploaded is not None:
            try:
                client.files.delete(name=uploaded.name)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# MODEL INFO
# ---------------------------------------------------------------------------

def gemini_model_info() -> dict:
    """Return the model names currently configured."""
    return {
        "chat_model":     CHAT_MODEL,
        "document_model": DOCUMENT_MODEL,
        "sdk_version":    "google-genai 1.14.0",
    }


# ---------------------------------------------------------------------------
# PROMPT TEMPLATES
# ---------------------------------------------------------------------------

ANNUAL_REPORT_EXTRACTION_PROMPT = """
You are a professional financial analyst. Carefully read this annual report and extract the following information.

For every financial figure you extract:
- State the exact value
- State the unit (₹ crore / USD million / etc.)
- State the page number or section where you found it
- State whether it is from consolidated or standalone financial statements

If a figure is not available in the document, write "Not found in document" — do not estimate or invent values.

Extract:
1. COMPANY OVERVIEW: Company name, registered name, industry, fiscal year covered
2. REVENUE: Total revenue / net sales for the most recent year and prior year
3. OPERATING PROFIT (EBIT or EBITDA): Value and margin %
4. NET PROFIT (PAT): Value and margin %
5. TOTAL ASSETS: From the balance sheet
6. TOTAL LIABILITIES: From the balance sheet
7. TOTAL EQUITY: From the balance sheet
8. BORROWINGS / DEBT: Short-term and long-term separately if available
9. OPERATING CASH FLOW: From cash flow statement
10. CAPITAL EXPENDITURE: From cash flow or notes
11. MANAGEMENT COMMENTARY: Key themes from MD&A or Chairman's letter (3-5 bullet points)
12. STATED BUSINESS RISKS: Key risks mentioned (3-5 bullet points)
13. GROWTH OPPORTUNITIES: Stated growth areas (3-5 bullet points)

Format your response as structured JSON.
"""


EQUITY_RESEARCH_PROMPT_TEMPLATE = """
You are an independent equity research analyst. Based on the following verified financial data for {symbol}, 
provide a structured research analysis.

Financial Data (Python-calculated, source: Yahoo Finance):
{financial_data}

Your analysis must:
1. Be grounded only in the provided data — do not invent figures
2. Clearly distinguish facts (from data) from your interpretations
3. Present a BULL CASE and BEAR CASE
4. Identify 3 key risks
5. Comment on valuation relative to the metrics shown
6. End with a one-paragraph research conclusion

Do not give a buy/sell recommendation.
Do not predict stock prices.
Keep financial interpretations clearly qualified.
"""


PERSONAL_FINANCE_EXPLANATION_PROMPT = """
You are a friendly personal finance educator speaking to a first-year Indian college student.

The user asked: "{question}"

{calculator_result}

Explain this in simple English:
- Use plain language, no jargon
- Use an Indian financial context (₹, SIP, PPF, etc.) where relevant
- If numbers were calculated, explain what they mean for real life
- Keep your response to 3-5 sentences
- End with one practical tip

Do not promise investment returns. Do not give regulated investment advice.
"""

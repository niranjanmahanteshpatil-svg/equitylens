"""
core/granite.py — IBM Granite Integration via watsonx.ai REST API
=================================================================
Provides a clean interface to IBM Granite language models via the
watsonx.ai REST API using direct HTTP calls (requests library).

WHY DIRECT REST INSTEAD OF SDK:
  The ibm-watsonx-ai Python SDK currently declares a Python version
  ceiling that excludes Python 3.15.x. Rather than downgrade Python,
  we call the same underlying REST API directly using 'requests',
  which is SDK-independent and works on any Python version.
  This is the same approach IBM's own SDK uses internally.

USAGE:
  from core.granite import ask_granite, granite_available

  if granite_available():
      response = ask_granite("Summarise these headlines in one sentence: ...")
      print(response)

CREDENTIALS:
  Set these in your .env file (never in source code):
    IBM_API_KEY      = your IBM Cloud API key
    IBM_PROJECT_ID   = your watsonx.ai project ID
    IBM_REGION       = https://us-south.ml.cloud.ibm.com (or your region)
"""

import os
import requests
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

# IBM IAM token endpoint — used to exchange an API key for a bearer token
IAM_TOKEN_URL = "https://iam.cloud.ibm.com/identity/token"

# Default Granite model — instruction-following, well-suited for analysis tasks
DEFAULT_MODEL = "ibm/granite-3-3-8b-instruct"

# watsonx.ai inference endpoint template
# Region is substituted at runtime from IBM_REGION env variable
INFERENCE_ENDPOINT = "{region}/ml/v1/text/generation?version=2023-05-29"

# Default generation parameters
DEFAULT_PARAMS = {
    "max_new_tokens": 512,
    "temperature":    0.3,    # Low temperature = more focused, less creative
    "top_p":          0.9,
    "repetition_penalty": 1.1,
}


# ---------------------------------------------------------------------------
# INTERNAL — IAM token cache (avoids fetching a new token on every call)
# ---------------------------------------------------------------------------

_token_cache: dict = {
    "token":      None,
    "expires_at": 0,
}


def _get_iam_token(api_key: str) -> str:
    """
    Exchange an IBM Cloud API key for a short-lived IAM bearer token.
    Caches the token for the duration of the session.

    Parameters
    ----------
    api_key : str
        IBM Cloud API key from environment variable IBM_API_KEY.

    Returns
    -------
    str — bearer token for Authorization header.

    Raises
    ------
    RuntimeError if the token request fails.
    """
    import time

    # Return cached token if still valid (tokens last ~1 hour)
    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    response = requests.post(
        IAM_TOKEN_URL,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type":    "urn:ibm:params:oauth:grant-type:apikey",
            "apikey":        api_key,
        },
        timeout=30,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"IBM IAM token request failed: {response.status_code} — {response.text[:200]}"
        )

    token_data = response.json()
    _token_cache["token"]      = token_data["access_token"]
    _token_cache["expires_at"] = time.time() + token_data.get("expires_in", 3600)
    return _token_cache["token"]


# ---------------------------------------------------------------------------
# PUBLIC — Check whether credentials are configured
# ---------------------------------------------------------------------------

def granite_available() -> bool:
    """
    Return True if IBM Granite credentials are present in environment variables.
    Does NOT make a network call — just checks whether the variables are set.

    Use this to decide whether to use Granite or fall back to rule-based logic.
    """
    return bool(
        os.getenv("IBM_API_KEY")
        and os.getenv("IBM_PROJECT_ID")
        and os.getenv("IBM_REGION")
    )


# ---------------------------------------------------------------------------
# PUBLIC — Send a prompt to IBM Granite
# ---------------------------------------------------------------------------

def ask_granite(
    prompt: str,
    model: str = DEFAULT_MODEL,
    max_new_tokens: int = 512,
    temperature: float = 0.3,
) -> str:
    """
    Send a prompt to IBM Granite via watsonx.ai and return the generated text.

    Parameters
    ----------
    prompt         : str  — The instruction prompt to send.
    model          : str  — Granite model ID (default: granite-3-3-8b-instruct).
    max_new_tokens : int  — Maximum tokens to generate.
    temperature    : float — Sampling temperature (0.0–1.0; lower = more focused).

    Returns
    -------
    str — The generated text response from Granite.

    Raises
    ------
    EnvironmentError if credentials are not configured.
    RuntimeError     if the API call fails.
    """
    api_key    = os.getenv("IBM_API_KEY")
    project_id = os.getenv("IBM_PROJECT_ID")
    region     = os.getenv("IBM_REGION", "https://us-south.ml.cloud.ibm.com").rstrip("/")

    if not api_key or not project_id:
        raise EnvironmentError(
            "IBM_API_KEY and IBM_PROJECT_ID must be set in your .env file. "
            "See .env.example for the template."
        )

    # Get a valid bearer token
    token = _get_iam_token(api_key)

    # Build the inference URL
    url = INFERENCE_ENDPOINT.format(region=region)

    # Build the request payload
    payload = {
        "model_id":  model,
        "project_id": project_id,
        "input":     prompt,
        "parameters": {
            "max_new_tokens":     max_new_tokens,
            "temperature":        temperature,
            "top_p":              DEFAULT_PARAMS["top_p"],
            "repetition_penalty": DEFAULT_PARAMS["repetition_penalty"],
        },
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type":  "application/json",
        "Accept":        "application/json",
    }

    response = requests.post(url, headers=headers, json=payload, timeout=60)

    if response.status_code != 200:
        raise RuntimeError(
            f"watsonx.ai inference failed: {response.status_code} — {response.text[:300]}"
        )

    result = response.json()

    # Extract generated text from the response structure
    try:
        generated_text = result["results"][0]["generated_text"].strip()
    except (KeyError, IndexError) as e:
        raise RuntimeError(
            f"Unexpected watsonx.ai response format: {e}\nResponse: {result}"
        )

    return generated_text


# ---------------------------------------------------------------------------
# PROMPT TEMPLATES
# Used by Market Sentiment Agent and Investment Report Agent
# ---------------------------------------------------------------------------

def sentiment_prompt(symbol: str, headlines: list) -> str:
    """Build a structured prompt for news sentiment analysis."""
    formatted_headlines = "\n".join(f"- {h}" for h in headlines)
    return f"""You are a financial analyst assistant. Analyse the following news headlines about {symbol} and provide:
1. Overall sentiment: POSITIVE, NEGATIVE, NEUTRAL, or MIXED
2. A one-sentence explanation of the dominant theme
3. Any key risks or opportunities mentioned

Headlines:
{formatted_headlines}

Respond concisely in plain English. Do not invent facts not present in the headlines."""


def interpretation_prompt(symbol: str, metrics: dict) -> str:
    """Build a structured prompt for financial metrics interpretation."""
    lines = "\n".join(f"- {k}: {v}" for k, v in metrics.items() if v is not None)
    return f"""You are a financial analyst. Given the following financial metrics for {symbol}, provide a brief, plain-English interpretation (3-5 sentences). Focus on what the numbers mean for the company's financial health. Do not give investment advice or predict stock prices.

Financial metrics:
{lines}

Keep your response factual, evidence-based and clearly qualified."""

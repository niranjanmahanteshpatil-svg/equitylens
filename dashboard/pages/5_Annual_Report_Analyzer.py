"""
dashboard/pages/5_Annual_Report_Analyzer.py
Gemini-powered annual report PDF analysis.
"""

import json
import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st

from core.gemini import (
    DOCUMENT_MODEL,
    gemini_available,
    gemini_model_info,
    analyze_document,
)


st.set_page_config(
    page_title="Annual Report Analyzer · EquityLens",
    page_icon="📄",
    layout="wide",
)

st.title("📄 Annual Report Analyzer")
st.markdown(
    "Upload a company annual report in PDF format. Gemini will extract stated "
    "financial information and create an evidence-linked report."
)
st.caption(
    "Educational document analysis only. Every amount should be checked against "
    "the original statement before use."
)
st.divider()

gemini_on = gemini_available()
if not gemini_on:
    st.warning(
        "Gemini is not configured. Add `GEMINI_API_KEY` to the project `.env` file "
        "without changing this page or adding the key to browser-facing code."
    )
    st.stop()

model_info = gemini_model_info()
st.success(
    f"Gemini ready · Document model: **{model_info['document_model']}**",
    icon="✅",
)

uploaded = st.file_uploader(
    "Annual report PDF",
    type=["pdf"],
    help="PDF only. Maximum 20 MB.",
)


ANNUAL_REPORT_PROMPT = """
You are an independent financial document analyst.

Read the uploaded company annual report and return one valid JSON object.
Do not invent values, page numbers, units, periods, or company information.

Rules:
- Use null for unavailable data.
- Use "not_found" only for a field that is absent from the document.
- Never represent unavailable data as zero.
- Preserve the reporting period and unit exactly as shown.
- Distinguish consolidated and standalone statements.
- Every financial figure must include page_number, statement_name or section,
  and the exact supporting text.
- If page numbers are printed in the PDF but not detectable, use null.

Return this exact top-level JSON shape:
{
  "company_overview": {
    "company_name": null,
    "industry": null,
    "fiscal_year": null,
    "statement_basis": null
  },
  "business_model": null,
  "financial_performance": {
    "revenue": [],
    "operating_profit": [],
    "net_profit": []
  },
  "balance_sheet": {
    "total_assets": [],
    "total_liabilities": [],
    "borrowings_debt": [],
    "total_equity": []
  },
  "cash_flow": {
    "operating_cash_flow": [],
    "capital_expenditure": [],
    "free_cash_flow": [],
    "other_information": []
  },
  "management_commentary": [],
  "risk_factors": [],
  "growth_opportunities": [],
  "important_developments": [],
  "important_observations": [],
  "source_status": {
    "verified_in_document": [],
    "not_found": [],
    "uncertain": []
  }
}

For each figure item, use:
{
  "value": "exact value",
  "unit": "exact unit or null",
  "period": "exact reporting period",
  "statement_basis": "consolidated or standalone or not stated",
  "statement_name": "exact statement or section name",
  "page_number": null,
  "supporting_text": "brief exact extract"
}

Text fields should be factual summaries of statements appearing in the report.
Do not provide investment advice or recommendations.
"""


def _parse_json(text: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _render_figure_list(title: str, items):
    st.markdown(f"#### {title}")
    if not items:
        st.caption("Not found in document.")
        return

    rows = []
    for item in items:
        if isinstance(item, dict):
            rows.append({
                "Value": item.get("value"),
                "Unit": item.get("unit"),
                "Period": item.get("period"),
                "Basis": item.get("statement_basis"),
                "Statement": item.get("statement_name"),
                "Page": item.get("page_number"),
                "Supporting text": item.get("supporting_text"),
            })
        else:
            rows.append({"Supporting text": str(item)})

    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)


if uploaded:
    if uploaded.size > 20 * 1024 * 1024:
        st.error("The PDF exceeds the 20 MB limit.")
        st.stop()

    st.caption(f"Selected document: **{uploaded.name}** · {uploaded.size:,} bytes")

    if st.button("Analyze annual report", type="primary", use_container_width=True):
        suffix = os.path.splitext(uploaded.name)[1].lower() or ".pdf"
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix=suffix,
                delete=False,
            ) as temp_file:
                temp_file.write(uploaded.getvalue())
                temp_path = temp_file.name

            with st.status("Gemini is analyzing the annual report...", expanded=True) as status:
                st.write("Uploading document securely")
                result = analyze_document(
                    file_path=temp_path,
                    prompt=ANNUAL_REPORT_PROMPT,
                    model=DOCUMENT_MODEL,
                    max_tokens=8192,
                )
                if result["success"]:
                    status.update(
                        label="Document analysis complete",
                        state="complete",
                    )
                else:
                    status.update(
                        label="Document analysis failed",
                        state="error",
                    )

            st.session_state.annual_report_result = result
        except Exception as exc:
            st.session_state.annual_report_result = {
                "success": False,
                "error": f"Unexpected application error: {exc}",
                "text": "",
                "model_used": DOCUMENT_MODEL,
            }
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)

result = st.session_state.get("annual_report_result")

if result:
    st.divider()
    if not result.get("success"):
        st.error(result.get("error") or "Gemini could not process the document.")
    else:
        parsed = _parse_json(result.get("text", ""))
        if parsed is None:
            st.error(
                "Gemini returned text that could not be parsed as the required "
                "JSON report."
            )
            with st.expander("Raw Gemini response"):
                st.code(result.get("text", ""), language="text")
        else:
            company = parsed.get("company_overview") or {}
            st.subheader(
                company.get("company_name")
                or "Company name not found in document"
            )

            c1, c2, c3 = st.columns(3)
            c1.metric("Industry", company.get("industry") or "Not found")
            c2.metric("Fiscal year", company.get("fiscal_year") or "Not found")
            c3.metric(
                "Statement basis",
                company.get("statement_basis") or "Not stated",
            )

            overview_tab, finance_tab, narrative_tab, sources_tab = st.tabs([
                "Company & Business",
                "Financial Statements",
                "Management & Risks",
                "Evidence & Export",
            ])

            with overview_tab:
                st.markdown("### Company Overview")
                st.write(company)
                st.markdown("### Business Model")
                st.write(parsed.get("business_model") or "Not found in document.")

            with finance_tab:
                performance = parsed.get("financial_performance") or {}
                _render_figure_list("Revenue", performance.get("revenue", []))
                _render_figure_list(
                    "Operating profit",
                    performance.get("operating_profit", []),
                )
                _render_figure_list(
                    "Net profit",
                    performance.get("net_profit", []),
                )

                balance = parsed.get("balance_sheet") or {}
                st.markdown("## Balance Sheet")
                _render_figure_list(
                    "Total assets",
                    balance.get("total_assets", []),
                )
                _render_figure_list(
                    "Total liabilities",
                    balance.get("total_liabilities", []),
                )
                _render_figure_list(
                    "Borrowings and debt",
                    balance.get("borrowings_debt", []),
                )
                _render_figure_list(
                    "Total equity",
                    balance.get("total_equity", []),
                )

                cash = parsed.get("cash_flow") or {}
                st.markdown("## Cash Flow")
                _render_figure_list(
                    "Operating cash flow",
                    cash.get("operating_cash_flow", []),
                )
                _render_figure_list(
                    "Capital expenditure",
                    cash.get("capital_expenditure", []),
                )
                _render_figure_list(
                    "Free cash flow",
                    cash.get("free_cash_flow", []),
                )
                other_cash = cash.get("other_information", [])
                if other_cash:
                    st.markdown("#### Other cash-flow information")
                    for item in other_cash:
                        st.markdown(f"- {item}")

            with narrative_tab:
                for title, key in [
                    ("Management Commentary", "management_commentary"),
                    ("Risk Factors", "risk_factors"),
                    ("Growth Opportunities", "growth_opportunities"),
                    ("Important Developments", "important_developments"),
                    ("Important Observations", "important_observations"),
                ]:
                    st.markdown(f"### {title}")
                    values = parsed.get(key, [])
                    if values:
                        for value in values:
                            st.markdown(
                                f"- {value}"
                                if isinstance(value, str)
                                else f"- {json.dumps(value, ensure_ascii=False)}"
                            )
                    else:
                        st.caption("Not found in document.")

            with sources_tab:
                st.markdown("### Source Status")
                st.write(parsed.get("source_status") or {})
                st.markdown("### Processing Metadata")
                st.write({
                    "model_used": result.get("model_used"),
                    "latency_ms": result.get("latency_ms"),
                    "usage": result.get("usage", {}),
                })
                st.download_button(
                    "Download JSON report",
                    data=json.dumps(parsed, ensure_ascii=False, indent=2),
                    file_name="equitylens_annual_report.json",
                    mime="application/json",
                    use_container_width=True,
                )

    st.caption(
        "Document upload cleanup is handled after Gemini processing. "
        "Gemini Files API references are deleted by the service after analysis."
    )

st.divider()
st.caption(
    "⚠️ This page provides educational document intelligence only. "
    "It does not verify every statement or constitute investment advice."
)

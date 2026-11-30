"""Fictional sample output, so the interfaces can be tried without an API key."""
from .schemas import CompanyReport


def demo_result() -> dict:
    report = CompanyReport.model_validate({
        "company_name": "Example Corp (fictional demo)",
        "identification_note": "DEMO DATA. This company is invented and no web search was run.",
        "overview": [{"text": "Example Corp is an imaginary logistics software firm.",
                      "source_ids": [1]}],
        "business": [{"text": "It sells subscription route-planning software to delivery fleets.",
                      "source_ids": [2]}],
        "challenges": [{"text": "Inference: manual support could slow growth.",
                        "source_ids": []}],
        "ai_opportunities": [{
            "title": "Support ticket assistant",
            "description": "Draft replies from the help centre for an agent to review.",
            "addresses": "Manual support workload", "impact": "Medium"}],
        "pitch": "Hello Example Corp team,\n\nThis is a sample pitch for the demo. Would you be "
                 "open to a short discovery call about your support workflow?\n\n[Your name]",
    })
    return {"demo": True, "report": report.model_dump(),
            "sources": [{"id": 1, "title": "Sample source one", "url": "https://example.com/1"},
                        {"id": 2, "title": "Sample source two", "url": "https://example.com/2"}],
            "queries": [], "warnings": [],
            "usage": {"input_tokens": 0, "output_tokens": 0, "searches": 0}}

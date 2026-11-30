"""Two-stage orchestration: research with web search, then a structured report.

They are separate calls because web search adds citations, and the API does not allow
citations together with a fixed JSON output format.
"""
import re

import anthropic
from pydantic import ValidationError

from . import config
from .prompts import RESEARCH_SYSTEM, SYNTHESIS_SYSTEM, research_request, synthesis_request
from .schemas import CompanyReport


class AgentError(Exception):
    """A problem that can be shown to the user."""


def clean_input(value: str, label: str, limit: int, required: bool = False) -> str:
    value = re.sub(r"[\x00-\x1f\x7f]+", " ", value or "").strip()
    if required and len(value) < 2:
        raise AgentError(f"{label} must be at least 2 characters.")
    if len(value) > limit:
        raise AgentError(f"{label} must be at most {limit} characters.")
    return value


def _output_config(**extra) -> dict:
    if config.EFFORT:
        extra["effort"] = config.EFFORT
    return extra


def _call(client, **kwargs):
    """One API request, with errors turned into readable messages."""
    try:
        response = client.messages.create(model=config.MODEL, max_tokens=config.MAX_TOKENS,
                                          **kwargs)
    except anthropic.AuthenticationError as exc:
        raise AgentError("The API key was rejected. Check ANTHROPIC_API_KEY.") from exc
    except anthropic.RateLimitError as exc:
        raise AgentError("Rate limit reached. Wait a minute and try again.") from exc
    except anthropic.APIStatusError as exc:
        raise AgentError(f"API error {exc.status_code}: {exc.message}") from exc
    except anthropic.APIConnectionError as exc:
        raise AgentError("Could not reach the API. Check your internet connection.") from exc
    if response.stop_reason == "refusal":
        raise AgentError("The model declined this request.")
    return response


def research(client, company: str, website: str = "", progress=lambda message: None) -> dict:
    """Stage 1. Returns research notes with numbered sources."""
    messages = [{"role": "user", "content": research_request(company, website)}]
    tools = [{"type": "web_search_20250305", "name": "web_search",
              "max_uses": config.MAX_SEARCHES}]
    notes, sources, queries, errors, warnings = [], {}, [], [], []
    usage = {"input_tokens": 0, "output_tokens": 0, "searches": 0}

    for _ in range(config.MAX_CONTINUATIONS + 1):
        response = _call(client, system=RESEARCH_SYSTEM, messages=messages, tools=tools,
                         **({"output_config": _output_config()} if config.EFFORT else {}))
        _add_usage(usage, response)

        for block in response.content:
            if block.type == "text":
                text = block.text
                markers = []
                for citation in block.citations or []:
                    url = getattr(citation, "url", None)
                    if not url or not url.lower().startswith(("http://", "https://")):
                        continue
                    if url not in sources:
                        sources[url] = {"id": len(sources) + 1, "url": url,
                                        "title": citation.title or url}
                    marker = f"[{sources[url]['id']}]"
                    if marker not in markers:
                        markers.append(marker)
                notes.append(text + "".join(markers))
            elif block.type == "server_tool_use" and block.name == "web_search":
                query = str(block.input.get("query", ""))
                queries.append(query)
                progress(f"Searched: {query}")
            elif block.type == "web_search_tool_result" and not isinstance(block.content, list):
                errors.append(block.content.error_code)

        if response.stop_reason != "pause_turn":
            if response.stop_reason == "max_tokens":
                warnings.append("Research was cut off by the length limit.")
            break
        # A long turn was paused: send it back unchanged so it can continue.
        messages.append({"role": "assistant", "content": response.content})
    else:
        warnings.append("Research stopped after the maximum number of continuations.")

    if not sources:
        detail = f" Search errors: {', '.join(sorted(set(errors)))}." if errors else ""
        raise AgentError("No cited web information was found, so no report was written. "
                         "Check the company name or add its website." + detail)
    if errors:
        warnings.append(f"Some searches failed: {', '.join(sorted(set(errors)))}.")
    return {"notes": "".join(notes), "sources": list(sources.values()),
            "queries": queries, "warnings": warnings, "usage": usage}


def synthesize(client, company: str, offering: str, found: dict) -> CompanyReport:
    """Stage 2. Turn the notes into a validated report."""
    source_list = "\n".join(f"[{s['id']}] {s['title']} - {s['url']}" for s in found["sources"])
    notes = f"{found['notes']}\n\nSources:\n{source_list}"
    schema = anthropic.transform_schema(CompanyReport)
    response = _call(
        client, system=SYNTHESIS_SYSTEM,
        messages=[{"role": "user", "content": synthesis_request(company, offering, notes)}],
        output_config=_output_config(format={"type": "json_schema", "schema": schema}))
    _add_usage(found["usage"], response)
    if response.stop_reason == "max_tokens":
        raise AgentError("The report was cut off by the length limit. Try again.")
    text = "".join(b.text for b in response.content if b.type == "text")
    try:
        report = CompanyReport.model_validate_json(text)
    except ValidationError as exc:
        raise AgentError("The model returned an incomplete report. Try again.") from exc

    # Drop any source number that does not exist.
    known = {s["id"] for s in found["sources"]}
    for finding in report.overview + report.business + report.challenges:
        finding.source_ids = sorted(set(finding.source_ids) & known)
    return report


def _add_usage(total: dict, response) -> None:
    usage = response.usage
    total["input_tokens"] += usage.input_tokens
    total["output_tokens"] += usage.output_tokens
    server = getattr(usage, "server_tool_use", None)
    if server:
        total["searches"] += server.web_search_requests


def generate_report(company: str, website: str = "", offering: str = "", client=None,
                    progress=lambda message: None) -> dict:
    """Run the whole agent and return a plain dictionary."""
    company = clean_input(company, "Company name", 100, required=True)
    website = clean_input(website, "Website", 200)
    offering = clean_input(offering, "Your offering", 600)

    if client is None:
        if config.demo_mode():
            from .demo import demo_result
            progress("Demo mode: returning fictional sample data")
            return demo_result()
        try:
            client = anthropic.Anthropic(timeout=600)
            if not (client.api_key or client.auth_token):
                raise AgentError("No API key found. Add ANTHROPIC_API_KEY to your .env file, "
                                 "or set DEMO_MODE=1 to see a sample.")
        except anthropic.AnthropicError as exc:
            raise AgentError(f"Could not set up the API client: {exc}") from exc

    progress("Researching the web...")
    found = research(client, company, website, progress)
    progress("Writing the report...")
    report = synthesize(client, company, offering, found)
    return {"demo": False, "report": report.model_dump(), "sources": found["sources"],
            "queries": found["queries"], "warnings": found["warnings"],
            "usage": found["usage"]}

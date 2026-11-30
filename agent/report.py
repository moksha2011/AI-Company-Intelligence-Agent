"""Format a report as Markdown for display and download."""
import re
from urllib.parse import quote


def escape(text: str) -> str:
    """Show model and web text literally, so it cannot add links, images or HTML."""
    text = re.sub(r"([\\`*_{}\[\]<>()#+!|~$-])", r"\\\1", str(text))
    return text.replace("://", "\\://")


def _link(source: dict) -> str:
    url = quote(source["url"], safe=":/?&=#%@+,;.-_~!*'")
    return f"[{source['id']}] [{escape(source['title'])}]({url})"


def to_markdown(result: dict) -> str:
    report = result["report"]
    lines = [f"# {escape(report['company_name'])}", ""]
    if result.get("demo"):
        lines += ["**DEMO MODE: fictional sample data**", ""]
    lines += [f"*{escape(report['identification_note'])}*", ""]
    lines += [f"> {escape(w)}" for w in result.get("warnings", [])]

    for key, title in [("overview", "Company overview"), ("business", "Business information"),
                       ("challenges", "Challenges")]:
        lines += ["", f"## {title}", ""]
        for item in report[key]:
            refs = " ".join(f"\\[{i}\\]" for i in item["source_ids"]) or "*(no direct source)*"
            lines.append(f"- {escape(item['text'])} {refs}")

    lines += ["", "## AI opportunities (suggestions)", ""]
    for item in report["ai_opportunities"]:
        lines.append(f"- **{escape(item['title'])}** ({item['impact']} impact): "
                     f"{escape(item['description'])} Addresses: {escape(item['addresses'])}")

    pitch = "  \n".join(escape(line) for line in report["pitch"].split("\n"))
    lines += ["", "## Personalized pitch", "", pitch, "", "## Sources", ""]
    lines += [f"- {_link(s)}" for s in result["sources"]]
    return "\n".join(lines) + "\n"

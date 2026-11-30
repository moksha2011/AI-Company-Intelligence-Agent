"""Command line:  python cli.py "Company name" --offering "What you sell" """
import argparse
from pathlib import Path

from agent import AgentError, generate_report, to_markdown


def main():
    parser = argparse.ArgumentParser(description="Generate a company intelligence report")
    parser.add_argument("company")
    parser.add_argument("--website", default="")
    parser.add_argument("--offering", default="")
    parser.add_argument("--out", default="report.md")
    args = parser.parse_args()
    try:
        result = generate_report(args.company, args.website, args.offering, progress=print)
    except AgentError as exc:
        raise SystemExit(f"Error: {exc}")
    Path(args.out).write_text(to_markdown(result), encoding="utf-8")
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()

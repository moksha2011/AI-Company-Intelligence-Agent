# AI Company Intelligence Agent

Give it a company name. It searches the web with the Anthropic API and produces a structured report:
company overview, business information, challenges, AI opportunities and a personalized pitch.

## How it works

    company name
        -> Stage 1, research: Claude + web search tool, cited notes
        -> Stage 2, synthesis: notes -> JSON matching a fixed schema
        -> validation -> Streamlit app, JavaScript app or command line

Two calls are needed because web search returns citations, which the API does not allow together
with a JSON output format. Long research turns (`pause_turn`) are continued automatically. If no
cited information is found, no report is written.

## Setup (Python 3.10 or newer)

    python -m venv venv
    venv\Scripts\activate          # Windows
    source venv/bin/activate       # macOS / Linux
    pip install -r requirements.txt

Copy `.env.example` to `.env` and add an API key from https://platform.claude.com.
API use is billed separately from a Claude chat subscription. Web search costs USD 10 per
1,000 searches plus token costs. `MAX_SEARCHES` limits searches per research turn.

To try the interfaces without a key, put `DEMO_MODE=1` in `.env` (fictional sample data).

## Run

    streamlit run streamlit_app.py          # Python interface, http://localhost:8501
    uvicorn api:app                         # JavaScript interface, http://127.0.0.1:8000
    python cli.py "Company name"            # command line
    python -m pytest                        # offline tests, nothing is billed

## Structure

    agent/orchestrator.py   the two stages, errors, sources
    agent/prompts.py        instructions for each stage
    agent/schemas.py        report structure
    agent/report.py         Markdown output
    agent/config.py         settings
    api.py                  backend for the web page
    web/                    HTML, CSS and vanilla JavaScript
    streamlit_app.py        Streamlit interface

## Security and limitations

- The API key stays in Python. The browser never receives it.
- No login or rate limiting. Run locally; do not expose it publicly as is, or others can spend
  your credit.
- Web pages can be wrong, outdated or written to mislead the model. Check sources before use.
- Source numbers are checked to exist, not to prove that the page supports the sentence.
- AI opportunities and the pitch are suggestions for a person to review before sending.

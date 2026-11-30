"""Backend for the JavaScript interface. The API key stays on the server.

Run with:  uvicorn api:app
"""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from agent import AgentError, generate_report, to_markdown
from agent.config import demo_mode

app = FastAPI(title="Company Intelligence Agent")
# Only accept requests addressed to this computer (guards against DNS rebinding).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company: str = Field(..., max_length=100)
    website: str = Field("", max_length=200)
    offering: str = Field("", max_length=600)


@app.get("/api/config")
def settings():
    return {"demo": demo_mode()}


@app.post("/api/report")
def report(body: ReportRequest):  # plain def: runs in a thread, server stays responsive
    try:
        result = generate_report(body.company, body.website, body.offering)
    except AgentError as exc:
        raise HTTPException(400, str(exc))
    return {**result, "markdown": to_markdown(result)}


# Must come last so it does not hide the API routes.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True), name="web")

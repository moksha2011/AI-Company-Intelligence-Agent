"""The structure every report must follow."""
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Finding(Strict):
    text: str
    source_ids: list[int]  # empty means it is an inference, not a sourced fact


class Opportunity(Strict):
    title: str
    description: str
    addresses: str
    impact: Literal["High", "Medium", "Low"]


class CompanyReport(Strict):
    company_name: str
    identification_note: str
    overview: list[Finding]
    business: list[Finding]
    challenges: list[Finding]
    ai_opportunities: list[Opportunity]
    pitch: str

from typing import Literal
from pydantic import BaseModel, Field

class CampaignCreate(BaseModel):
    workspace: Literal["joker_growth", "joker_agency"]
    name: str = Field(min_length=3, max_length=160)
    objective: Literal["OUTCOME_LEADS", "OUTCOME_SALES", "OUTCOME_TRAFFIC", "OUTCOME_ENGAGEMENT"]
    daily_budget_minor: int = Field(gt=0, le=10_000_000)
    currency: Literal["PLN"] = "PLN"
    platforms: list[Literal["facebook", "instagram"]] = Field(min_length=1)
    crm_lead_id: str | None = Field(default=None, max_length=128)

class ApprovalRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)

class ApprovalDecision(BaseModel):
    approved: bool
    actor: str = Field(min_length=2, max_length=120)
    max_daily_budget_minor: int = Field(gt=0, le=10_000_000)
    note: str = Field(min_length=3, max_length=500)

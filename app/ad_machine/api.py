from fastapi import APIRouter, HTTPException, Query
from app.ad_machine.schemas import CampaignCreate, ApprovalRequest, ApprovalDecision
from app.ad_machine.service import CampaignError, CampaignService
router=APIRouter(prefix="/api/v1/ad-machine",tags=["JOKER AD MACHINE"])
service=CampaignService()
@router.post("/campaigns",status_code=201)
def create_campaign(payload:CampaignCreate): return service.create(payload)
@router.get("/campaigns")
def list_campaigns(limit:int=Query(default=50,ge=1,le=100)): return {"items":service.list(limit),"limit":limit}
@router.get("/campaigns/{campaign_id}")
def get_campaign(campaign_id:str):
    item=service.get(campaign_id)
    if not item: raise HTTPException(404,"Campaign not found")
    return item
@router.post("/campaigns/{campaign_id}/submit-approval")
def submit_approval(campaign_id:str,payload:ApprovalRequest):
    try: return service.request_approval(campaign_id,payload.reason)
    except CampaignError as exc: raise HTTPException(404 if str(exc)=="Campaign not found" else 409,str(exc)) from exc
@router.post("/campaigns/{campaign_id}/approval")
def decide_approval(campaign_id:str,payload:ApprovalDecision):
    try: return service.decide(campaign_id,payload.approved,payload.actor,payload.max_daily_budget_minor,payload.note)
    except CampaignError as exc: raise HTTPException(404 if str(exc)=="Campaign not found" else 409,str(exc)) from exc
@router.post("/campaigns/{campaign_id}/publish",status_code=501)
def publish_campaign(campaign_id:str):
    item=service.get(campaign_id)
    if not item: raise HTTPException(404,"Campaign not found")
    if item["status"]!="approved": raise HTTPException(409,"Human approval is required before publication")
    raise HTTPException(501,"Meta adapter is not configured; campaign has NOT been published")

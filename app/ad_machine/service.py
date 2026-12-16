import json, os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path

class CampaignError(Exception):
    pass

class CampaignService:
    """Separate campaign store; CRM remains the source of customer records."""
    def __init__(self, database_path=None):
        self.database_path = database_path or os.getenv("JOKER_AD_MACHINE_DB", "./data/ad_machine.db")
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS ad_campaigns (id TEXT PRIMARY KEY, workspace TEXT NOT NULL, name TEXT NOT NULL, objective TEXT NOT NULL, daily_budget_minor INTEGER NOT NULL, currency TEXT NOT NULL, platforms_json TEXT NOT NULL, crm_lead_id TEXT, status TEXT NOT NULL, approval_requested_at TEXT, approved_by TEXT, created_at TEXT NOT NULL, audit_json TEXT NOT NULL DEFAULT '[]')")
    def _connect(self):
        db=sqlite3.connect(self.database_path, timeout=10); db.row_factory=sqlite3.Row; return db
    @staticmethod
    def _audit(row,event,actor="system",detail=None):
        events=json.loads(row["audit_json"]); events.append({"event":event,"actor":actor,"detail":detail or {},"at":datetime.now(timezone.utc).isoformat()}); return json.dumps(events)
    @staticmethod
    def _out(row):
        item=dict(row); item["platforms"]=json.loads(item.pop("platforms_json")); item.pop("audit_json",None); return item
    def create(self,data):
        now=datetime.now(timezone.utc).isoformat(); cid=str(uuid.uuid4())
        with self._connect() as db:
            db.execute("INSERT INTO ad_campaigns VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(cid,data.workspace,data.name,data.objective,data.daily_budget_minor,data.currency,json.dumps(data.platforms),data.crm_lead_id,"draft",None,None,now,json.dumps([{"event":"campaign.created","actor":"api","at":now}])))
            row=db.execute("SELECT * FROM ad_campaigns WHERE id=?",(cid,)).fetchone()
        return self._out(row)
    def get(self,cid):
        with self._connect() as db: row=db.execute("SELECT * FROM ad_campaigns WHERE id=?",(cid,)).fetchone()
        return self._out(row) if row else None
    def list(self,limit=50):
        with self._connect() as db: rows=db.execute("SELECT * FROM ad_campaigns ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [self._out(row) for row in rows]
    def request_approval(self,cid,reason):
        with self._connect() as db:
            row=db.execute("SELECT * FROM ad_campaigns WHERE id=?",(cid,)).fetchone()
            if not row: raise CampaignError("Campaign not found")
            if row["status"]!="draft": raise CampaignError("Only draft campaigns can request approval")
            now=datetime.now(timezone.utc).isoformat(); audit=self._audit(row,"approval.requested",detail={"reason":reason})
            db.execute("UPDATE ad_campaigns SET status='awaiting_approval',approval_requested_at=?,audit_json=? WHERE id=?",(now,audit,cid))
        return self.get(cid)
    def decide(self,cid,approved,actor,cap,note):
        with self._connect() as db:
            row=db.execute("SELECT * FROM ad_campaigns WHERE id=?",(cid,)).fetchone()
            if not row: raise CampaignError("Campaign not found")
            if row["status"]!="awaiting_approval": raise CampaignError("Campaign is not awaiting approval")
            if approved and row["daily_budget_minor"]>cap: raise CampaignError("Requested daily budget exceeds the approved cap")
            status="approved" if approved else "rejected"; audit=self._audit(row,"approval.decided",actor,{"approved":approved,"cap_minor":cap,"note":note})
            db.execute("UPDATE ad_campaigns SET status=?,approved_by=?,audit_json=? WHERE id=?",(status,actor if approved else None,audit,cid))
        return self.get(cid)

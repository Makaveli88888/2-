import tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from app.ad_machine.service import CampaignError, CampaignService
class CampaignServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.service=CampaignService(str(Path(self.tmp.name)/"ad.db"))
        self.payload=SimpleNamespace(workspace="joker_growth",name="JOKER AI lead test",objective="OUTCOME_LEADS",daily_budget_minor=5000,currency="PLN",platforms=["facebook","instagram"],crm_lead_id=None)
    def tearDown(self): self.tmp.cleanup()
    def test_approval_flow(self):
        c=self.service.create(self.payload); self.assertEqual(c["status"],"draft")
        self.assertEqual(self.service.request_approval(c["id"],"Test review")["status"],"awaiting_approval")
        self.assertEqual(self.service.decide(c["id"],True,"owner",5000,"Approved")["status"],"approved")
    def test_budget_cap(self):
        c=self.service.create(self.payload); self.service.request_approval(c["id"],"Review")
        with self.assertRaises(CampaignError): self.service.decide(c["id"],True,"owner",4999,"Too low")
    def test_rejection_is_terminal(self):
        c=self.service.create(self.payload); self.service.request_approval(c["id"],"Review")
        self.service.decide(c["id"],False,"owner",5000,"Rejected")
        with self.assertRaises(CampaignError): self.service.decide(c["id"],True,"owner",5000,"Retry")
if __name__=="__main__": unittest.main()

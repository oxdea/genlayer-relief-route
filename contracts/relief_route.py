# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import json
from genlayer import *

PRIORITIES = ("urgent", "high", "medium", "low", "ineligible")


class ReliefRoute(gl.Contract):
    campaigns: TreeMap[str, str]
    requests: TreeMap[str, str]
    campaign_count: u256
    request_count: u256

    def __init__(self):
        self.campaign_count = u256(0)
        self.request_count = u256(0)

    @gl.public.write
    def create_campaign(self, name: str, region: str, criteria: str, aid_types: str) -> str:
        name = name.strip()
        region = region.strip()
        criteria = criteria.strip()
        aid_types = aid_types.strip()
        if not (3 <= len(name) <= 90):
            raise gl.vm.UserError("name must be 3-90 characters")
        if not (2 <= len(region) <= 90):
            raise gl.vm.UserError("region must be 2-90 characters")
        if not (40 <= len(criteria) <= 2000):
            raise gl.vm.UserError("criteria must be 40-2000 characters")
        if not (3 <= len(aid_types) <= 500):
            raise gl.vm.UserError("aid_types must be 3-500 characters")
        campaign_id = str(int(self.campaign_count))
        self.campaigns[campaign_id] = json.dumps({
            "id": campaign_id, "name": name, "region": region,
            "criteria": criteria, "aid_types": aid_types,
            "request_ids": [], "creator": str(gl.message.sender_address),
        })
        self.campaign_count = u256(int(self.campaign_count) + 1)
        return campaign_id

    @gl.public.write
    def submit_request(self, campaign_id: str, household: str, need: str, evidence_url: str) -> str:
        if campaign_id not in self.campaigns:
            raise gl.vm.UserError("unknown campaign_id")
        household = household.strip()
        need = need.strip()
        evidence_url = evidence_url.strip()
        if not (3 <= len(household) <= 160):
            raise gl.vm.UserError("household must be 3-160 characters")
        if not (40 <= len(need) <= 2000):
            raise gl.vm.UserError("need must be 40-2000 characters")
        if evidence_url and not evidence_url.startswith("https://"):
            raise gl.vm.UserError("evidence_url must start with https://")
        campaign = json.loads(self.campaigns[campaign_id])
        criteria = campaign["criteria"]
        aid_types = campaign["aid_types"]
        region = campaign["region"]

        def assess() -> str:
            evidence = ""
            if evidence_url:
                try:
                    evidence = gl.nondet.web.render(evidence_url, mode="text")[:6000]
                except Exception:
                    evidence = "[evidence page could not be fetched]"
            prompt = (
                "You are triaging a humanitarian aid request for ReliefRoute. "
                "Judge ONLY against the campaign criteria below. Do not invent facts. "
                "If the request clearly falls outside the criteria or region, priority is ineligible. "
                "Urgent means immediate risk to life, shelter, water, food or essential medicine. "
                "Choose aid_package only from the listed aid types, or 'none'. "
                "Reply with ONLY JSON: {\"priority\": one of urgent|high|medium|low|ineligible, "
                "\"aid_package\": string, \"rationale\": string max 60 words, "
                "\"next_step\": string max 30 words}.\n\n"
                f"Region: {region}\nCriteria: {criteria}\nAid types: {aid_types}\n"
                f"Household: {household}\nNeed: {need}\nEvidence text: {evidence}"
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.prompt_non_comparative(
            assess,
            task="Triage the aid request against the stored campaign criteria.",
            criteria=(
                "The JSON priority must follow the campaign criteria and region; urgent requires "
                "immediate risk to life, shelter, water, food or essential medicine; aid_package must "
                "come from the listed aid types or be 'none'; rationale must cite facts from the "
                "request or evidence and invent nothing."
            ),
        )
        try:
            parsed = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        except Exception:
            raise gl.vm.UserError("assessment was not valid JSON")
        priority = str(parsed.get("priority", "")).strip().lower()
        if priority not in PRIORITIES:
            raise gl.vm.UserError("assessment priority invalid")
        request_id = str(int(self.request_count))
        record = {
            "id": request_id, "campaign_id": campaign_id, "household": household,
            "need": need, "evidence_url": evidence_url, "priority": priority,
            "eligible": priority != "ineligible",
            "aid_package": str(parsed.get("aid_package", "none"))[:200],
            "rationale": str(parsed.get("rationale", ""))[:600],
            "next_step": str(parsed.get("next_step", ""))[:300],
            "requester": str(gl.message.sender_address),
        }
        self.requests[request_id] = json.dumps(record)
        campaign["request_ids"].append(request_id)
        self.campaigns[campaign_id] = json.dumps(campaign)
        self.request_count = u256(int(self.request_count) + 1)
        return json.dumps(record)

    @gl.public.view
    def get_campaign(self, campaign_id: str) -> str:
        if campaign_id not in self.campaigns:
            raise gl.vm.UserError("unknown campaign_id")
        return self.campaigns[campaign_id]

    @gl.public.view
    def get_request(self, request_id: str) -> str:
        if request_id not in self.requests:
            raise gl.vm.UserError("unknown request_id")
        return self.requests[request_id]

    @gl.public.view
    def get_counts(self) -> str:
        return json.dumps({"campaigns": str(int(self.campaign_count)), "requests": str(int(self.request_count))})

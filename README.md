# ReliefRoute

Transparent humanitarian aid triage on GenLayer. An organizer stores campaign criteria on-chain; validators assess each household request against those exact criteria (optionally fetching an evidence page) and record priority (`urgent`/`high`/`medium`/`low`/`ineligible`), aid package, rationale and next step. IDs are allocated atomically inside the write that creates each record.

## Live demo

https://oxdea.github.io/genlayer-relief-route/

Click **Use funded test account**, create the pre-filled campaign, then submit the pre-filled request. Loading request `0` needs no wallet and shows the seeded urgent assessment.

## Deployment (studionet)

- Contract: `0x301adc0ecCd5B98950F27EB19d43439132144c53`
- Seeded on-chain: campaign `0`, request `0` (priority: urgent)
- Counts after seeding: campaigns 1, requests 1
- Network: GenLayer studionet

## Contract methods

- `create_campaign(name, region, criteria, aid_types)` → campaign id
- `submit_request(campaign_id, household, need, evidence_url)` → assessed record JSON
- `get_campaign(id)`, `get_request(id)`, `get_counts()` views

Source: `contracts/relief_route.py` · Frontend: `index.html` (genlayer-js, studionet)

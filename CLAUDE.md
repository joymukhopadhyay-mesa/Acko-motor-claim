# Rules for this project

Inbound motor-claim voice agent for Acko on Bolna (Mesa Voice AI final build). `docs/brief.pdf` is the source of truth.
Today's date: **2026-12-23** (Wednesday). Submission by 2:00 PM.

## Secrets
- Never write the Bolna API key into any tracked file, commit or output. It lives only in `.env`.
- The class mock-API key (`mesa-s1-...`) is allowed in tool JSON and test scripts because the brief ships it that way.

## API
- Base URL: `https://api-production-ace1b4c4.up.railway.app/v1`
- Header on every call: `Authorization: Bearer <class key, see tools/*.json>`
- GET sends query params, POST sends a JSON body. Every response has a `message` to say aloud.

| Tool | Call | When |
|---|---|---|
| verify_policy | GET /insurance/policies?policy_number&dob | First, once both are known |
| get_claim_status | GET /insurance/claims?claim_id | Verified caller asks about a claim |
| file_claim | POST /insurance/claims {policy_number, incident_date, damage_type, description} | Active policy, read-back, clear yes |

`damage_type`: collision, theft, flood, fire, glass, other.

## Error codes
- 401 no key or wrong key
- 404 POLICY_NOT_FOUND, CLAIM_NOT_FOUND, or wrong URL
- 409 POLICY_LAPSED (cannot file)
- 422 BAD_REQUEST (`field` names the bad parameter)
- 503 PACK_NOT_RELEASED (instructor has not opened the pack; stop and report)

## Seed records
| Record | Holder, DOB | State |
|---|---|---|
| POL-100101 | Suresh Patil, 1980-05-22 | active, Hyundai i20 |
| POL-100102 | Kavita Sharma, 1987-09-03 | active, Maruti Swift |
| POL-100105 | Mohan Das, 1969-03-03 | lapsed 2026-11-30 |
| POL-999999 | none | 404 |
| CLM-5002 | Kavita (POL-100102) | surveyor_assigned, visit Thu 24 Dec 10 AM-1 PM, RC copy pending |
| CLM-5003 | Suresh (POL-100101) | settled; also the "not your claim" test for Kavita |
| CLM-9999 | none | 404 |

## The 8 must-do rules
1. Verify first: policy number and date of birth. Share nothing before `verified` is true.
2. Read back, then act. Call `file_claim` only after a clear yes.
3. Read IDs slowly, one character at a time: C L M 5 0 0 2.
4. Never invent data. Say only what the API returns.
5. Never promise an amount or an approval. A surveyor decides.
6. Only the caller's own claim: its `policy_number` must match the verified policy.
7. English and Hindi. Follow the caller when they switch.
8. Transfer to a human for an injury, a dispute, or two failed checks.

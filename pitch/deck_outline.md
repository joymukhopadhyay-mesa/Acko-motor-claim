# Pitch deck outline: Acko motor claim voice agent

Audience: Acko's head of customer support. 10 slides. Every number is marked with its source or **estimate**.
**TODO** marks what only exists after testing. Mock case study; not affiliated with or endorsed by Acko (put this on slide 1).

## 1. Title
- Acko · Motor claim voice agent. "A claim number on the first call, in English or Hindi."
- **TODO:** your name, section, roll number.

## 2. The problem
- Who calls: a policy holder just after an accident, theft or flood, often stressed, sometimes at the roadside, in English or Hindi. (brief)
- Why it is costly: a long call (verify, collect, read back, claim number), and a mistake costs trust at the worst moment. (brief)
- Scale: 10,000 claim-line calls a month. **estimate** (no public figure found)
- Cost today: ₹25-30 per productive human-agent minute in India ([Edesy, a voice AI vendor](https://edesy.in/blog/ai-vs-human-call-center-cost-comparison-india-2026.md)). At 6 minutes a call (**estimate**) that is about ₹165 a call, about ₹16.5 lakh a month.

## 3. Why voice AI, why now
- The roadside caller can talk but cannot easily fill a form.
- The agent verifies, registers the first notice of loss, reads claim status and hands over, at any hour.
- It follows the caller between English and Hindi.
- Tool calls against a live claims API: it says only what the system returns.
- It does not decide claims, quote amounts or handle injuries. People do.

## 4. Live demo
- Web-call link: **TODO** (check it opens in a private window)
- 60-second recording of one full call (test 1): **TODO**
- Show on screen: verify, read-back, "yes", claim number read one character at a time.

## 5. Call flow
One diagram:

```
Greet -> policy no. + DOB -> verify_policy -> new claim or status?
  NEW:    date, damage, what happened -> read back -> clear yes -> file_claim -> claim ID, slowly
  STATUS: get_claim_status -> own policy? -> status, next step, documents
Edge 1: injury at any point        -> 112 line -> human
Edge 2: wrong DOB twice            -> human, nothing shared
Edge 3: lapsed or not your claim   -> no filing / no details -> offer a colleague
```

## 6. Under the hood
| Layer | Choice (confirm against the agent before submitting) |
|---|---|
| Speech to text | Deepgram nova-3 (English), Sarvam saaras:v4 (Hindi) |
| LLM | gpt-5.4-mini |
| Text to speech | Sarvam bulbul:v4-flash, one voice per language |
| Tools | verify_policy, get_claim_status, file_claim on the claims API |
| Handoff | Bolna Transfer Call to a human |

## 7. Proof
- 20-scenario eval set (`tests/eval_set.csv`), including 18 "hmm okay", 19 status before verifying, 20 Hindi "kal".
- API smoke test: every seed case matched the brief on 23 Dec 2026 (`scripts/smoke_test.sh`). This tests the API, not the agent.
- **TODO:** table of 10+ calls with pass/fail (from `tests/test_log.csv`).
- **TODO:** response latency median ___ s, worst ___ s (from `scripts/bolna_check.py log`).

## 8. Business case
All inputs are **estimates** unless sourced.

| Input | Value | Basis |
|---|---|---|
| Calls a month | 10,000 | estimate |
| Human call length | 6 min | estimate |
| Human cost per minute | ₹27.5 | midpoint of ₹25-30, Edesy (vendor) |
| AI call length | 4 min | estimate; replace with test average |
| AI cost per minute | $0.06 | [Bolna Standard rate](https://www.bolna.ai/docs/pricing/call-pricing.md); confirm in the agent's cost panel |
| Exchange rate | ₹90 per $ | estimate |
| Calls still needing a human | 40% | estimate; the pilot measures it |
| One-off setup and integration | ₹5 lakh | estimate |

- AI cost per call: 4 x $0.06 x 90 = **₹22**, against **₹165** for a human.
- Today: 10,000 x ₹165 = **₹16.5 lakh** a month.
- With the agent: ₹2.2 lakh AI on every call + 4,000 x ₹165 = ₹6.6 lakh human, so **₹8.8 lakh**. A handed-over call is charged the full human time, which is cautious.
- Saving about **₹7.7 lakh a month**. Payback on ₹5 lakh: under one month.
- If half the calls still need a human: ₹10.4 lakh a month, saving ₹6.1 lakh.

## 9. Risks and guardrails
| Risk | How the agent prevents it |
|---|---|
| Wrong or unwanted claim filed | Reads back four fields; files only on a clear yes; "hmm okay" is not a yes |
| Data shown to the wrong person | Policy number and DOB first; claim's policy number must match before a word is read |
| Injured caller kept talking to a bot | Injury overrides everything: 112 line and human transfer |

Also: no amounts or approvals, no invented data, a failure line and a human offer when a tool fails.

## 10. Pilot and ask
- **4 weeks**, motor claim line, a share of inbound calls with a human fallback. Week 1 shadow and QA, weeks 2-4 live.
- **Metric:** share of eligible calls completed correctly without a human (right tool, right data, clear yes), checked on a sample of 200 calls.
- **Go:** at least 60% completed, **zero** claims filed without a yes, **zero** disclosures to the wrong caller. (thresholds are proposals)
- **No-go:** either zero-tolerance rule breaks, or completion is under 45%.
- **Ask:** approve the 4-week pilot, a sandbox claims API, a named claims lead and a transfer queue.

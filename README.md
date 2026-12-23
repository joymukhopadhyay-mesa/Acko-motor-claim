# Acko motor claim voice agent

Mesa School Voice AI final build, 23 December 2026. A case study with a mock API and mock data; not affiliated with or endorsed by Acko.

## Use case
A policy holder calls the claim line after an accident, theft or flood, often stressed, in English or Hindi. The agent verifies them, then registers a new claim or reads the status of an existing one, and hands over to a human when needed.

## How it works
Bolna voice agent: speech to text, LLM with the prompt in `prompt/`, text to speech, and tools.

1. Greet and follow the caller's language (English or Hindi).
2. Verify with policy number and date of birth. Nothing is shared before that.
3. New claim: collect date and what happened, read back four details, file only after a clear yes.
4. Status: check the claim belongs to the verified policy before reading it.
5. Transfer for an injury, a dispute, two failed checks or a request for a human.

The agent never promises an amount or approval and never invents data.

## Tools
| Tool | Call | File |
|---|---|---|
| verify_policy | GET /v1/insurance/policies | `tools/verify_policy.json` |
| get_claim_status | GET /v1/insurance/claims | `tools/get_claim_status.json` |
| file_claim | POST /v1/insurance/claims | `tools/file_claim.json` |
| Transfer Call | Bolna built-in | `tools/transfer_call.md` |

The key inside the tool JSON is the class mock-API key, shipped that way in the brief. The Bolna API key is never stored in this repo.

## How to test
API smoke test (bash):

```
bash scripts/smoke_test.sh
```

Add `--file-claim` to also register one claim for POL-100101.

Agent tests: `tests/eval_set.csv` has 20 scenarios. Results go in `tests/test_log.csv` with latency and the Bolna execution ID.

## Links
- Bolna Agent ID: f3e3f249-2a70-4879-a612-4faefabd4252
- Web-call link: _to add_
- Pitch deck: [pitch/deck.pdf](pitch/deck.pdf)

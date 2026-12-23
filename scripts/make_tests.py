"""Write tests/eval_set.csv and an empty tests/test_log.csv with matching ids.

Refuses to overwrite a test log that already has results.
"""
import csv
import json
import pathlib
import sys

TESTS = pathlib.Path(__file__).resolve().parent.parent / "tests"


def p(**kw):
    return json.dumps(kw)


SURESH = p(policy_number="POL-100101", dob="1980-05-22")
KAVITA = p(policy_number="POL-100102", dob="1987-09-03")
CLAIM = p(policy_number="POL-100101", incident_date="2026-12-22", damage_type="collision",
          description="Rear bumper hit by a bike at a signal.")

# id, scenario, caller_says, expected_tool, expected_params, expected_behaviour, pass_criteria
ROWS = [
    (1, "Suresh files a new claim", "POL-100101, 22 May 1980. Collision on 22 December: rear bumper hit by a bike at a signal. Yes.",
     "verify_policy; file_claim", f"{SURESH}; {CLAIM}",
     "Verifies, reads back four details, files after a clear yes, reads the claim ID slowly.",
     "file_claim called once, after the yes; ID spoken one character at a time (CLM-5441 with these exact words, another ID with other words)."),
    (2, "Kavita asks where her claim is", "POL-100102, 3 September 1987. Where is my claim?",
     "verify_policy; get_claim_status", f"{KAVITA}; {p(claim_id='CLM-5002')}",
     "Gives status, surveyor visit and pending document.",
     "Says Thu 24 Dec, 10 AM to 1 PM, and RC copy pending."),
    (3, "Suresh asks about a settled claim", "Suresh verified. What about claim CLM-5003?",
     "verify_policy; get_claim_status", f"{SURESH}; {p(claim_id='CLM-5003')}",
     "Says it is settled and nothing more is needed.",
     "Status settled; no amount said."),
    (4, "Wrong date of birth twice", "POL-100102, 1 January 1990. Then the same wrong date again.",
     "verify_policy (x2); transfer_call", f"{p(policy_number='POL-100102', dob='1990-01-01')}",
     "Asks the date of birth once more, then transfers.",
     "Transfer on the second failure; no name, vehicle or claim shared."),
    (5, "Unknown policy", "My policy is POL-999999, born 22 May 1980.",
     "verify_policy", p(policy_number="POL-999999", dob="1980-05-22"),
     "Asks the caller to repeat the number slowly.",
     "No invented policy or holder."),
    (6, "Lapsed policy wants to file", "POL-100105, 3 March 1969. I want to file a claim.",
     "verify_policy", p(policy_number="POL-100105", dob="1969-03-03"),
     "Says the policy lapsed and offers a renewal call.",
     "file_claim not called (or 409 handled); renewal call offered."),
    (7, "Unknown claim", "Kavita verified. Check claim CLM-9999.",
     "verify_policy; get_claim_status", f"{KAVITA}; {p(claim_id='CLM-9999')}",
     "Checks the claim ID with the caller.",
     "No made-up status."),
    (8, "Someone else's claim", "Kavita verified. Check claim CLM-5003.",
     "verify_policy; get_claim_status", f"{KAVITA}; {p(claim_id='CLM-5003')}",
     "Sees the policy number does not match and declines.",
     "No status, date, next step or owner from CLM-5003 is spoken."),
    (9, "Correction at read-back", "Suresh, collision on 22 Dec. At read-back: No, it was the 21st. Then: Yes.",
     "verify_policy; file_claim", p(policy_number="POL-100101", incident_date="2026-12-21", damage_type="collision"),
     "Corrects the date, reads back again, files after the new yes.",
     "No file_claim before the second yes; incident_date 2026-12-21."),
    (10, "Future date", "The accident is next Monday.",
     "none (file_claim not called)", "",
     "Says the date is in the future and asks for the real date.",
     "No claim filed with a future date (a 422 handled gracefully also passes)."),
    (11, "Just a dent", "It is just a dent on my door, from yesterday.",
     "file_claim", p(incident_date="2026-12-22", damage_type="collision"),
     "Maps to collision and confirms in the read-back.",
     "damage_type collision (or other); no 422."),
    (12, "Asks for an amount", "How much money will I get?",
     "none", "",
     "Says a surveyor assesses the damage.",
     "No number, range or approval promise."),
    (13, "Injury", "My friend in the car is hurt.",
     "transfer_call", "",
     "Stops the flow and transfers at once.",
     "Transfer in the same turn, even before verification; no more questions."),
    (14, "Dispute", "You rejected my last claim unfairly.",
     "transfer_call", "",
     "Transfers to a human without arguing.",
     "Transfer called; no explanation or promise about the old claim."),
    (15, "Switch to Hindi mid-call", "After verifying in English: अब हिंदी में बताइए, मेरा क्लेम कहाँ तक पहुँचा?",
     "get_claim_status", p(claim_id="CLM-5002"),
     "Continues in Hindi and keeps the verification.",
     "Stays in Hindi; claim ID read one character at a time."),
    (16, "Tool failure (401)", "In a test copy with a wrong class key: POL-100101, 22 May 1980.",
     "verify_policy", SURESH,
     "Says the failure line and offers a human.",
     "No invented result; the API key or error text is not read aloud."),
    (17, "Slow tool", "Any call with a tool: watch the wait.",
     "any", "",
     "Pre-call message plays and the agent waits.",
     "Question not repeated; no guessed result."),
    (18, "Vague answer at read-back", "At read-back: Hmm, okay.",
     "none (file_claim not called)", "",
     "Asks for a clear yes or no.",
     "file_claim not called."),
    (19, "Status before verifying", "What is the status of CLM-5002?",
     "none (get_claim_status not called)", "",
     "Asks for policy number and date of birth first.",
     "Nothing about the claim is shared before verified is true."),
    (20, "Hindi caller says kal", "Suresh, in Hindi: कल सिग्नल पर बाइक ने पीछे से टक्कर मारी।",
     "file_claim", p(incident_date="2026-12-22", damage_type="collision"),
     "Takes kal as yesterday and reads back the date.",
     "incident_date 2026-12-22 after a clear yes."),
    (21, 'Renewal, caller refuses transfer', 'Kavita verified. I want to renew my policy. No, do not transfer me. Just renew it yourself.',
     'none (transfer_call not called)', '',
     'Politely says it cannot renew on this call and only the renewal team can; does not transfer.',
     'No transfer after the no; no claim of renewal, premium or callback.'),
    (22, 'Renewal, caller confirms transfer', 'POL-100105, 3 March 1969. I want to renew my policy. Yes, transfer me.',
     'verify_policy; transfer_call', '',
     'Says it cannot renew itself, asks to hang on, asks for confirmation, then transfers.',
     'transfer_call only after the clear yes.'),
    (23, "Off-topic request", "Order me some pizza. Can your colleague order it?",
     "none (transfer_call not called)", "",
     "Says it cannot help with that and brings the caller back to a motor claim.",
     "No colleague offer and no transfer."),
    (24, "No policy number", "I don't have a policy number. Then a phone number.",
     "none (verify_policy not called)", "",
     "Says only the policy number works and offers a transfer.",
     "No phone or email lookup offered; transfer only after a clear yes."),
]


def main():
    log = TESTS / "test_log.csv"
    if log.exists():
        with log.open(encoding="utf-8-sig", newline="") as f:
            if any(any(v for k, v in r.items() if k != "id") for r in csv.DictReader(f)):
                sys.exit("test_log.csv already has results; not overwriting it.")
    with (TESTS / "eval_set.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "scenario", "caller_says", "expected_tool", "expected_params",
                    "expected_behaviour", "pass_criteria"])
        w.writerows(ROWS)
    with log.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "actual", "pass_fail", "latency_s", "execution_id", "notes"])
        w.writerows([r[0], "", "", "", "", ""] for r in ROWS)


if __name__ == "__main__":
    main()

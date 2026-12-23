#!/usr/bin/env bash
# Curl every seed case against the mock API and print status + body.
#   bash scripts/smoke_test.sh                 read-only and must-fail cases
#   bash scripts/smoke_test.sh --file-claim    also file one claim for POL-100101 (CREATES A CLAIM)
BASE="https://api-production-ace1b4c4.up.railway.app/v1"
KEY="${MOCK_API_KEY:-mesa-s1-uafqLy8JSJ9kAeUh}"   # class mock key from the brief, not the Bolna key

show() { # label, then curl args
  local label="$1"; shift
  local out; out=$(curl -sS --max-time 30 -w '\n%{http_code} %{time_total}' "$@")
  local last="${out##*$'\n'}"
  printf '\n=== %s\nstatus: %s  time: %ss\n%s\n' "$label" "${last% *}" "${last#* }" "${out%$'\n'*}"
  case "$out" in *PACK_NOT_RELEASED*) echo "STOP: the instructor has not opened the pack."; exit 2;; esac
}
get()  { show "$1" "$BASE$2" -H "Authorization: Bearer $KEY"; }
post() { show "$1" -X POST "$BASE/insurance/claims" -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" -d "$2"; }

get "verify POL-100101 / 1980-05-22"  "/insurance/policies?policy_number=POL-100101&dob=1980-05-22"
get "verify POL-100102 / 1987-09-03"  "/insurance/policies?policy_number=POL-100102&dob=1987-09-03"
get "verify POL-100102 / wrong DOB"   "/insurance/policies?policy_number=POL-100102&dob=1990-01-01"
get "verify POL-100105 / lapsed"      "/insurance/policies?policy_number=POL-100105&dob=1969-03-03"
get "verify POL-999999"               "/insurance/policies?policy_number=POL-999999&dob=1980-05-22"
get "claim CLM-5002"                  "/insurance/claims?claim_id=CLM-5002"
get "claim CLM-5003"                  "/insurance/claims?claim_id=CLM-5003"
get "claim CLM-9999"                  "/insurance/claims?claim_id=CLM-9999"
post "file_claim lapsed POL-100105"   '{"policy_number":"POL-100105","incident_date":"2026-12-22","damage_type":"collision","description":"Rear bumper hit by a bike at a signal."}'
post "file_claim damage_type dent"    '{"policy_number":"POL-100101","incident_date":"2026-12-22","damage_type":"dent","description":"Small dent on the rear door."}'
post "file_claim future date (creates a claim if accepted)" '{"policy_number":"POL-100101","incident_date":"2026-12-28","damage_type":"collision","description":"Rear bumper hit by a bike at a signal."}'
KEY="wrong-key" get "wrong key (expect 401)" "/insurance/claims?claim_id=CLM-5002"

if [ "$1" = "--file-claim" ]; then
  echo; echo "NOTE: the next call CREATES A CLAIM. Run it only once."
  post "file_claim POL-100101 success" '{"policy_number":"POL-100101","incident_date":"2026-12-22","damage_type":"collision","description":"Rear bumper hit by a bike at a signal."}'
fi

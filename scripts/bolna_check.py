"""Check the Bolna agent against the repo, and pull call logs.

  python scripts/bolna_check.py check          pass/fail list for the agent setup
  python scripts/bolna_check.py log [--days 1] print recent calls and add them to tests/test_log.csv

Reads BOLNA_API_KEY and BOLNA_AGENT_ID from .env. Read-only: only GET requests.
Phone numbers and bearer tokens are masked, because tests/test_log.csv is public.

Endpoints (Bolna API reference):
  GET /v2/agent/{agent_id}
  GET /v2/agent/{agent_id}/executions?from&to&page_number&page_size   (range of 7 days at most)
  GET /executions/{execution_id}
  GET /executions/{execution_id}/debug
The execution record's tool_call_logs is always empty, so tool calls come from /debug.
"""
import csv
import datetime as dt
import json
import pathlib
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://api.bolna.ai"
TOOLS = ("verify_policy", "get_claim_status", "file_claim")
LOG = ROOT / "tests" / "test_log.csv"


def env():
    path = ROOT / ".env"
    if not path.exists():
        sys.exit("No .env file. Copy .env.example to .env and fill it in.")
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip("\"'")
    missing = [k for k in ("BOLNA_API_KEY", "BOLNA_AGENT_ID") if not values.get(k)]
    if missing:
        sys.exit("Missing in .env: " + ", ".join(missing))
    return values["BOLNA_API_KEY"], values["BOLNA_AGENT_ID"]


def api(key, path, **query):
    url = BASE + path + ("?" + urllib.parse.urlencode(query) if query else "")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "User-Agent": "claim-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        sys.exit(f"GET {path} failed: HTTP {e.code} {mask(e.read().decode('utf-8', 'replace'))[:300]}")
    except urllib.error.URLError as e:
        sys.exit(f"GET {path} failed: {e.reason}")


def mask(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    text = re.sub(r"Bearer\s+[A-Za-z0-9._\-]+", "Bearer ***", text)
    text = re.sub(r"\b(bn|pk|sk)[-_][A-Za-z0-9_\-]{8,}", "***", text)
    return re.sub(r"\+\d{8,13}(\d{2})\b", r"+**********\1", text)


def as_dict(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def walk(node):
    """Every dict nested anywhere inside node."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


# ---------------------------------------------------------------- check

def run_checks(agent):
    results = []

    def add(ok, label, detail=""):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {label}" + (f"  ({detail})" if detail and not ok else ""))

    tools, params = [], {}
    for d in walk(agent):
        if isinstance(d.get("tools"), list) and "tools_params" in d:
            tools = [as_dict(t) for t in d["tools"]]
            params = as_dict(d["tools_params"])
            break
    by_name = {t.get("name"): t for t in tools}

    for name in TOOLS:
        want = json.loads((ROOT / "tools" / f"{name}.json").read_text(encoding="utf-8"))
        have, conf = by_name.get(name), as_dict(params.get(name))
        add(have is not None, f"{name}: tool exists", "found: " + ", ".join(map(str, by_name)) if by_name else "no tools")
        if have is None:
            continue
        add(conf.get("url") == want["value"]["url"], f"{name}: URL", f"got {conf.get('url')}")
        add(str(conf.get("method", "")).upper() == want["value"]["method"], f"{name}: method", f"got {conf.get('method')}")
        add(as_dict(conf.get("param")) == want["value"]["param"], f"{name}: param mapping", mask(conf.get("param")))
        add(conf.get("api_token") == want["value"]["api_token"], f"{name}: class key unchanged")
        got = as_dict(have.get("parameters"))
        add(set(got.get("properties", {})) == set(want["parameters"]["properties"])
            and set(got.get("required", [])) == set(want["parameters"]["required"]), f"{name}: parameters and required")

    transfers = [n for n, t in by_name.items() if str(t.get("key", "")).startswith("transfer") or str(n).startswith("transfer")]
    add(bool(transfers), "transfer call: tool exists")
    for n in transfers[:1]:
        number = str(as_dict(as_dict(params.get(n)).get("param")).get("call_transfer_number", ""))
        add(bool(re.fullmatch(r"\+91\d{10}", number)), "transfer call: destination is a +91 number", "missing or wrong format")

    ml = next((d["multilingual_config"] for d in walk(agent) if isinstance(d.get("multilingual_config"), dict)), {})
    languages = as_dict(ml.get("languages"))
    add(bool(ml.get("enabled")) and {"en", "hi"} <= set(languages), "Hindi: en and hi both configured",
        f"languages: {sorted(languages) or 'none'}")
    dump = json.dumps(agent, ensure_ascii=False)
    add("भूमिका" in dump or "HINDI WORDING" in dump, "Hindi: Hindi prompt or wording present")
    trigger = next((d["language_switch_trigger"] for d in walk(agent) if d.get("language_switch_trigger")), None)
    add(trigger != "locked", "language lock is off", f"trigger is {trigger}")
    add("SAFETY FIRST" in dump, "English prompt present")
    add(any(d.get("hangup_after_LLMCall") for d in walk(agent)), "hangup using a prompt is on")
    add("gpt-4.1-mini" not in dump, "LLM is not gpt-4.1-mini")
    add(bool(agent.get("agent_welcome_message")), "welcome message set")

    print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
    return all(results)


# ---------------------------------------------------------------- log

def response_gap_ms(turn):
    """Caller stops speaking -> agent starts speaking, from Bolna's per-turn segments."""
    parts = [turn.get(k) for k in ("asr_end_to_user_end_ms", "llm_start_to_asr_end_ms",
                                   "tts_start_to_llm_start_ms", "agent_speech_to_tts_start_ms")]
    return sum(parts) if all(isinstance(p, (int, float)) for p in parts) else None


def describe(execution, bundle):
    progression = bundle.get("progression") or {}
    transcript = progression.get("transcript") or []
    logs = bundle.get("logs") or []

    calls = [t for t in transcript if t.get("kind") == "function_call"]
    requests = [r for r in logs if r.get("component") == "function_call" and r.get("type") == "request"]
    responses = [r for r in logs if r.get("component") == "function_call" and r.get("type") == "response"]
    events = [str(t.get("label", "")) for t in transcript if t.get("kind") == "event"]
    names = [str(c.get("tool_name") or "") for c in calls + requests]
    transferred = bool(execution.get("transfer_call_data")) or any("transfer" in s.lower() for s in names + events)

    gaps = [g for g in map(response_gap_ms, progression.get("turns") or []) if g is not None]
    median = round(statistics.median(gaps) / 1000, 2) if gaps else ""
    worst = round(max(gaps) / 1000, 2) if gaps else ""

    print(f"\n=== {execution.get('id')}")
    print(f"time: {execution.get('created_at')}  duration: {execution.get('conversation_duration')}s  "
          f"status: {execution.get('status')}  ended: {execution.get('termination_reason')}")
    if bundle.get("unavailable"):
        print("unavailable:", bundle["unavailable"])
    for c in calls:
        print(f"  tool {c.get('tool_name')}: {c.get('status')} HTTP {c.get('response_status_code')} in {c.get('tool_latency_ms')} ms")
    for label, rows in (("params", requests), ("response", responses)):
        for r in rows:
            print(f"    {label} {r.get('tool_name', '')}: {mask(r.get('data'))[:600]}")
    if not (calls or requests):
        print("  tool calls: none found")
    print(f"  transfer fired: {'yes' if transferred else 'no'}")
    if execution.get("transfer_call_data"):
        print(f"  transfer leg: {mask(execution['transfer_call_data'])[:400]}")
    latency = execution.get("latency_data") or {}
    print(f"  time_to_first_audio: {latency.get('time_to_first_audio')} ms")
    for part in ("transcriber", "llm", "synthesizer"):
        turns = (latency.get(part) or {}).get("turns") or []
        if turns:
            print(f"  {part} turns: {mask(turns)[:400]}")
    print(f"  response gap: median {median}s, worst {worst}s over {len(gaps)} turns")

    used = [f"{r.get('tool_name', '')} {mask(r.get('data'))[:200]}" for r in requests] \
        or [str(c.get("tool_name")) for c in calls]
    actual = "; ".join(used) or "no tool calls"
    notes = f"{execution.get('created_at')}; {execution.get('conversation_duration')}s; " \
            f"transfer={'yes' if transferred else 'no'}; worst_gap_s={worst}"
    return {"id": "", "actual": actual, "pass_fail": "", "latency_s": median,
            "execution_id": execution.get("id"), "notes": notes}


def append_rows(rows):
    with LOG.open(encoding="utf-8-sig", newline="") as f:
        seen = {r.get("execution_id") for r in csv.DictReader(f)}
    new = [r for r in rows if r["execution_id"] not in seen]
    if new:
        ends_clean = LOG.read_bytes().endswith(b"\n")
        with LOG.open("a", encoding="utf-8", newline="") as f:
            if not ends_clean:
                f.write("\r\n")
            csv.DictWriter(f, fieldnames=["id", "actual", "pass_fail", "latency_s", "execution_id", "notes"]).writerows(new)
    print(f"\nAdded {len(new)} row(s) to tests/test_log.csv. Fill in the test id and pass_fail.")


def run_log(key, agent_id, days):
    now = dt.datetime.now(dt.timezone.utc)
    stamp = lambda t: t.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    found, page = [], 1
    while True:
        res = api(key, f"/v2/agent/{agent_id}/executions", page_number=page, page_size=50,
                  **{"from": stamp(now - dt.timedelta(days=days)), "to": stamp(now + dt.timedelta(minutes=5))})
        found += res.get("data") or []
        if not res.get("has_more"):
            break
        page += 1
    if not found:
        print("No executions in that range.")
        return
    rows = []
    for item in sorted(found, key=lambda e: e.get("created_at", "")):
        execution = api(key, f"/executions/{item['id']}")
        if execution.get("status") not in ("completed", "call-disconnected", "failed", "error", "stopped"):
            print(f"\n=== {item['id']} is still {execution.get('status')}; run log again shortly.")
            continue
        rows.append(describe(execution, api(key, f"/executions/{item['id']}/debug")))
    append_rows(rows)


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    command = argv[0] if argv else ""
    if command not in ("check", "log"):
        sys.exit(__doc__)
    key, agent_id = env()
    if command == "check":
        sys.exit(0 if run_checks(api(key, f"/v2/agent/{agent_id}")) else 1)
    days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 1
    run_log(key, agent_id, min(max(days, 1), 7))


if __name__ == "__main__":
    main(sys.argv[1:])

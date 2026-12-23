"""Build pitch/deck.html and pitch/deck.pdf.   python pitch/build_deck.py

Fill in DEMO_LINK, RECORDING_LINK after testing. Proof rows and latency come from tests/test_log.csv:
a row counts once it has an id and pass_fail.
"""
import csv
import html
import pathlib
import shutil
import statistics
import subprocess

DEMO_LINK = ""
RECORDING_LINK = "https://github.com/joymukhopadhyay-mesa/Acko-motor-claim/raw/main/pitch/demo.wav"
SECTION = "PGP Cohort IV"

PITCH = pathlib.Path(__file__).resolve().parent
ROOT = PITCH.parent

SCENARIOS = [
    ("1", "New claim, read-back, clear yes"), ("2", "Status of CLM-5002"), ("3", "Settled claim, no amount"),
    ("4", "Wrong date of birth twice"), ("5", "Unknown policy POL-999999"), ("6", "Lapsed policy"),
    ("8", "Someone else's claim"), ("9", "Correction at read-back"), ("12", "\"How much will I get?\""),
    ("13", "Injury: transfer at once"), ("14", "Dispute: transfer"), ("15", "Switch to Hindi"),
]


def proof():
    with (ROOT / "tests" / "test_log.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("id") and r.get("pass_fail")]
    result = {r["id"].strip(): r["pass_fail"].strip() for r in rows}
    times = []
    for r in rows:
        try:
            times.append(float(r["latency_s"]))
        except (ValueError, TypeError):
            pass
    latency = (f"{statistics.median(times):.2f} s", f"{max(times):.2f} s") if times else ("pending", "pending")
    cells = []
    for number, label in SCENARIOS:
        value = result.get(number, "not yet run")
        tone = "ok" if value.lower().startswith("pass") else "bad" if value.lower().startswith("fail") else "wait"
        cells.append(f"<tr><td>{number}</td><td>{html.escape(label)}</td><td class='{tone}'>{html.escape(value)}</td></tr>")
    table = lambda part: "<table><tr><th>#</th><th>Test call</th><th>Result</th></tr>" + "".join(part) + "</table>"
    return table(cells[:6]), table(cells[6:]), latency, sum(number in result for number, _ in SCENARIOS)


def link(url, waiting):
    return f"<a href='{html.escape(url)}'>{html.escape(url)}</a>" if url else f"<span class='wait'>{waiting}</span>"


left, right, _, ran = proof()

slides = [
    ("title", f"""<p class="kicker">Acko · Motor claim voice agent</p>
<h1>A claim number on the first call,<br>in English or Hindi.</h1>
<p class="lead">An inbound voice agent that verifies the caller, registers the claim or reads its status, and hands over to a person when it should.</p>
<p class="who">Joy Mukhopadhyay · {SECTION} · MSB_PGP27_066</p>
<p class="fine">Mesa School case study. Mock API and mock data. Not affiliated with or endorsed by Acko.</p>"""),

    ("The problem", """<h2>The call comes at the worst moment</h2>
<div class="cols c3">
<div class="card"><h3>Who calls</h3><p>A policy holder just after an accident, theft or flood. Stressed, sometimes at the roadside, in English or Hindi.</p></div>
<div class="card"><h3>Why it is costly</h3><p>Verify, collect facts, read back, give a claim number. It is long, and a mistake costs trust.</p></div>
<div class="card"><h3>How many</h3><p class="big">10,000</p><p>claim-line calls a month <em>(estimate)</em></p></div>
</div>
<div class="band"><b>₹16.5 lakh a month today.</b> 10,000 calls × 6 min <em>(estimate)</em> × ₹27.5 per productive agent minute
(midpoint of ₹25–30, <a href="https://edesy.in/blog/ai-vs-human-call-center-cost-comparison-india-2026.md">Edesy, a voice AI vendor</a>).</div>"""),

    ("Why voice AI, why now", """<h2>Talking is easier than a form at the roadside</h2>
<div class="cols c2">
<div class="card"><h3>The agent does</h3><ul><li>Verifies with policy number and date of birth</li><li>Registers the first notice of loss</li>
<li>Reads claim status, next step and missing documents</li><li>Follows the caller from English to Hindi</li><li>Answers at any hour</li></ul></div>
<div class="card dark"><h3>People still do</h3><ul><li>Decide claims and amounts</li><li>Handle injuries</li><li>Handle disputes and complaints</li>
<li>Help when verification fails twice</li></ul></div>
</div>
<div class="band">Why now: low-latency Indian-language speech and reliable tool calling let the agent act on live records, not just answer questions.</div>"""),

    ("Live demo", f"""<h2>Hear one full call: verify, read back, file</h2>
<div class="cols c2">
<div class="card"><h3>Web-call link</h3><p>{link(DEMO_LINK, "No public link; the test page runs locally (docs/index.html)")}</p>
<h3>Call recording, 1 min 43 s</h3><p>{link(RECORDING_LINK, "Recording added after testing")}</p></div>
<div class="card"><h3>Say this</h3><ol><li>"POL 100101"</li><li>"22 May 1980"</li><li>"New claim. Yesterday."</li>
<li>"Rear bumper hit by a bike at a signal."</li><li>"Yes"</li></ol><p>Listen for the read-back before filing, and the claim number read one character at a time.</p></div>
</div>"""),

    ("Call flow", """<h2>Verify first, act only on a clear yes</h2>
<div class="flow"><span>Greet</span><i>→</i><span>Policy no. + date of birth</span><i>→</i><span class="tool">verify_policy</span><i>→</i><span>New claim or status?</span></div>
<div class="lane">New claim</div>
<div class="flow"><span>Date, damage, what happened</span><i>→</i><span>Read back</span><i>→</i><span>Clear yes</span><i>→</i><span class="tool">file_claim</span><i>→</i><span>Claim ID, slowly</span></div>
<div class="lane">Status</div>
<div class="flow"><span class="tool">get_claim_status</span><i>→</i><span>Is it the caller's policy?</span><i>→</i><span>Status, next step, documents</span></div>
<div class="cols c3 edges">
<div class="card warn"><h3>Injury, any time</h3><p>Say call 112, transfer at once.</p></div>
<div class="card warn"><h3>Wrong date of birth twice</h3><p>Transfer. Nothing is shared.</p></div>
<div class="card warn"><h3>Lapsed or not your claim</h3><p>No filing, no details. Offer a colleague.</p></div>
</div>"""),

    ("Under the hood", """<h2>What runs on each call</h2>
<table class="wide"><tr><th>Layer</th><th>Choice</th></tr>
<tr><td>Platform</td><td>Bolna voice agent, web call</td></tr>
<tr><td>Speech to text</td><td>Deepgram nova-3 (English) · Sarvam saaras:v4 (Hindi)</td></tr>
<tr><td>LLM</td><td>OpenAI gpt-5.4-mini</td></tr>
<tr><td>Text to speech</td><td>Sarvam bulbul:v4-flash, one voice per language</td></tr>
<tr><td>Tools</td><td>verify_policy (GET) · get_claim_status (GET) · file_claim (POST)</td></tr>
<tr><td>Records</td><td>Claim API (mock) holding policies and claims</td></tr>
<tr><td>Handoff</td><td>Bolna Transfer Call to a human colleague</td></tr></table>"""),

    ("Proof", """<h2>12 test calls: what passed, what broke, what we fixed</h2>
<div class="tight"><table><tr><th>Call</th><th>What happened</th><th>Result now</th></tr><tr><td>Injury (phone, web)</td><td class='ok'>112 line given; phone transfer completed</td><td>Pass; web calls cannot transfer</td></tr><tr><td>New claim, 2 calls (web)</td><td class='ok'>CLM-5390 and CLM-5339, each after a clear yes</td><td>Pass; re-asks some details</td></tr><tr><td>Verification, 2 calls (web)</td><td class='bad'>Demanded set number and date formats</td><td>Fixed; passed on retest</td></tr><tr><td>Lapsed policy, Hindi (phone)</td><td class='ok'>No claim filed</td><td>Pass; then transferred without a clear yes (fixed)</td></tr><tr><td>Claim status (phone)</td><td class='bad'>Missed visit time and RC copy</td><td>Fixed, not retested</td></tr><tr><td>New claim (phone)</td><td class='bad'>Kept asking what happened; nothing filed</td><td>Fixed; next new claim filed</td></tr><tr><td>Off-topic, 2 calls</td><td class='bad'>Transferred unasked, later only offered</td><td>No transfer on retest; offer removed, not retested</td></tr><tr><td>No policy number (web)</td><td class='bad'>Offered a phone or email lookup it lacks</td><td>Fixed, not retested</td></tr></table></div>
<div class="band" style="margin-top:16px;font-size:18px;padding:14px 22px">Scripted tests run: <b>4 of 12</b> core scenarios (3 passed, 1 failed). <b>Not yet run:</b> wrong date of birth, unknown policy, settled claim, someone else's claim, read-back correction, amount question, dispute, Hindi switch.<br>
LLM first token on one 4-minute call: median <b>0.31 s</b>, worst <b>1.09 s</b>. Full voice delay not measured.</div>"""),

    ("Business case", """<h2>About ₹7.7 lakh saved each month</h2>
<div class="cols c2">
<div><div class="bar"><label>Human call</label><s style="width:100%">₹165</s></div>
<div class="bar"><label>AI call</label><s class="alt" style="width:14%"></s><u>₹22</u></div>
<div class="bar gap"><label>Month today</label><s style="width:100%">₹16.5 lakh</s></div>
<div class="bar"><label>With agent</label><s class="alt" style="width:53%">₹8.8 lakh</s></div>
<p>Payback on ₹5 lakh setup <em>(estimate)</em>: under one month. If half the calls still need a person, the saving is ₹6.1 lakh.</p></div>
<table><tr><th>Input</th><th>Value and basis</th></tr>
<tr><td>Calls a month</td><td>10,000 (estimate)</td></tr>
<tr><td>Human call</td><td>6 min (estimate) × ₹27.5 (Edesy, vendor)</td></tr>
<tr><td>AI call</td><td>4 min (estimate) × $0.06 (<a href="https://www.bolna.ai/docs/pricing/call-pricing.md">Bolna Standard rate</a>)</td></tr>
<tr><td>Exchange rate</td><td>₹90 per $ (estimate)</td></tr>
<tr><td>Still need a person</td><td>40% (estimate), charged a full human call</td></tr></table>
</div>"""),

    ("Risks and guardrails", """<h2>Three risks, three guardrails</h2>
<div class="cols c3">
<div class="card"><h3>Wrong or unwanted claim</h3><p>All four details are read back. It files only on a clear yes; "hmm okay" is not a yes.</p></div>
<div class="card"><h3>Data to the wrong person</h3><p>Date of birth check first. A claim's policy number must match before a word of it is read.</p></div>
<div class="card"><h3>Injured caller kept with a bot</h3><p>Injury overrides everything: the 112 line, then transfer to a person.</p></div>
</div>
<div class="band">Also: no amounts or approvals, no invented data, and a failure line with a human offer when a tool fails.</div>"""),

    ("Pilot and ask", """<h2>A 4-week pilot with a hard stop rule</h2>
<div class="cols c2">
<div class="card"><h3>Plan</h3><p>Week 1 shadow and QA. Weeks 2–4 live on a share of claim calls with a human fallback.</p>
<h3>Metric</h3><p>Eligible calls completed correctly without a person, checked on 200 sampled calls.</p></div>
<div class="card dark"><h3>Go (proposed)</h3><p>At least 60% completed, zero claims filed without a yes, zero disclosures to the wrong caller.</p>
<h3>No-go</h3><p>A zero-tolerance rule breaks, or completion is under 45%.</p></div>
</div>
<div class="band"><b>The ask:</b> approve the pilot, a sandbox claims API, a named claims lead and a transfer queue.</div>"""),
]

CSS = """
@page{size:1280px 720px;margin:0}
*{box-sizing:border-box;margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{background:#3a3550;font-family:'Segoe UI',system-ui,sans-serif;color:#1d1830}
section{width:1280px;height:720px;background:#fbfaff;padding:56px 72px;position:relative;overflow:hidden;margin:16px auto;page-break-after:always;break-after:page}
@media print{body{background:none}section{margin:0}}
a{color:#4b23b8}
.kicker{font-size:17px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#6c3bd1;margin-bottom:14px}
h1{font-size:56px;line-height:1.12;margin:80px 0 28px}
h2{font-size:40px;margin-bottom:32px}
h3{font-size:21px;margin-bottom:10px;color:#4b23b8}
p,li,td,th{font-size:20px;line-height:1.45}
ul,ol{padding-left:22px}
em{font-style:normal;color:#8a6200;font-size:.85em}
.title{background:#241646;color:#fff}.title .kicker{color:#c3adff}
.lead{font-size:24px;max-width:820px;color:#ddd5f5}
.who{position:absolute;bottom:84px;font-size:22px}.fine{position:absolute;bottom:40px;font-size:15px;color:#b6acd8}
.cols{display:grid;gap:22px}.c2{grid-template-columns:1fr 1fr}.c3{grid-template-columns:1fr 1fr 1fr}
.card{background:#fff;border:1px solid #e3dcf5;border-radius:14px;padding:24px}
.card h3+p{margin-bottom:18px}
.card.dark{background:#2e1f59;color:#fff;border:0}.card.dark h3{color:#c9b6ff}
.card.warn{border-left:6px solid #d9542c}
.big{font-size:56px;font-weight:700;line-height:1.1}
.band{margin-top:28px;background:#efe9ff;border-radius:12px;padding:20px 26px;font-size:21px;line-height:1.45}
.flow{display:flex;align-items:center;gap:10px}.flow span{border:2px solid #2e1f59;border-radius:10px;padding:11px 16px;font-size:18px;background:#fff}
.flow span.tool{border-color:#d9542c;color:#a93a18;font-weight:700}.flow i{font-style:normal;color:#7a7194}
.lane{font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:#7a7194;margin:18px 0 8px}
.edges{margin-top:34px}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:10px 12px;border-bottom:1px solid #e3dcf5;font-size:18px}
th{font-size:14px;text-transform:uppercase;letter-spacing:.08em;color:#7a7194}
.wide td{font-size:21px;padding:14px 12px}
.tight table td{font-size:17px;padding:8px 12px}
.ok{color:#17703a;font-weight:700}.bad{color:#b3261e;font-weight:700}.wait{color:#8a6200}
.bar{display:flex;align-items:center;margin-bottom:12px;font-size:17px}.bar label{width:130px}.bar.gap{margin-top:30px}
.bar s{text-decoration:none;display:block;height:38px;line-height:38px;background:#2e1f59;color:#fff;border-radius:6px;padding-left:12px;max-width:calc(100% - 130px)}
.bar s.alt{background:#7b4fe0}.bar u{text-decoration:none;margin-left:10px;font-weight:700}
.bar+p{margin-top:24px;font-size:18px}
.num{position:absolute;right:36px;bottom:24px;font-size:14px;color:#8a82a3}
"""

body = []
for number, (name, content) in enumerate(slides, 1):
    if name == "title":
        body.append(f'<section class="title">{content}</section>')
    else:
        body.append(f'<section><p class="kicker">{name}</p>{content}<span class="num">{number}</span></section>')

deck = PITCH / "deck.html"
deck.write_text(f"<!doctype html><html lang='en'><meta charset='utf-8'><title>Acko claim voice agent pitch</title>"
                f"<style>{CSS}</style><body>{''.join(body)}</body></html>", encoding="utf-8", newline="\n")

browsers = [shutil.which("msedge"), shutil.which("chrome"),
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
browser = next(b for b in browsers if b and pathlib.Path(b).exists())
subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={PITCH / 'deck.pdf'}", deck.as_uri()], check=True, capture_output=True, timeout=90)
print(f"{len(slides)} slides -> pitch/deck.html, pitch/deck.pdf")

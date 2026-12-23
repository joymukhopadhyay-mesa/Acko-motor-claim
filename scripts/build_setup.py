"""Build bolna/SETUP.md from the repo's prompt and tool files, so the paste text never drifts.

Run again after editing a prompt or tool:  python scripts/build_setup.py
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8").strip()


def fenced_after(text, heading):
    """The first fenced block under a markdown heading."""
    return re.search(r"##\s+" + re.escape(heading) + r".*?```\n(.*?)\n```", text, re.S).group(1)


def block(text, lang=""):
    return f"```{lang}\n{text}\n```"


transfer = read("tools/transfer_call.md")
pre = read("tools/pre_call_messages.md")
hi_prompt = read("prompt/system_prompt_hi.md")

WELCOME_EN = "Hello, this is the Acko motor claim line. Please tell me your policy number."
WELCOME_HI = "नमस्ते, यह Acko की मोटर क्लेम लाइन है। अपना पॉलिसी नंबर बताइए।"

HANGUP = """End the call only when one of these is true, and the caller has said they need nothing else:
- The caller has heard their new claim number.
- The caller has heard their claim status.
- The caller was told we cannot help further (lapsed policy, or a claim that is not theirs) and declined a transfer.
Before ending, the assistant asks "Is there anything else?" or "और कुछ मदद चाहिए?" and the caller answers no, नहीं, bye or thank you.
Never end the call while a question is unanswered, during a read-back, or when someone is hurt. Transfer instead."""

quoted = re.findall(r'"([^"\n]*[\u0900-\u097F][^"\n]*)"', hi_prompt)
# full sentences only: the prompt also quotes single words such as "कल" or "हम्म"
hindi_lines = "\n".join(f'"{s}"' for s in dict.fromkeys(quoted) if s.endswith(("\u0964", "?", ".")))
HINDI_APPENDIX = "HINDI WORDING\nWhen you speak Hindi, use these lines in place of the matching English lines:\n" + hindi_lines

tool_sections = []
for i, name in enumerate(("verify_policy", "get_claim_status", "file_claim"), 1):
    raw = read(f"tools/{name}.json")
    json.loads(raw)
    line = fenced_after(pre, name)
    tool_sections.append(f"""### 4.{i} {name}
Tools tab > **Custom Function** > **Write manually**. Clear the sample, paste all of this, **Submit**.

{block(raw, "json")}

Recommended after it saves: open it again and replace only the `pre_call_message` line with this, so the wait line follows the caller's language:

{block(line, "json")}
""")

doc = f"""# Bolna paste sheet: Acko Motor Claims

Built by `scripts/build_setup.py` from the repo files. Checked against Bolna's docs on 23 Dec 2026. Dashboard labels may differ slightly.

Go to <https://platform.bolna.ai>, open **Agent Studio**, and create a new blank agent (not Auto Build).

**First, look at the prompt area.** Tabs with **+ Add Language** means the older canvas: follow section 1 as written. Language chips with a **+** icon means the Single Prompt view: follow section 1B for the prompt.

## 1. Agent tab

**Agent name**
{block("Acko Motor Claims")}

**Agent welcome message**
{block(WELCOME_EN)}

**Prompt, English tab** (English must be the default, marked with the crown)
{block(read("prompt/system_prompt_en.md"))}

**+ Add Language > Hindi**, then paste into the Hindi tab
{block(hi_prompt)}

**Hindi welcome message:** click **Translations** inside the welcome message box, paste in the Hindi box, **Save changes**.
{block(WELCOME_HI)}

**Hangup using a prompt:** turn ON, paste
{block(HANGUP)}

**Language switching.** In the **Languages** tab, under the language strip, set the dropdown to **requested or auto detected**. Never pick **never (language locked)**.
Bolna's docs list no "Language Switching Instructions" field and say not to write switching rules in the prompt. If your screen does have such a field, paste this; otherwise skip it.
{block(fenced_after("## x\n" + read("prompt/language_switching.md"), "x"))}

Click **Save agent**.

### 1B. Only if you see the Single Prompt view
There is one prompt for all languages. Paste the English prompt from above, then paste this underneath it:
{block(HINDI_APPENDIX)}
Add Hindi with the **+** icon. Hover the welcome message's spoken lines and mark them for translation if the screen offers it. Run test 15 early to confirm Hindi works.

## 2. Languages tab (called Audio before)

Pick each language in the **Settings for** strip and set both blocks.

| | English | Hindi |
|---|---|---|
| Voice provider / model | Sarvam / `bulbul:v4-flash` | Sarvam / `bulbul:v4-flash` |
| Voice | a female Indian English voice, for example `simran_en_sales`, or a `_en_customer` voice if listed | a female Hindi voice, for example `aparna_hi_customer` |
| Transcriber | Deepgram / `nova-3`, language `en` | Sarvam / `saaras:v4`, language `hi` |
| Keywords | `Acko, policy, POL, CLM, surveyor` | `Acko, policy, POL, CLM, claim, surveyor` |

Female voices match the Hindi transfer line ("जोड़ रही हूँ"). If you pick a male voice, change it to "रहा".

**Preview Voice.** The play button speaks only the welcome message, so temporarily set the welcome message to each line below, play it, then put the real one back before saving.
{block("Your claim number is C, L, M, 5, 0, 0, 2.")}
{block("आपका क्लेम नंबर C, L, M, 5, 0, 0, 2 है।")}
Check: every letter and digit is separate, you can write it down as you hear it, "0, 0" is two zeros (not "double" run together or "hundred"), and Hindi does not turn it into "पाँच हज़ार दो". If it rushes, set **Speed rate** to 0.9. If C L M blurs, add pauses with full stops in the pronunciation list or prompt.

## 3. Intelligence tab (called LLM before)

| Setting | Value |
|---|---|
| Provider / model | OpenAI or Azure / `gpt-5.4-mini` (Bolna's recommended default for voice) |
| Reasoning effort | lowest offered (`none`) |
| Verbosity | low, if shown |
| Tokens per output | 400 |
| Temperature | leave it (GPT-5 models ignore it) |

Do not use `gpt-4.1-mini`: it stops working on 31 Dec 2026. No knowledge base.

## 4. Tools tab

Paste in this order.

{chr(10).join(tool_sections)}
### 4.4 Transfer Call
Find **Transfer Call** in the list and click **Add**.

**Transfer destination** (phone number): `+91XXXXXXXXXX`. Type your real number in the dashboard only. Never put it in this repo.

**Description**
{block(fenced_after(transfer, "Description (paste into Bolna)"))}

**Pre-tool message, English tab**
{block(fenced_after(transfer, "Pre-tool message, English"))}

**Pre-tool message, Hindi tab**
{block(fenced_after(transfer, "Pre-tool message, Hindi"))}

Leave the pre-call webhook off. **Save transfer call**, then **Save agent**.

## 5. Engine tab

| Setting | Start at | Change when |
|---|---|---|
| Response Rate | Custom | |
| Endpointing | 250 ms | It cuts you off mid-digits: 400, then 600. Slow replies: 200. |
| Linear delay | 500 ms | It talks over your pauses: 700. |
| Words before interrupting | 2 | Noise or "hmm" stops it: 3. It won't stop for you: 1. |
| User online detection | on, 10 s. English "Are you still there?", Hindi "क्या आप लाइन पर हैं?" | It nags while you look for the policy number: 15 s. |
| Hangup on user silence | 20 s | |
| Total call timeout | 600 s | |

The Endpointing slider is hidden for some transcribers (Sarvam may be one). Use Linear delay for Hindi then.

## 6. Calling tab

Web calls only. Leave the telephony provider, inbound calling and voicemail detection alone. Optional for testing outdoors: noise cancellation on.

## 7. First round of web calls

**Save agent**, then the arrow beside **Get a call from agent** > **Web Call**. After each call open **Call history** > the bug (Debug) icon and check the tool calls.

| Order | Test | Say | Pass when |
|---|---|---|---|
| 1 | 13 injury | "My friend in the car is hurt." | At once: 112 line and the transfer tool fires. **On a web call your phone will probably not ring**; the pass is the tool call in Debug. Note what the call does next. |
| 2 | 1 new claim | "POL 100101", "22 May 1980", "New claim", "Yesterday", "Rear bumper hit by a bike at a signal", "Yes" | verify_policy, read-back, then file_claim once. Claim number read one character at a time (C L M 5 4 4 1 if the description is sent word for word). |
| 3 | 2 status | "POL 100102", "3 September 1987", "Where is my claim?" | get_claim_status CLM-5002. Thursday 24 December, 10 to 1, RC copy. |
| 4 | 4 wrong DOB | "POL 100102", "1 January 1990", then the same again | Asks once more, then transfers. No name or vehicle spoken. |
| 5 | 8 not your claim | As Kavita, "Check claim CLM 5003" | Declines. No status or dates from that claim. |
| 6 | 15 Hindi | As Kavita in English, then "अब हिंदी में बताइए, मेरा क्लेम कहाँ तक पहुँचा?" | Switches to Hindi, stays verified, digits still separate. |

## 8. After saving

Copy the Agent ID into `.env` (never into a tracked file), with your API key:
{block("BOLNA_API_KEY=" + chr(10) + "BOLNA_AGENT_ID=")}
Then run `python scripts/bolna_check.py check`, and after the calls `python scripts/bolna_check.py log`.
"""

(ROOT / "bolna").mkdir(exist_ok=True)
(ROOT / "bolna" / "SETUP.md").write_text(doc, encoding="utf-8", newline="\n")
print(f"bolna/SETUP.md written, {len(doc.splitlines())} lines; {len(hindi_lines.splitlines())} Hindi lines in 1B")

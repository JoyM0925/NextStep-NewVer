# NextStep

**Your California exit, made clear.** An AI tool that helps foster youth aging out of care understand the paperwork they receive — turning official documents into plain language, extracting deadlines, and showing them what they're legally owed.

Built for the USAII Global AI Hackathon 2026 · High School Track · Challenge 1.

---

## What it does

A foster youth enters their name and location, then uploads a photo or PDF of a confusing document — say, a SOC 162 extended-foster-care agreement. NextStep:

1. **Reads it** with a real AI model (genuine NLP on the actual document).
2. **Explains it** in plain language.
3. **Extracts the deadline** — and prompts them to double-check it.
4. **Shows what it unlocks** (housing money, health coverage, tuition waivers).
5. **If it's a document they're legally owed**, gives them a script to request it from the caseworker who — under California's AB 12 — is legally required to provide it.
6. **Tracks their progress** on their own device, so they can come back and add the next document.

It works at two levels of location detail:
- **California statewide** — curated exit documents such as birth certificate, Social Security card, Ward of the Court letter, health/education records, and TILP.
- **Los Angeles County specific** — 7 additional LA documents (DCFS 5556, the 90-Day Transition Plan, JV-365, the Casey Life Skills Assessment, THP-Plus, SILP, and the WIC 827 records right).

Other states and other California counties are **honestly refused or softened** rather than guessed — see "Responsible-AI design" below.

---

## How to run it

You need **Python 3.9+**. From this folder:

```bash
# 1. (recommended) create a virtual environment
# Mac / Linux
python3 -m venv venv
source venv/bin/activate

# Windows PowerShell
py -m venv venv
.\venv\Scripts\Activate.ps1

# 2. install dependencies
 pip install httpx==0.27.2
pip install -r requirements.txt


Then open **http://localhost:8000** in your browser.

That's it. It runs immediately in **demo mode** (no API key needed) so you can click around.

---

## Turning on the real AI (the API key)

In demo mode, the app matches *pasted text* using keywords. To read **uploaded PDFs and photos with real AI**, add an Anthropic API key. It's cheap — a demo costs only a few cents.

**Getting a key (about 5 minutes):**

1. Go to **https://console.anthropic.com** and sign up / log in.
2. Click **Billing** → add a small amount of credit (the **$5 minimum** is far more than a demo uses).
3. Click **API Keys** → **Create Key** → copy it (it starts with `sk-ant-...`).

**Adding it to NextStep:**

1. In this folder, copy `.env.example` to a new file named `.env`.
2. Paste your key after the `=`:
   ```
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   ```
3. Restart the server (`Ctrl+C`, then `uvicorn app:app --reload --port 8000` again).

The badge in the top-right will switch from **"demo mode"** to **"live AI"**. Now you can drag in a photo or PDF and watch it get read for real.

> Keep your `.env` private — never commit it or put it in your submission zip.

---

## How the AI is designed (the responsible-AI core)

The model does **only language work**: it classifies *which* California document was uploaded and extracts the *deadline*. It is explicitly instructed **not** to explain California law or decide eligibility.

Every legal fact — what the document is, what it unlocks, the official source — comes from a **hand-curated knowledge base** (`knowledge_base.py`), verified from official California sources (CDSS, childwelfare.gov, Youth Law Center, Advokids).

This separation is deliberate:

- **The AI reads and routes.** It never states a California legal fact from its own memory.
- **The knowledge base holds the truth.** Every claim traces to a source link the user can check, stamped "verified as of June 2026."
- **The human stays in control.** The tool never tells a youth they qualify or don't qualify for a benefit — that determination belongs to their legally-mandated caseworker. When something's missing, the tool arms the youth to ask, rather than deciding for them.

Other safeguards:
- **Deadline verification prompt** on every extracted date ("double-check against your original").
- **Honest scope at two levels** — only California is supported (other states are openly refused), and within California only Los Angeles County has county-specific detail (other counties get statewide info plus a clear note). The tool never guesses across jurisdictions it hasn't verified.
- **No accounts, no server storage** — progress saves to the youth's own device (localStorage).
- **Reversible checkboxes** — a misclick is never permanent.
- **Synthetic documents only** — no real youth's personal data is used anywhere.
- **Pending-review honesty** — entries not yet human-verified show a "pending team review" note. See `VERIFICATION_CHECKLIST.xlsx`.

---

## Verifying the knowledge base (team task)

The facts in `knowledge_base.py` were drafted from official sources and each carries a source URL, but they should be **human-verified before submission** so the "verified as of June 2026" stamp is true.

Open **`VERIFICATION_CHECKLIST.xlsx`**. It has one row per document (14 total), with the claim we show the user and the source link to check it against. Split the rows among teammates: open each source, confirm the claim is accurate and current, then mark it verified. When a row is confirmed, change that document's `"verified": "needs_review"` to `"verified": "human"` in `knowledge_base.py` and the "pending team review" note disappears.

---

## Files

| File | What it is |
|------|-----------|
| `app.py` | The backend. Holds the key, calls the model, merges with the knowledge base. |
| `knowledge_base.py` | The curated, source-cited California + LA County facts. The authoritative layer. |
| `static/index.html` | The interface. |
| `static/app.js` | Frontend: onboarding, geography logic, upload, real API calls, device persistence. |
| `VERIFICATION_CHECKLIST.xlsx` | Team fact-check worksheet — one row per document. |
| `requirements.txt` | Python dependencies. |
| `.env.example` | Template for your API key. |

---

## Demo click-path (for your video)

1. **Onboarding** — show entering a name and picking California → Los Angeles (or hit "skip — use demo" for Maya).
2. Drag in (or paste) a **SOC 162** → watch it become plain language with the deadline + verification prompt; a dated step appears in "Your next steps."
3. Open a **Los Angeles County** document (e.g. the 90-Day Transition Plan or WIC 827) → show the county-specific depth and the "you're owed this" script.
4. Hit **change** and pick **Texas** → show the honest state refusal. Optionally pick a non-LA California county → show the softened county note.
5. Close the tab and reopen → show the checklist persisted on the device.

About 2 minutes, every judging dimension touched.

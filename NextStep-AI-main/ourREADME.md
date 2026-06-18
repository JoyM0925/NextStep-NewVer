# NextStep — Team Guide

**NextStep** is our USAII Global AI Hackathon project.

It is an AI-powered document translator and checklist tool for foster youth aging out of care. The goal is to help a young person understand confusing transition documents, track what they have, notice deadlines, and ask their caseworker the right questions.

Our MVP focuses on:

* **California statewide foster-care transition documents**
* **Los Angeles County-specific documents and next steps**

We should not claim that the app covers the entire United States yet.

---

## What the app does right now

The app currently lets a user:

1. Enter or use a demo profile.
2. Select a location.
3. Upload a PDF/image or paste document text.
4. Send the document to the backend.
5. Use Claude to classify what document it appears to be.
6. Extract any visible deadline from the document.
7. Match the document to our curated knowledge base.
8. Show:

   * document name,
   * plain-language explanation,
   * what it may unlock,
   * extracted deadline,
   * warning to double-check the deadline,
   * source link,
   * caseworker request script,
   * checklist progress.

The app has already been tested with live AI. The API key issue was fixed, and upload/classification works now.

---

## Important responsible AI idea

The AI does **not** decide whether the user qualifies for:

* benefits,
* housing,
* healthcare,
* legal support,
* extended foster care,
* any official program.

The AI only does language work:

* reads the document,
* classifies the document type,
* extracts deadlines,
* gives a short neutral summary.

The legal/support explanations come from our curated knowledge base, not from the model’s memory.

Our key design sentence:

> AI reads and routes. The knowledge base provides facts. A human caseworker or official agency decides eligibility.

---

## Current architecture

```text
User browser
   ↓
Frontend: static/index.html + static/app.js
   ↓
Backend: FastAPI app.py
   ↓
Anthropic Claude API
   ↓
Curated knowledge base: knowledge_base.py
   ↓
Structured result returned to frontend
```

---

## Frontend

Frontend files:

```text
static/index.html
static/app.js
```

The frontend handles:

* user onboarding,
* location selection,
* document upload,
* pasted text input,
* showing the AI result,
* checklist display,
* saving progress on the user’s own device.

Progress is saved locally in the browser. The user does not need an account.

---

## Backend

Backend file:

```text
app.py
```

The backend uses FastAPI.

Main endpoint:

```text
POST /api/analyze
```

This endpoint accepts:

* uploaded PDF/image, or
* pasted text.

Then the backend sends the document content to Claude.

The API key is stored server-side in `.env`, not in the browser.

---

## AI model role

The model is instructed to return structured JSON like:

```json
{
  "document_id": "dcfs_5556",
  "confidence": "high",
  "deadline_date": "06/15/2026",
  "deadline_action": "Review the transition plan",
  "neutral_summary": "This appears to be a six-month transition planning document."
}
```

The model must choose a document ID from our known list or return `"unknown"`.

It is told:

* do not explain California law,
* do not decide eligibility,
* do not invent deadlines,
* do not guess if unsure.

---

## Knowledge base

Knowledge base file:

```text
knowledge_base.py
```

This file stores the curated information for each checklist item:

* name,
* formal name,
* scope,
* category,
* plain-language explanation,
* what it unlocks,
* request script,
* source label,
* source URL,
* verified-as-of date,
* verification status.

The knowledge base is the authoritative layer.

This means the model does not create legal facts. It only identifies the document, then the app retrieves the explanation from our knowledge base.

---

## Current supported checklist

### California statewide items

* Certified birth certificate
* Social Security card
* Ward of the Court verification letter
* SOC 162 — Extended Foster Care agreement
* Health & Education Summary
* TILP — Transitional Independent Living Plan

### Los Angeles County items

* DCFS 5556 — 6-Month Transition Plan
* 90-Day Transition Plan
* JV-365
* Casey Life Skills Assessment
* THP-Plus / THP-NMD housing application
* SILP approval
* WIC 827 records request/right

---

## Changes we still need to make

### 1. UI wording

Change:

```text
I do not like some of the wording, when you read you may notice some stuff as well. If anything sounds odd, write so we can decide to change. I will write mine later.
```

---

### 2. Split checklist into two sections

Instead of one list, split into:

```text
Core documents to collect (or just mandatory documents. Some documents are mandatory some are useful so maybe could seperate. This is not too urgent though)
Useful next steps to ask about
```

This is more accurate because not all items are literally documents, and not all apply to every youth.

---

### 3. Add checklist groups to the knowledge base

In `knowledge_base.py`, add a field like:

```python
"checklist_group": "core"
```

or:

```python
"checklist_group": "useful"
```

Example:

```python
"birth_certificate": {
    "name": "Certified birth certificate",
    "checklist_group": "core",
    ...
}
```

Example:

```python
"soc_162": {
    "name": "SOC 162 — Extended Foster Care agreement",
    "checklist_group": "useful",
    ...
}
```

---

### 4. Safer labels


```text
Kind the the same wording thing mentioned in 1
```

for every item.

Use safer labels:

```text
Core document
Ask about this
May apply
LA County
Source linked
```

This prevents the app from sounding like it is making a legal decision.

---

### 5. Verify sources 

This is mandatory for us. We should be reliable

For every entry in `knowledge_base.py`:

1. Open the source URL.
2. Check whether the plain-language explanation is accurate.
3. Check whether the “what it unlocks” section is accurate.
4. Check whether the request script is safe.
5. Mark the item as verified only after checking.

Change:

```python
"verified": "needs_review"
```

to:

```python
"verified": "human"
```

only after human review.

---

### 6. Add useful resources section

Add a section called:

```text
Useful verified resources
```

Possible resources:

* California Department of Social Services — Extended Foster Care / AB 12
* California Foster Care Ombudsperson
* LA County DCFS youth resources
* LA County DCFS policy pages
* 211.org
* Chafee Grant / financial aid resources
* California College Pathways
* Local housing support resources

Each resource should include:

* title,
* plain-language description,
* link,
* verified-as-of date.

---

### 7. Create synthetic demo documents

We need fake documents for testing and demo.

Create samples for:

* SOC 162
* Ward of the Court verification letter
* DCFS 5556
* 90-Day Transition Plan
* Health & Education Summary
* TILP

Rules:

* use fake names,
* use fake caseworker names,
* use fake dates,
* do not use real personal information.

---

### 8. Testing table

Use this table to test the app:

| Test document          | Expected classification | Actual classification | Deadline expected   | Deadline extracted | Problem/fix |
| ---------------------- | ----------------------- | --------------------- | ------------------- | ------------------ | ----------- |
| SOC 162 sample         | `soc_162`               |                       | July 2, 2026        |                    |             |
| DCFS 5556              | `dcfs_5556`             |                       | June 15, 2026       |                    |             |
| 90-Day Transition Plan | `transition_90_day`     |                       | 90 days before exit |                    |             |
| Unknown document       | `unknown`               |                       | none                |                    |             |

Also test:

* PDF upload,
* image upload,
* pasted text,
* unsupported state,
* California but non-LA county,
* closing and reopening the browser.

### 9. 

I think we can deploy this for a more professional look, what do you think? 

---

## How to run the app

### 1. Create virtual environment

Windows PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

Mac/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

---

### 2. Install requirements

```bash
pip install -r requirements.txt
```

Make sure `requirements.txt` includes:

```txt
fastapi==0.115.0
uvicorn==0.30.6
anthropic==0.39.0
python-multipart==0.0.9
httpx==0.27.2
```

---

### 3. Add API key

Create a file named:

```text
.env
```

Inside it, put:

```env
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Important:

* Do not upload `.env` to GitHub.
* Do not send the API key in chat.
* Each teammate can use her own key if needed.

---

### 4. Run the app

```bash
uvicorn app:app --reload --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

---

## GitHub safety checklist

Before pushing to GitHub, make sure these are not uploaded:

```text
.env
venv/
__pycache__/
*.pyc
```

These should be uploaded:

```text
app.py
knowledge_base.py
requirements.txt
README.md
START_HERE_TEAMMATE.md
.env.example
static/index.html
static/app.js
```

---

## Hackathon pitch explanation

We will update this

NextStep is an AI document translator and checklist tool for foster youth aging out of care in California, with extra detail for Los Angeles County. The user uploads a confusing document, and the AI classifies the document and extracts visible deadlines. Then the app retrieves plain-language explanations, source links, checklist items, and caseworker scripts from a curated knowledge base. The app does not decide eligibility or provide legal/medical decisions. It helps the user understand what they have, what may be missing, and what to ask a human caseworker next.

---

## Demo video flow

not final

1. Introduce the problem: foster youth aging out of care face confusing paperwork.
2. Introduce the user: Maya, a foster youth in Los Angeles County.
3. Open the app.
4. Upload a synthetic sample document.
5. Show that the AI classifies the document.
6. Show the plain-language explanation.
7. Show the extracted deadline and double-check warning.
8. Show checklist progress.
9. Show the caseworker request script.
10. Explain responsible AI:

    * AI does not decide eligibility.
    * AI does not invent legal facts.
    * Knowledge base provides verified information.
    * Human/caseworker stays in control.
11. End with impact:

    > NextStep helps a young person move from confusion to clear next steps.

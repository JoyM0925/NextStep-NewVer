"""
NextStep backend
================
A tiny FastAPI server that:
  1. Holds the Anthropic API key safely (server-side, never in the browser).
  2. Receives an uploaded document (PDF or image, or pasted text).
  3. Asks the model to do ONLY language work: classify which California
     document this is, and extract the deadline. The model is explicitly
     told NOT to invent California legal facts.
  4. Maps the model's classification onto the curated knowledge base, so the
     authoritative explanation / unlocks / source come from verified data.
  5. Returns a structured result to the frontend.

Runs in DEMO MODE if no ANTHROPIC_API_KEY is set, so the app works before
you add a key. With a key, every call is real NLP on the actual document.

Run:  uvicorn app:app --reload --port 8000
Open: http://localhost:8000
"""

import os
import json
import base64
from typing import Optional

# Load .env if present (so the key is picked up without exporting it manually)
def _load_dotenv():
    path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
_load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form, Body
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from knowledge_base import (
    CA_KNOWLEDGE_BASE,
    CA_BUNDLE_ORDER,
    LA_BUNDLE_ORDER,
    SUPPORTED_STATES,
    ALL_STATES,
    SUPPORTED_COUNTIES,
    CA_COUNTIES,
    valid_doc_ids,
    HIDDEN_DOC_IDS,
    SOURCE_AUDITS,
)

API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
MODEL = os.environ.get("NEXTSTEP_MODEL", "claude-sonnet-4-6")
DEMO_MODE = not bool(API_KEY)

app = FastAPI(title="NextStep")

# ---- the instruction we give the model -------------------------------------
# Note how tightly scoped this is: classify + extract ONLY. We deliberately do
# NOT ask the model to explain California law — that comes from the curated KB.
SYSTEM_PROMPT = f"""You are the document-reading component of NextStep, a tool that helps
California foster youth understand paperwork as they age out of care.

Your ONLY job is to do language work on the document you are given:
1. CLASSIFY which California foster-care exit document this is.
2. EXTRACT any deadline or date the youth must act by.
3. Give a one-sentence neutral description of what the document appears to say.

You MUST choose document_id from exactly this list (or "unknown"):
{json.dumps(valid_doc_ids(), indent=2)}

CRITICAL RULES:
- Do NOT explain California law, eligibility, or benefits. Another system supplies
  the verified explanation. You only identify and extract.
- Do NOT decide whether the youth qualifies for anything.
- If you are not confident which document this is, return "unknown". Guessing could
  give a vulnerable young person wrong information.
- For the deadline: only report a date that actually appears in the document. If no
  deadline is present, use null. Never invent or estimate a date.

Respond with ONLY a JSON object, no other text:
{{
  "document_id": "<one id from the list, or 'unknown'>",
  "confidence": "<high|medium|low>",
  "deadline_date": "<the exact date as written, or null>",
  "deadline_action": "<short phrase: what must be done by that date, or null>",
  "neutral_summary": "<one sentence describing what the document says>"
}}"""


def build_result(model_json: dict) -> dict:
    """Merge the model's classification with the curated KB facts."""
    doc_id = model_json.get("document_id", "unknown")
    if doc_id not in CA_KNOWLEDGE_BASE:
        return {
            "matched": False,
            "confidence": model_json.get("confidence", "low"),
            "neutral_summary": model_json.get("neutral_summary", ""),
            "message": (
                "NextStep couldn't confidently match this to a known California "
                "exit document. Rather than guess — which could give you wrong "
                "information — it's flagging this for a human to look at."
            ),
        }

    kb = CA_KNOWLEDGE_BASE[doc_id]
    deadline = None
    if model_json.get("deadline_date"):
        deadline = {
            "date": model_json["deadline_date"],
            "action": model_json.get("deadline_action") or "Act on this document by the date shown.",
            # the verification prompt is always attached — this is our guardrail
            "verify_note": (
                "Double-check this date against your original document. NextStep "
                "read it automatically and can misread a date — confirm it before "
                "you rely on it."
            ),
        }

    requirement = requirement_for(kb)

    return {
        "matched": True,
        "document_id": doc_id,
        "confidence": model_json.get("confidence", "medium"),
        "name": kb["name"],
        "formal": kb["formal"],
        "scope": kb.get("scope", "CA"),
        "plain": kb["plain"],            # FROM CURATED KB, not the model
        "unlocks": kb["unlocks"],        # FROM CURATED KB
        "is_owed": kb["is_owed"],
        "requirement": requirement["label"],
        "requirement_note": requirement["note"],
        "request_script": kb["request_script"],
        "deadline": deadline,            # the date is from the model, verified facts from KB
        "source_label": kb["source_label"],
        "source_url": kb["source_url"],
        "verified_as_of": kb["verified_as_of"],
        "verified": kb.get("verified", "needs_review"),
        "audit_status": SOURCE_AUDITS.get(doc_id, {}).get("status", "needs_source_check"),
        "source_checked_as_of": SOURCE_AUDITS.get(doc_id, {}).get("source_checked_as_of"),
        "audit_note": SOURCE_AUDITS.get(doc_id, {}).get("note", "This item still needs source checking by the team."),
        "model_summary": model_json.get("neutral_summary", ""),
    }


def requirement_for(kb: dict) -> dict:
    """Classify whether a document is mandatory, action-based, or optional."""
    category = kb.get("category")
    if kb.get("is_owed") or category in {"core_id", "record", "benefit_key", "rights"}:
        return {
            "label": "Mandatory",
            "note": "You should have this before your case closes because it is part of your core exit paperwork or protects access to support.",
        }
    if category in {"action_form", "housing", "assessment", "legal_form", "benefit"}:
        return {
            "label": "Action-based",
            "note": "This is needed when you choose, apply for, or are asked to complete this specific benefit, program, placement, or court step.",
        }
    return {
        "label": "Optional",
        "note": "This may be useful depending on your situation, county, program, or next step.",
    }


def public_kb() -> dict:
    """Return KB entries with UI helper fields added."""
    enriched = {}
    for doc_id, kb in CA_KNOWLEDGE_BASE.items():
        if doc_id in HIDDEN_DOC_IDS:
            continue
        req = requirement_for(kb)
        enriched[doc_id] = kb | {
            "requirement": req["label"],
            "requirement_note": req["note"],
            "audit_status": SOURCE_AUDITS.get(doc_id, {}).get("status", "needs_source_check"),
            "source_checked_as_of": SOURCE_AUDITS.get(doc_id, {}).get("source_checked_as_of"),
            "audit_note": SOURCE_AUDITS.get(doc_id, {}).get("note", "This item still needs source checking by the team."),
        }
    return enriched


def call_model(content_blocks: list) -> dict:
    """Make the real Anthropic API call. Returns parsed JSON from the model."""
    import anthropic

    client = anthropic.Anthropic(api_key=API_KEY)
    resp = client.messages.create(
        model=MODEL,
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content_blocks}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    # strip accidental code fences
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


FAQ_PROMPT = """You are the FAQ assistant for NextStep.

Answer the user's selected question using their provided profile and document
context when it is relevant. Keep the answer short, practical, and cautious.

Important boundaries:
- Do not make legal, immigration, eligibility, safety, fraud, or financial
  decisions for the user.
- If the question depends on location, school rules, immigration status, or
  agency policy, say what the user should verify with an official source.
- If the provided context is not enough, say that clearly and give safe next
  steps.
- Use plain language and 3-5 bullets.
"""


def call_faq_model(question: str, profile: dict, document: Optional[dict]) -> str:
    """Answer a FAQ question using the current user/document context."""
    import anthropic

    client = anthropic.Anthropic(api_key=API_KEY)
    user_text = json.dumps(
        {
            "question": question,
            "profile": profile,
            "current_document_context": document,
        },
        indent=2,
    )
    resp = client.messages.create(
        model=MODEL,
        max_tokens=450,
        system=FAQ_PROMPT,
        messages=[{"role": "user", "content": user_text}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def demo_faq_answer(question: str, profile: dict, document: Optional[dict]) -> str:
    """Cautious FAQ fallback when no API key is set."""
    answers = {
        "What ID documents should I have before leaving foster care in California?": (
            "For California foster-care exit planning, the most important ID documents to check are:\n"
            "- Certified birth certificate.\n"
            "- Original Social Security card.\n"
            "- Ward of the Court or foster-care verification letter.\n"
            "- State ID or driver's license if you have one. Confirm your exact list with your caseworker before your case closes."
        ),
        "What does extended foster care mean in California?": (
            "Extended foster care can let eligible California youth stay connected to foster-care support after age 18.\n"
            "- It may involve a written agreement and participation conditions.\n"
            "- You may need to meet participation conditions like school, work, job training, or a documented medical exemption.\n"
            "- Confirm your options with your caseworker before signing or declining anything."
        ),
        "How do I open a bank account after foster care?": (
            "Most banks ask for proof of identity and basic contact information.\n"
            "- Bring a state ID, Social Security card, or other accepted ID.\n"
            "- Bring proof of address if you have it.\n"
            "- Ask about student or no-fee accounts, and do not share your banking login with anyone."
        ),
        "What documents do I need for housing after foster care in California?": (
            "Housing programs and landlords often ask for identity, income or support proof, and contact information.\n"
            "- Keep your birth certificate, Social Security card, state ID, and foster-care verification letter ready.\n"
            "- Save housing-related forms such as THP-Plus, SILP, or transition plan documents if they apply.\n"
            "- Before paying money or sharing sensitive information, confirm the program or listing with a trusted adult or official agency."
        ),
    }
    return answers.get(question, "I need more context to answer safely. Check an official source or ask a trusted support worker.")


# ---- demo-mode fallback (no key) -------------------------------------------
def demo_classify(text: str) -> dict:
    """Keyword routing used ONLY when no API key is set, so the app still runs.
    With a key, the real model replaces this entirely."""
    t = (text or "").lower()
    if "soc 162" in t or "extended foster care" in t or "non-minor" in t:
        return {"document_id": "unknown", "confidence": "low",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "This demo document type is not shown in this version."}
    if "verification of foster care" in t or "ward of" in t:
        return {"document_id": "ward_of_court_letter", "confidence": "high",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A letter verifying foster care status and dates in care."}
    if "health and education" in t:
        return {"document_id": "health_education_summary", "confidence": "medium",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A summary of medical and education records."}
    if "independent living" in t or "tilp" in t:
        return {"document_id": "tilp", "confidence": "medium",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A transitional independent living plan."}
    if "5556" in t:
        return {"document_id": "dcfs_5556", "confidence": "high",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "An LA County 6-month transition plan form."}
    if "90-day" in t or "90 day" in t or "transition plan notebook" in t:
        return {"document_id": "transition_90_day", "confidence": "high",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A 90-day transition plan naming a housing destination."}
    if "jv-365" in t or "jv 365" in t or "termination of juvenile" in t:
        return {"document_id": "jv_365", "confidence": "high",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A court form terminating juvenile court jurisdiction."}
    if "casey life skills" in t or "clsa" in t:
        return {"document_id": "casey_life_skills", "confidence": "high",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A life-skills assessment used before finalizing the TILP."}
    if "thp" in t or "transitional housing" in t:
        return {"document_id": "thp_plus", "confidence": "medium",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A transitional housing program application."}
    if "silp" in t or "supervised independent living" in t:
        return {"document_id": "silp_approval", "confidence": "medium",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A supervised independent living placement approval."}
    if "827" in t or "bill of rights" in t:
        return {"document_id": "wic_827_records", "confidence": "medium",
                "deadline_date": None, "deadline_action": None,
                "neutral_summary": "A reference to the right to access one's own case records."}
    return {"document_id": "unknown", "confidence": "low",
            "deadline_date": None, "deadline_action": None,
            "neutral_summary": "Could not identify the document type."}


# ---- routes ----------------------------------------------------------------
@app.get("/api/config")
def config():
    return {
        "demo_mode": DEMO_MODE,
        "model": None if DEMO_MODE else MODEL,
        "supported_states": SUPPORTED_STATES,
        "all_states": ALL_STATES,
        "supported_counties": list(SUPPORTED_COUNTIES),
        "ca_counties": CA_COUNTIES,
        "ca_bundle_order": CA_BUNDLE_ORDER,
        "la_bundle_order": LA_BUNDLE_ORDER,
        "kb": public_kb(),
    }


@app.post("/api/analyze")
async def analyze(
    text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    """Main endpoint. Accepts either pasted text or an uploaded PDF/image."""
    try:
        if DEMO_MODE:
            # No key: use keyword routing on whatever text we have.
            # (If a file is uploaded in demo mode, we can't read it without the
            # model, so we note that.)
            if file is not None and not text:
                return JSONResponse(build_result({
                    "document_id": "unknown", "confidence": "low",
                    "neutral_summary": "",
                }) | {"demo_note": "Add an API key to read uploaded files. In demo mode, paste text instead."})
            model_json = demo_classify(text or "")
            return JSONResponse(build_result(model_json))

        # REAL MODE: build content blocks for the model
        blocks = []
        if file is not None:
            raw = await file.read()
            b64 = base64.standard_b64encode(raw).decode("utf-8")
            ctype = (file.content_type or "").lower()
            if "pdf" in ctype:
                blocks.append({
                    "type": "document",
                    "source": {"type": "base64", "media_type": "application/pdf", "data": b64},
                })
            else:
                media = "image/png" if "png" in ctype else "image/jpeg"
                blocks.append({
                    "type": "image",
                    "source": {"type": "base64", "media_type": media, "data": b64},
                })
            blocks.append({"type": "text", "text": "Read this document and respond with the JSON object."})
        elif text:
            blocks.append({"type": "text", "text": f"Document text:\n\n{text}\n\nRespond with the JSON object."})
        else:
            return JSONResponse({"matched": False, "message": "No document provided."}, status_code=400)

        model_json = call_model(blocks)
        return JSONResponse(build_result(model_json))

    except Exception as e:
        import traceback
        traceback.print_exc()

        return JSONResponse(
            {
                "matched": False,
                "error": str(e),
                "message": "Something went wrong reading the document. Try again, or paste the text.",
            },
            status_code=500,
        )


@app.post("/api/faq")
async def faq(payload: dict = Body(...)):
    """Answer one of the suggested FAQ questions using current context."""
    question = (payload.get("question") or "").strip()
    profile = payload.get("profile") or {}
    document = payload.get("document")
    if not question:
        return JSONResponse({"answer": "Choose a question first."}, status_code=400)

    try:
        if DEMO_MODE:
            answer = demo_faq_answer(question, profile, document)
        else:
            answer = call_faq_model(question, profile, document)
        return JSONResponse({"answer": answer})
    except Exception:
        return JSONResponse(
            {"answer": "Something went wrong answering this question. Try again, or check an official source."},
            status_code=500,
        )


# ---- serve the frontend ----------------------------------------------------
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    return FileResponse("static/index.html")

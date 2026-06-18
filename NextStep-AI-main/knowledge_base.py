"""
CURATED CALIFORNIA + LA COUNTY KNOWLEDGE BASE
=============================================
This is the AUTHORITATIVE layer. The AI model does NOT write California legal
facts from its own memory. It only CLASSIFIES an uploaded document into one of
these doc_ids and EXTRACTS the deadline. The verified explanation, what-it-
unlocks, source URL, and source-check status all come from HERE.

SCOPE LEVELS
------------
- scope "CA" : applies statewide in California.
- scope "LA" : specific to Los Angeles County (DCFS / Probation / ILP Online).

VERIFICATION
------------
Each entry has "verified": "human" or "needs_review".
- "human"        = a teammate has checked this claim against its source_url.
- "needs_review" = drafted from research but NOT yet human-verified. Must be
                   confirmed before we honestly show it. See VERIFICATION_CHECKLIST.md.
"""

CA_KNOWLEDGE_BASE = {
    # ---------------- STATEWIDE CALIFORNIA DOCUMENTS ----------------
    "birth_certificate": {
        "name": "Certified birth certificate",
        "formal": "Vital record — certified copy",
        "scope": "CA", "category": "core_id", "is_owed": True,
        "plain": "This is official proof of who you are and when you were born. It is commonly needed for ID, benefits, school, work, and housing paperwork. If you do not have a copy, ask your caseworker how to request one before your case closes.",
        "unlocks": "A state ID, your Social Security card, job paperwork, and college enrollment.",
        "request_script": "Hi [caseworker name], I'm getting ready to age out and I still need a copy of my birth certificate. Can you help me request it or confirm how I should get it before my case closes?",
        "source_label": "LA County DCFS — Personal Documents",
        "source_url": "https://dcfs.lacounty.gov/youth/personal-documents/",
        "verified_as_of": None, "verified": "needs_review",
    },
    "social_security_card": {
        "name": "Social Security card",
        "formal": "Federal identification — original card",
        "scope": "CA", "category": "core_id", "is_owed": True,
        "plain": "Your Social Security number is commonly needed for jobs, government services, benefits, and financial paperwork. If your card is lost or you do not have access to it, ask your caseworker or guardian for help requesting a replacement.",
        "unlocks": "Legal employment, benefits applications, and FAFSA for college aid.",
        "request_script": "Hi [caseworker name], before my case closes I need help making sure I have access to my Social Security card or know how to request a replacement. Can we go over that?",
        "source_label": "LA County DCFS — Personal Documents",
        "source_url": "https://dcfs.lacounty.gov/youth/personal-documents/",
        "verified_as_of": None, "verified": "needs_review",
    },
    "ward_of_court_letter": {
        "name": "Ward of the Court verification letter",
        "formal": "Foster care verification — CDSS / county",
        "scope": "CA", "category": "benefit_key", "is_owed": True,
        "plain": "This letter confirms that you were in foster care or in the dependency system. It can help you prove former foster youth status when applying for benefits, school support, housing programs, or other services.",
        "unlocks": "Proof of former foster youth status for benefits, school support, and some housing or transition programs.",
        "request_script": "Hi [caseworker name], I'm preparing to age out and I still need proof of my former foster care status. Could we arrange for me to receive a verification letter before my case closes?",
        "source_label": "Youth Law Center — CA transition checklist",
        "source_url": "https://www.ylc.org/wp-content/uploads/2021/12/Transition-Planning-Check-List-for-Young-People-in-California.pdf",
        "verified_as_of": None, "verified": "needs_review",
    },
    "soc_162": {
        "name": "SOC 162 — Extended Foster Care agreement",
        "formal": "Mutual Agreement for Extended Foster Care (Non-Minor Dependent)",
        "scope": "CA", "category": "action_form", "is_owed": False,
        "plain": "This is the agreement that lets you stay in foster care until age 21 instead of leaving at 18. By signing, you become a \u201cNon-Minor Dependent\u201d and keep getting monthly housing support. In return, you agree to do at least one of: work part-time, go to school, be in a job-training program, or \u2014 if you have a documented medical condition \u2014 be exempt. Signing is how you keep your housing money.",
        "unlocks": "Monthly housing payments and continued support up to age 21 (extended foster care / AB 12).",
        "request_script": "",
        "source_label": "CDSS — Extended Foster Care (AB 12)",
        "source_url": "https://www.cdss.ca.gov/inforesources/foster-care/extended-foster-care-ab-12",
        "verified_as_of": None, "verified": "needs_review",
    },
    "health_education_summary": {
        "name": "Health & education records",
        "formal": "Medical, school, and placement-history records",
        "scope": "CA", "category": "record", "is_owed": True,
        "plain": "These are records about your health, school, placement history, and related documents. Before leaving care, ask your social worker what medical records, education records, and placement-history information you can receive or request.",
        "unlocks": "Enrolling in school, starting with new doctors, proving credits, and keeping your personal history organized.",
        "request_script": "Hi [caseworker name], before my case closes I'd like help collecting my medical records, education records, and placement-history information. Can you help me understand what I can receive and how to request it?",
        "source_label": "Advokids — information for foster youth",
        "source_url": "https://advokids.org/legal-tools/information-for-foster-youth/",
        "verified_as_of": None, "verified": "needs_review",
    },
    "tilp": {
        "name": "TILP — Transitional Independent Living Plan",
        "formal": "Transitional Independent Living Plan (updated every 6 months)",
        "scope": "CA", "category": "action_form", "is_owed": True,
        "plain": "This is your personal plan for life after care — your goals for housing, school, work, health, and support. In LA County policy, DCFS initiates TILP planning for youth and nonminor dependents age 16 and older in out-of-home care, and the TILP is updated at least every six months.",
        "unlocks": "Continued eligibility for independent living services and support payments.",
        "request_script": "Hi [caseworker name], I'd like to review and update my TILP. I want to make sure my plan is current so I stay eligible for the services tied to it. When can we go over it?",
        "source_label": "LA County DCFS policy 5951 — Transitional Independent Living Planning",
        "source_url": "https://policy.dcfs.lacounty.gov/Policy?id=5951",
        "verified_as_of": None, "verified": "needs_review",
    },

    # ---------------- LOS ANGELES COUNTY SPECIFIC ----------------
    "dcfs_5556": {
        "name": "DCFS 5556 — 6-Month Transition Plan (LA County)",
        "formal": "LA County DCFS 6-Month Transition Plan",
        "scope": "LA", "category": "action_form", "is_owed": True,
        "plain": "This is an LA County-specific form your social worker fills out with you. LA County requires it right around when you turn 17\u00bd, and again at 20\u00bd if you're in extended foster care. It maps out your plan for housing, money, and support before your case can move toward closing.",
        "unlocks": "Keeps your transition on track and is required before an LA County case can close.",
        "request_script": "Hi [caseworker name], I think I'm due for my DCFS 5556 six-month transition plan. Can we schedule time to fill it out together so my plan stays current?",
        "source_label": "LA County DCFS policy 5951",
        "source_url": "https://policy.dcfs.lacounty.gov/Policy?id=5951",
        "verified_as_of": None, "verified": "needs_review",
    },
    "transition_90_day": {
        "name": "90-Day Transition Plan (LA County)",
        "formal": "90-Day Transition Plan — CWS/CMS notebook",
        "scope": "LA", "category": "action_form", "is_owed": True,
        "plain": "This is your final exit plan, completed in the 90 days before you leave care. In LA County it's built into the county's case system, and the court legally cannot close your case unless this plan names a concrete, verified place where you'll live. That makes it one of the most important documents in your exit \u2014 it's tied directly to whether you have somewhere to go.",
        "unlocks": "A verified housing plan \u2014 required before the court can end its oversight.",
        "request_script": "Hi [caseworker name], I'd like to start my 90-Day Transition Plan. I want to make sure my housing is clearly written in, since I know the court needs a verified address before my case can close.",
        "source_label": "LA County DCFS policy 5776",
        "source_url": "https://policy.dcfs.lacounty.gov/Policy?id=5776",
        "verified_as_of": None, "verified": "needs_review",
    },
    "jv_365": {
        "name": "JV-365 — Termination of Juvenile Court Jurisdiction",
        "formal": "Form JV-365 (court jurisdiction termination)",
        "scope": "LA", "category": "legal_form", "is_owed": False,
        "plain": "This is the legal form that officially ends the dependency court's oversight of you, usually attached to the court report before your 21st birthday. It's a big moment: once this is processed, you're fully on your own legally. Make sure everything you're owed \u2014 documents, benefits, housing plan \u2014 is in place BEFORE this is finalized.",
        "unlocks": "Marks your formal exit from court oversight. Confirm everything else is done first.",
        "request_script": "Hi [caseworker name], before my JV-365 is filed and the court closes my case, can we double-check that I have all my documents and my housing and benefits are set up? I want to make sure nothing is missed before jurisdiction ends.",
        "source_label": "LA County DCFS policy 5813",
        "source_url": "https://policy.dcfs.lacounty.gov/Policy?id=5813",
        "verified_as_of": None, "verified": "needs_review",
    },
    "casey_life_skills": {
        "name": "Life skills services / assessment",
        "formal": "Independent Living Program life-skills planning",
        "scope": "LA", "category": "assessment", "is_owed": False,
        "plain": "This is about life-skills support connected to independent living planning. LA County DCFS policy describes life-skills services and support that can help with daily living, school, work, money, and self-sufficiency goals.",
        "unlocks": "A clearer independent-living plan and connection to ILP or life-skills support.",
        "request_script": "Hi [transition coordinator], I'd like help with life-skills planning and ILP support. Can you tell me what assessment, class, or service I should complete next?",
        "source_label": "LA County DCFS policy 6508 — Independent Living Program",
        "source_url": "https://policy.dcfs.lacounty.gov/Policy?id=6508",
        "verified_as_of": None, "verified": "needs_review",
    },
    "thp_plus": {
        "name": "THP-Plus / THP-NMD housing application",
        "formal": "Transitional Housing Program application (LA County partners)",
        "scope": "LA", "category": "housing", "is_owed": False,
        "plain": "This is paperwork for transitional housing programs for current or former foster youth. Depending on your status and age, programs such as THP-NMD, THP+FC, or THP-Plus may provide housing with case management or supportive services.",
        "unlocks": "A possible housing pathway with support services for current or former foster youth.",
        "request_script": "Hi [transition coordinator], I'd like to understand which transitional housing programs I may be able to apply for. Can you help me start the right application and find current openings?",
        "source_label": "California College Pathways — housing resources",
        "source_url": "https://cacollegepathways.org/housing-resources/",
        "verified_as_of": None, "verified": "needs_review",
    },
    "silp_approval": {
        "name": "SILP approval (rent your own place)",
        "formal": "Supervised Independent Living Placement — approval form",
        "scope": "LA", "category": "housing", "is_owed": False,
        "plain": "A SILP is one extended foster care housing option that may let an eligible young adult live more independently, such as in an apartment, shared housing, or college dorm, while receiving support. The placement must be approved by the social worker.",
        "unlocks": "A possible independent-living housing option while staying connected to extended foster care support.",
        "request_script": "Hi [caseworker name], I found a place I'd like to ask about as a possible SILP. Can we go over whether it can be approved and what steps are required?",
        "source_label": "CDSS — Extended Foster Care supports",
        "source_url": "https://cdss.ca.gov/inforesources/foster-care/financial-wellness/accessing-supports-and-resources",
        "verified_as_of": None, "verified": "needs_review",
    },
    "wic_827_records": {
        "name": "WIC 827 — your right to your own records",
        "formal": "Welfare & Institutions Code \u00a7827 — case file access",
        "scope": "LA", "category": "rights", "is_owed": True,
        "plain": "This is about accessing your case records. LA County DCFS explains that DCFS and Juvenile Court case records are confidential, and that youth can request access by submitting a declaration form. If you need your records, ask your caseworker or the Juvenile Court clerk which form and process applies to you.",
        "unlocks": "A way to request child welfare or juvenile court case records when you need them for school, benefits, identity, or personal history.",
        "request_script": "Hi [caseworker name], I'd like help requesting copies of my case or court records. Can you tell me which form I need and how to submit it?",
        "source_label": "LA County DCFS — Personal Documents",
        "source_url": "https://dcfs.lacounty.gov/youth/personal-documents/",
        "verified_as_of": None, "verified": "needs_review",
    },
}

HIDDEN_DOC_IDS = {"soc_162"}

SOURCE_AUDITS = {
    "birth_certificate": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS Personal Documents page for birth certificate use and request guidance.",
    },
    "social_security_card": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS Personal Documents page for Social Security card use and replacement steps.",
    },
    "ward_of_court_letter": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against the Youth Law Center California transition checklist for proof of former foster care status and vital documents guidance.",
    },
    "soc_162": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against CDSS Extended Foster Care AB 12 guidance and LA County DCFS policy 5813. This sample/test document remains hidden from the current UI.",
    },
    "health_education_summary": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against Advokids foster youth information page for medical, education, child welfare, juvenile court, and personal records guidance.",
    },
    "tilp": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS policy 5951 for TILP purpose and six-month update rule.",
    },
    "dcfs_5556": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS policy 5951 for 6-month transition plan timing.",
    },
    "transition_90_day": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS policy 5951 and policy 5776 for 90-day transition plan timing and court requirement.",
    },
    "jv_365": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS policy 5813 for JV-365 use before termination of juvenile court jurisdiction.",
    },
    "casey_life_skills": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "The original Casey Life Skills wording was not found in the cited policy, so this entry was revised to source-supported life-skills and ILP services language from LA County DCFS policy 6508.",
    },
    "thp_plus": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against California College Pathways housing resources and CDSS financial wellness guidance for THP-NMD, THP+FC, and THP-Plus housing support language.",
    },
    "silp_approval": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against CDSS financial wellness guidance for SILP as an extended foster care housing option approved by the social worker.",
    },
    "wic_827_records": {
        "status": "source_checked",
        "source_checked_as_of": "June 18, 2026",
        "note": "Checked against LA County DCFS Personal Documents page for case records access language.",
    },
}

# Order shown in each scope's checklist
CA_BUNDLE_ORDER = [
    "birth_certificate", "social_security_card", "ward_of_court_letter",
    "health_education_summary", "tilp",
]
LA_BUNDLE_ORDER = [
    "dcfs_5556", "transition_90_day", "jv_365", "casey_life_skills",
    "thp_plus", "silp_approval", "wic_827_records",
]

# ---------------- GEOGRAPHY ----------------
# States we have actually curated vs. honestly refuse.
SUPPORTED_STATES = {"CA": "California"}

# All US states, so the user always sees their own (and gets an honest refusal
# for any we haven't verified). This is intentional: showing every state and
# refusing the unverified ones IS the responsible-AI design.
ALL_STATES = {
    "AL":"Alabama","AK":"Alaska","AZ":"Arizona","AR":"Arkansas","CA":"California",
    "CO":"Colorado","CT":"Connecticut","DE":"Delaware","FL":"Florida","GA":"Georgia",
    "HI":"Hawaii","ID":"Idaho","IL":"Illinois","IN":"Indiana","IA":"Iowa","KS":"Kansas",
    "KY":"Kentucky","LA":"Louisiana","ME":"Maine","MD":"Maryland","MA":"Massachusetts",
    "MI":"Michigan","MN":"Minnesota","MS":"Mississippi","MO":"Missouri","MT":"Montana",
    "NE":"Nebraska","NV":"Nevada","NH":"New Hampshire","NJ":"New Jersey","NM":"New Mexico",
    "NY":"New York","NC":"North Carolina","ND":"North Dakota","OH":"Ohio","OK":"Oklahoma",
    "OR":"Oregon","PA":"Pennsylvania","RI":"Rhode Island","SC":"South Carolina",
    "SD":"South Dakota","TN":"Tennessee","TX":"Texas","UT":"Utah","VT":"Vermont",
    "VA":"Virginia","WA":"Washington","WV":"West Virginia","WI":"Wisconsin","WY":"Wyoming",
}

# California counties. LA is fully built; others are honestly softened.
SUPPORTED_COUNTIES = {"Los Angeles"}
CA_COUNTIES = [
    "Alameda","Contra Costa","Fresno","Kern","Los Angeles","Orange","Riverside",
    "Sacramento","San Bernardino","San Diego","San Francisco","San Joaquin",
    "Santa Clara","Ventura","Other county",
]

def valid_doc_ids():
    return [doc_id for doc_id in CA_KNOWLEDGE_BASE.keys() if doc_id not in HIDDEN_DOC_IDS]

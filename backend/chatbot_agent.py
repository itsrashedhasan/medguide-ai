# backend/chatbot_agent.py
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from groq import Groq

from .db import get_db, Chat

# ---------- load env early ----------
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# ---------- intent detection (broad, includes diabetes + thyroid) ----------
MEDICAL_TERMS = r"(fever|cough|cold|flu|sore\s*throat|runny\s*nose|headache|migraine|pain|ache|nausea|vomit|diarrh|rash|itch|allerg|asthma|breath|shortness|dyspnea|fatigue|weakness|dizziness|faint|edema|swelling|bleeding|infection|antibiotic|antihistamine|paracetamol|acetaminophen|ibuprofen|tablet|capsule|syrup|dose|dosage|mg\b|ml\b|medicine|medication|drug|vaccine|vaccination|immuni|side\s*effect|contraindication|therapy|treatment|diagnos|prognos|prevention|risk|test|scan|x-?ray|mri|ct|ultrasound|report|lab|diet|nutrition|exercise)"

BODY_PARTS = r"(head|brain|eye|ear|nose|throat|neck|thyroid|goit(re|er)?|chest|heart|lung|abdomen|stomach|liver|kidney|renal|pancreas|spleen|intestin|colon|rectum|anus|bladder|prostate|uter(us|i)|ovary|cervix|breast|skin|back|spine|shoulder|elbow|wrist|hand|hip|knee|ankle|foot|tooth|teeth|gum|mouth|tongue)"

LABS = r"(cbc|hb\b|hba1c|a1c|lipid|lft|kft|rft|creatinine|bun|alt|ast|sgpt|sgot|bilirubin|tsh|t3|t4|ft3|ft4|vitamin\s*d|vitamin\s*b12|urinalysis|urine\s*test|stool\s*test|ecg|ekg|echo|spirometry|troponin|glucose|ogtt|gtt)"

CONDITIONS = r"(diabet|hyperglyc|hypoglyc|hypertension|bp|blood\s*pressure|asthma|copd|pneumonia|tb|tubercu|covid|influenza|dengue|malaria|typhoid|cholera|hepatitis|hiv|aids|cancer|tumou?r|stroke|tia|seizure|epilep|migraine|ulcer|gastritis|acid|reflux|gerd|uti|kidney\s*stone|renal\s*stone|gall\s*stone|appendici|pancreatit|arthritis|osteoarth|ra\b|gout|anemia|depress|anxiety|bipolar|dermatitis|eczema|psoriasis|thyroid|hypo\s*thyroid|hyper\s*thyroid|hashimoto|graves|goit(re|er))"

GENERIC_HEALTH = r"(symptom|cause|treat|management|care|medicine|medication|disease|condition|disorder|health|clinic|doctor|physician|nurse|patient|dose|dosage|how\s+to\s+treat|what\s+is\b)"

MENTAL_HEALTH_TERMS = r"\b(stress|anxiety|depress|insomnia|mental health|therapy|therapist|psychologist|counseling|mood swing|panic attack|feeling down|overwhelmed|hopeless)\b"


MEDICAL_RE = re.compile(
    rf"({MEDICAL_TERMS}|{BODY_PARTS}|{LABS}|{CONDITIONS}|{GENERIC_HEALTH}|{MENTAL_HEALTH_TERMS})",
    re.I,
)

ASSISTANT_Q_RE = re.compile(
    r"\b(are\s*you\s*(a\s*)?medical\s*assistant|who\s*are\s*you|what\s*can\s*you\s*do)\b",
    re.I,
)
GREETING_RE = re.compile(r"^\s*(hi|hello|hey|sala(m|am)|assalam|hola|yo)\b", re.I)

def is_medical_query(q: str) -> bool:
    return bool(MEDICAL_RE.search(q))

def is_assistant_question(q: str) -> bool:
    return bool(ASSISTANT_Q_RE.search(q))

def is_greeting(q: str) -> bool:
    return bool(GREETING_RE.match(q.strip()))

def is_too_vague(q: str) -> bool:
    return len(q.split()) < 3 and not MEDICAL_RE.search(q)

# ---------- LLM client ----------
def get_client() -> Groq:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        # last-chance load
        load_dotenv(ROOT / ".env", override=False)
        key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Put it in src/.env and restart the server.")
    return Groq(api_key=key)

SYSTEM_PROMPT = (
    "You are a careful medical assistant. Be concise, evidence-informed, and use plain language. "
    "Only discuss general health guidance; do not provide prescriptions."
)

# We ask the model for **JSON**, then render to Markdown ourselves to guarantee structure.
JSON_INSTRUCTIONS = (
    "Return ONLY JSON with keys: summary, causes, now, otc, red_flags, non_urgent, next_steps. "
    "Each value except 'summary' should be a short array of bullet strings. "
    "Example: {"
    "\"summary\":\"two-sentence overview\","
    "\"causes\":[\"cause 1\",\"cause 2\"],"
    "\"now\":[\"step 1\"],"
    "\"otc\":[\"option 1\"],"
    "\"red_flags\":[\"danger sign\"],"
    "\"non_urgent\":[\"see doctor if...\"],"
    "\"next_steps\":[\"follow-up action\"]}"
)

def render_markdown(d: dict) -> str:
    # Normalize fields and render with **bold** section titles
    def list_section(title: str, arr: list[str] | None) -> str:
        if not arr:
            return f"**{title}** —"
        lines = "\n".join(f"- {x}" for x in arr if str(x).strip())
        return f"**{title}**\n{lines}"

    summary = (d.get("summary") or "").strip() or "—"
    causes = d.get("causes") or []
    now = d.get("now") or []
    otc = d.get("otc") or []
    red = d.get("red_flags") or []
    non_urgent = d.get("non_urgent") or []
    next_steps = d.get("next_steps") or []

    disclaimer = (
        "**Disclaimer** This information is educational and not a diagnosis. "
        "If symptoms are severe, new, or worsening, seek in-person medical care."
    )

    parts = [
        f"**Summary** {summary}",
        list_section("Possible causes", causes),
        list_section("What you can do now", now),
        list_section("Safe OTC options (adults)", otc),
        list_section("Red flags — seek urgent care if:", red),
        list_section("When to see a doctor (non-urgent)", non_urgent),
        list_section("Next Steps", next_steps),
        disclaimer,
    ]
    return "\n\n".join(parts)

async def generate_answer(question: str) -> str:
    client = get_client()
    model = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"User question: {question}\n\n"
                        f"{JSON_INSTRUCTIONS}\n"
                        "Focus on likely, common causes first; be specific but concise. "
                        "Do not mention that you are returning JSON."
                    ),
                },
            ],
        )
        raw = resp.choices[0].message.content.strip()

        # Some models may wrap JSON in code fences; strip them if present.
        if raw.startswith("```"):
            raw = raw.strip("`")
            # remove possible "json\n" prefix
            if raw.lower().startswith("json"):
                raw = raw[4:].lstrip()

        data = {}
        try:
            data = json.loads(raw)
        except Exception:
            # Fallback: put everything in summary, rest dashes
            data = {
                "summary": raw,
                "causes": [],
                "now": [],
                "otc": [],
                "red_flags": [],
                "non_urgent": [],
                "next_steps": [],
            }

        return render_markdown(data)

    except Exception as e:
        print("LLM error:", e)
        return (
            "**Summary** Sorry — I couldn’t generate an answer right now. Please try again.\n\n"
            "**Possible causes** —\n\n"
            "**What you can do now** —\n\n"
            "**Safe OTC options (adults)** —\n\n"
            "**Red flags — seek urgent care if:** —\n\n"
            "**When to see a doctor (non-urgent)** —\n\n"
            "**Next Steps** —\n\n"
            "**Disclaimer** This information is educational and not a diagnosis. "
            "If symptoms are severe, new, or worsening, seek in-person medical care."
        )

# ---------- API models ----------
class ChatIn(BaseModel):
    question: str

class ChatOut(BaseModel):
    answer: str

# ---------- Route ----------
@router.post("/text", response_model=ChatOut)
async def chat_text(body: ChatIn, db: AsyncSession = Depends(get_db)) -> ChatOut:
    q = (body.question or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question is empty")

    # Route based on intent
    if is_assistant_question(q):
        msg = (
            "Yes — I’m a medical assistant focused on health-related questions. "
            "Ask me about symptoms, medications, labs, or general care."
        )
        return ChatOut(answer=msg)
    
    if is_greeting(q):
        msg = (
            "Hello — I’m a medical assistant focused on health-related questions. "
            "Ask me about symptoms, medications, labs, or general care."
        )
        return ChatOut(answer=msg)

    if not is_medical_query(q):
        msg = (
            "I’m a medical assistant and only handle health-related questions. "
            "Please ask about symptoms, medications, lab results, or general care."
        )
        return ChatOut(answer=msg)

    # Medical query → generate structured answer
    answer = await generate_answer(q)

    # Save Q/A (set user_id via auth if you have it)
    rec = Chat(question=q, answer=answer, user_id=1)
    db.add(rec)
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        print("DB commit error:", e)

    return ChatOut(answer=answer)

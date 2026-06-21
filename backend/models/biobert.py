"""BioBERT Q&A loader with safe fallback to DistilBERT.
The answer_question function adds a safety disclaimer when needed.
"""
from typing import Optional
from transformers import pipeline

_biobert_pipe = None
_fallback_pipe = None

BIOBERT_MODEL = "dmis-lab/biobert-base-cased-v1.1"
FALLBACK_MODEL = "distilbert-base-uncased-distilled-squad"

SAFE_SUFFIX = (
    "\n\nThis information is educational and not a diagnosis. "
    "If symptoms are severe, new, or worsening, seek in-person medical care."
)


def _load_pipe(model_name: str):
    return pipeline("question-answering", model=model_name, tokenizer=model_name)


def ensure_loaded():
    global _biobert_pipe, _fallback_pipe
    if _biobert_pipe is None:
        try:
            _biobert_pipe = _load_pipe(BIOBERT_MODEL)
        except Exception:
            _biobert_pipe = None
    if _fallback_pipe is None:
        try:
            _fallback_pipe = _load_pipe(FALLBACK_MODEL)
        except Exception:
            _fallback_pipe = None


def answer_question(question: str, context: Optional[str] = None) -> str:
    ensure_loaded()
    ctx = context or (
        "You are a careful medical assistant. Provide concise, evidence-informed guidance. "
        "When unsure, recommend seeing a clinician."
    )

    pipe = _biobert_pipe or _fallback_pipe
    if pipe is None:
        return (
            "Model not available right now. Try again after installing transformers weights."
            + SAFE_SUFFIX
        )

    try:
        result = pipe({"question": question, "context": ctx})
        text = result.get("answer", "I am not sure.")
    except Exception:
        text = "I couldn't generate an answer at the moment."
    return text.strip() + " " + SAFE_SUFFIX

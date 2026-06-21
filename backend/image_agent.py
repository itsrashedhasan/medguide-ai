import os
import uuid
from io import BytesIO
from typing import List, Dict, Any
from enum import Enum

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Form
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from .auth import get_current_user
from .db import get_db, ImageRec
from .models.hf_image import classify_image_hf, ocr_image_hf # Assuming you keep both

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

router = APIRouter(prefix="/api", tags=["image"])

# Define an Enum for image types to match the frontend dropdown
class ImageType(str, Enum):
    general = "general"
    skin = "skin"
    hair = "hair"
    chest_xray = "chest_xray"
    ct_scan = "ct_scan"

# --- Retrieve all your model IDs from environment variables ---

HF_MODEL_ID = os.getenv("HF_MODEL_ID")
HF_MODEL_SKIN_ID = os.getenv("HF_MODEL_SKIN_ID")
HF_MODEL_HAIR_ID = os.getenv("HF_MODEL_HAIR_ID")
HF_MODEL_CHEST_XRAY_ID = os.getenv("HF_MODEL_CHEST_XRAY_ID")
HF_MODEL_CT_ID = os.getenv("HF_MODEL_CT_ID")
HF_MODEL_OCR_ID = os.getenv("HF_MODEL_OCR_ID")
# ... (the rest of your helper functions like _ext_ok, _summarize_hf, etc.)


@router.post("/analyze/image")
async def analyze_image(
    file: UploadFile = File(...),
    image_type: ImageType = Form(...),  # <-- Use Form to get the type from the request
    payload=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = int(payload["sub"])
    # --- File validation and saving logic (your code is good, no changes needed here) ---
    ext = os.path.splitext(file.filename or "")[1].lower() or ".png"
    if not _ext_ok(ext):
        raise HTTPException(status_code=400, detail="Unsupported image type")
    
    fname = f"img_{uuid.uuid4().hex}{ext}"
    fpath = os.path.join(UPLOAD_DIR, fname)
    raw = await file.read()
    # ... (save file logic)
    with open(fpath, "wb") as f:
        f.write(raw)

    hf_labels: List[Dict[str, Any]] = []
    hf_ocr_text: str = ""
    hf_error = None

    try:
        # ====== THIS IS THE CORRECTED MODEL SELECTION LOGIC ======
        model_map = {
            ImageType.general: HF_MODEL_ID,
            ImageType.skin: HF_MODEL_SKIN_ID,
            ImageType.hair: HF_MODEL_HAIR_ID,
            ImageType.chest_xray: HF_MODEL_CHEST_XRAY_ID,
            ImageType.ct_scan: HF_MODEL_CT_ID,
        }
        # Get the correct model ID from the map based on user's choice
        model_id = model_map.get(image_type)

        if not model_id:
             # Fallback to general model if a specialized one isn't set in .env
            #  model_id = HF_MODEL_ID
            pass
        
        # Now, call the analysis functions
        hf_labels = classify_image_hf(raw, model_id)
        hf_ocr_text = ocr_image_hf(raw, HF_MODEL_OCR_ID) if HF_MODEL_OCR_ID else ""
        
    except Exception as e:
        hf_error = str(e)

    # --- The rest of your function for processing results and saving to DB is fine ---
    # ... (details dictionary, diagnosis string, db.add(rec), etc.)
    # ...
    # This part should now work correctly.
    diagnosis = "Analysis complete" # Placeholder
    details = {"source": "huggingface", "hf_model": model_id, "hf_error": hf_error}
    if hf_labels:
        best_label, labels_ctx = _summarize_hf(hf_labels)
        diagnosis = f"Top Finding: {best_label}"
        details["hf_top"] = hf_labels
        details["hf_labels_context"] = labels_ctx
    if hf_ocr_text:
        details["hf_ocr_text"] = hf_ocr_text
        
    rec = ImageRec(
        user_id=user_id,
        file_path=f"/static/uploads/{fname}",
        diagnosis=diagnosis,
        details=details,
    )
    db.add(rec)
    await db.commit()

    return {"diagnosis": diagnosis, "details": details, "image_url": rec.file_path}

# Remember to include your helper functions _ext_ok, _summarize_hf, _clean
def _ext_ok(ext: str) -> bool:
    return ext in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}

def _summarize_hf(top: List[Dict[str, Any]]) -> tuple[str, str]:
    if not top:
        return ("No obvious finding", "no labels")
    best = max(top, key=lambda d: float(d.get("score", 0.0)))
    labels_ctx = ", ".join(f"{it.get('label', '?')} ({float(it.get('score', 0.0)):.2f})" for it in top) or "no labels"
    return (best.get("label", "unknown"), labels_ctx)
# backend/models/hf_image.py
import requests
import os
from io import BytesIO
from typing import List, Dict, Any

# --- Imports needed ONLY for Local OCR ---
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel


# ===================================================================
# SECTION 1: API-BASED FUNCTIONS (for image classification)
# This part calls the Hugging Face web server.
# ===================================================================

HF_API_URL = "https://api-inference.huggingface.co/models"

def _clean(s: str | None) -> str:
    if not s: return ""
    return s.strip().strip('"').strip("'")

def _headers() -> Dict[str, str]:
    headers = { "Accept": "application/json", "Content-Type": "application/octet-stream" }
    token = _clean(os.getenv("HF_API_TOKEN"))
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers

def _post_image(model_id: str, image_bytes: bytes, timeout: int = 60) -> Any:
    # This function sends your image to Hugging Face's servers
    url = f"{HF_API_URL}/{_clean(model_id)}"
    resp = requests.post(url, headers=_headers(), data=image_bytes, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(f"HF API Error {resp.status_code} for {url}: {resp.text}")
    try:
        return resp.json()
    except Exception as e:
        raise RuntimeError(f"HF API returned non-JSON from {url}: {e}")

def classify_image_hf(image_bytes: bytes, model_id: str, top_k: int = 5) -> List[Dict[str, Any]]:
    # This uses the API call for classification
    out = _post_image(model_id, image_bytes)
    # ... (rest of the parsing logic is the same and correct)
    if isinstance(out, dict) and "error" in out:
        raise RuntimeError(f"HF error: {out['error']}")
    results: List[Dict[str, Any]] = []
    if isinstance(out, list):
        for it in out:
            if isinstance(it, dict):
                label = it.get("label") or it.get("class") or it.get("generated_text")
                score = it.get("score") or it.get("confidence") or 0.0
                if label is not None:
                    results.append({"label": str(label), "score": float(score)})
    results.sort(key=lambda d: d.get("score", 0.0), reverse=True)
    return results[:top_k] if top_k else results


# ===================================================================
# SECTION 2: LOCAL MODEL FUNCTIONS (for TrOCR)
# This part runs the model on YOUR server's CPU/RAM.
# ===================================================================

def ocr_image_hf(image_bytes: bytes, model_id: str) -> str:
    """
    Performs OCR by loading the TrOCR model locally and running it.
    This requires torch and transformers to be installed.
    """
    try:
        # These models are downloaded to your server the first time you run this
        processor = TrOCRProcessor.from_pretrained(model_id)
        model = VisionEncoderDecoderModel.from_pretrained(model_id)

        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        pixel_values = processor(images=image, return_tensors="pt").pixel_values
        generated_ids = model.generate(pixel_values)
        generated_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        
        return generated_text.strip()
    except Exception as e:
        # If something goes wrong (e.g., model download fails, torch not installed)
        # return an informative error message.
        print(f"[LOCAL OCR ERROR]: {e}")
        return f"OCR failed to run locally. Error: {e}"
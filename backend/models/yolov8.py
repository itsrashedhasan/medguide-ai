"""YOLOv8 lesion detection wrapper with graceful fallback.
If ultralytics or weights are unavailable, return no detections.
"""
from typing import List, Dict, Any
import os

try:
    from ultralytics import YOLO
    _HAS_YOLO = True
except Exception:
    _HAS_YOLO = False

_model = None


def ensure_loaded(weights_path: str = "yolov8n.pt"):
    global _model
    if _model is None and _HAS_YOLO and os.getenv("ENABLE_YOLO", "false").lower() == "true":
        try:
            _model = YOLO(weights_path)
        except Exception:
            _model = None


def detect(image_path: str) -> List[Dict[str, Any]]:
    ensure_loaded()
    if _model is None:
        return []
    try:
        results = _model(image_path)
        dets = []
        for r in results:
            boxes = getattr(r, "boxes", None)
            if boxes is None:
                continue
            for b in boxes:
                xyxy = b.xyxy[0].tolist()  # [x1, y1, x2, y2]
                conf = float(b.conf[0].item()) if getattr(b, "conf", None) is not None else 0.0
                cls = int(b.cls[0].item()) if getattr(b, "cls", None) is not None else -1
                dets.append({"box": xyxy, "confidence": conf, "class_id": cls})
        return dets
    except Exception:
        return []

"""DenseNet121 classifier stub using torchvision with a tiny label map.
If pretrained weights unavailable, returns a safe fallback.
"""
from typing import List, Tuple
import torch
import torchvision.transforms as T
from PIL import Image

try:
    from torchvision.models import densenet121, DenseNet121_Weights
    _HAS_WEIGHTS = True
except Exception:
    _HAS_WEIGHTS = False

_LABELS = ["normal", "pneumonia", "uncertain"]

_device = torch.device("cpu")
_transform = T.Compose([
    T.Resize((224, 224)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

_model = None

def ensure_loaded():
    global _model
    if _model is None and _HAS_WEIGHTS:
        try:
            _model = densenet121(weights=DenseNet121_Weights.IMAGENET1K_V1)
            _model.eval()
        except Exception:
            _model = None


def predict_topk(img: Image.Image, k: int = 3) -> List[Tuple[str, float]]:
    ensure_loaded()
    if _model is None:
        return [("needs_manual_review", 1.0)]

    with torch.no_grad():
        x = _transform(img).unsqueeze(0)
        logits = _model(x)
        probs = torch.softmax(logits, dim=1).squeeze(0)
        # Map to our tiny label set (placeholder)
        # This is a demo mapping: pick a few indices as surrogates
        idx_normal, idx_pneu, idx_uncertain = 0, 1, 2
        vals = [
            ("normal", float(probs[idx_normal].item())),
            ("pneumonia", float(probs[idx_pneu].item())),
            ("uncertain", float(probs[idx_uncertain].item())),
        ]
        vals.sort(key=lambda t: t[1], reverse=True)
        return vals[:k]

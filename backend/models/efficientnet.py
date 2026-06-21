"""EfficientNet_b0 classifier stub using torchvision with placeholder labels.
If pretrained weights unavailable, returns safe fallback.
"""
from typing import List, Tuple
import torch
import torchvision.transforms as T
from PIL import Image

try:
    from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights
    _HAS_WEIGHTS = True
except Exception:
    _HAS_WEIGHTS = False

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
            _model = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1)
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
        # Demo mapping to three conditions
        idx_a, idx_b, idx_c = 0, 1, 2
        vals = [
            ("normal", float(probs[idx_a].item())),
            ("possible_inflammation", float(probs[idx_b].item())),
            ("uncertain", float(probs[idx_c].item())),
        ]
        vals.sort(key=lambda t: t[1], reverse=True)
        return vals[:k]

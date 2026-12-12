"""Leaf-photo disease diagnosis with the MMNet TensorFlow Lite model.

Put the model at models/mmnet.tflite and its class names at models/labels.json
(a JSON list, in output order). Labels use the PlantVillage style
"Crop___Disease". Any image classifier exported to TFLite with a single image
input works.
"""

from __future__ import annotations

import io
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .weather import ToolError


class LeafClassifier:
    def __init__(self, model_path: Path, labels_path: Path) -> None:
        if not model_path.exists():
            raise ToolError(
                f"Leaf model not found at {model_path}. Copy your MMNet .tflite file there."
            )
        self.labels: list[str] = json.loads(labels_path.read_text(encoding="utf-8"))
        self.interpreter = _load_interpreter(str(model_path))
        self.interpreter.allocate_tensors()
        self.inp = self.interpreter.get_input_details()[0]
        self.out = self.interpreter.get_output_details()[0]
        _, self.height, self.width, _ = self.inp["shape"]

    def preprocess(self, image_bytes: bytes) -> np.ndarray:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((self.width, self.height))
        x = np.asarray(img, dtype=np.float32)[None, ...]
        dtype = self.inp["dtype"]
        if dtype == np.float32:
            return x / 255.0
        # Quantised (int8/uint8) model: map 0..1 floats with the input scale/zero point.
        scale, zero = self.inp["quantization"]
        q = x / 255.0 / (scale or 1) + zero
        return np.clip(np.round(q), np.iinfo(dtype).min, np.iinfo(dtype).max).astype(dtype)

    def predict(self, image_bytes: bytes, top_k: int = 3) -> list[tuple[str, float]]:
        self.interpreter.set_tensor(self.inp["index"], self.preprocess(image_bytes))
        self.interpreter.invoke()
        y = self.interpreter.get_tensor(self.out["index"])[0].astype(np.float32)
        if self.out["dtype"] != np.float32:
            scale, zero = self.out["quantization"]
            y = (y - zero) * scale
        if y.min() < 0 or abs(float(y.sum()) - 1) > 1e-3:  # logits -> probabilities
            e = np.exp(y - y.max())
            y = e / e.sum()
        idx = np.argsort(-y)[:top_k]
        return [(self.labels[i], float(y[i])) for i in idx]


def _load_interpreter(path: str):
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:
        try:
            from tflite_runtime.interpreter import Interpreter  # type: ignore
        except ImportError:
            try:
                from tensorflow.lite import Interpreter  # type: ignore
            except ImportError as e:
                raise ToolError("No TFLite runtime installed. Run: pip install '.[leaf]'") from e
    return Interpreter(model_path=path)


@lru_cache
def get_classifier(model_path: str, labels_path: str) -> LeafClassifier:
    return LeafClassifier(Path(model_path), Path(labels_path))


def pretty_label(label: str) -> tuple[str, str]:
    crop, _, disease = label.partition("___")
    crop = crop.replace("_", " ").replace(",", "").strip()
    disease = disease.replace("_", " ").strip() or "unknown"
    return crop, disease


def diagnose_leaf(
    image_bytes: bytes, classifier: LeafClassifier, min_confidence: float = 0.5
) -> dict:
    preds = classifier.predict(image_bytes)
    crop, disease = pretty_label(preds[0][0])
    confident = preds[0][1] >= min_confidence
    return {
        "crop": crop,
        "disease": disease,
        "healthy": "healthy" in disease.lower(),
        "confidence": round(preds[0][1], 3),
        "confident": confident,
        "alternatives": [
            {"label": " - ".join(pretty_label(lbl)), "confidence": round(p, 3)}
            for lbl, p in preds[1:]
        ],
        "note": ""
        if confident
        else "Low confidence: ask for a clearer photo of a single leaf "
        "in daylight, or confirm with the local KVK.",
        "source": "MMNet leaf disease model (TFLite)",
    }

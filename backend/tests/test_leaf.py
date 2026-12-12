import io

import numpy as np
from PIL import Image

from app.tools.leaf import LeafClassifier, diagnose_leaf, pretty_label


class FakeInterpreter:
    def __init__(self, probs, dtype=np.float32, quant=(0.0, 0)):
        self.probs = np.array([probs], dtype=np.float32)
        self.dtype = dtype
        self.quant = quant
        self.seen = None

    def get_input_details(self):
        return [
            {
                "index": 0,
                "shape": np.array([1, 8, 8, 3]),
                "dtype": self.dtype,
                "quantization": self.quant,
            }
        ]

    def get_output_details(self):
        return [{"index": 1, "dtype": np.float32, "quantization": (0.0, 0)}]

    def set_tensor(self, idx, x):
        self.seen = x

    def invoke(self):
        pass

    def get_tensor(self, idx):
        return self.probs


def make_classifier(probs, **kw):
    clf = LeafClassifier.__new__(LeafClassifier)
    clf.labels = ["Tomato___Early_blight", "Tomato___healthy", "Potato___Late_blight"]
    clf.interpreter = FakeInterpreter(probs, **kw)
    clf.inp = clf.interpreter.get_input_details()[0]
    clf.out = clf.interpreter.get_output_details()[0]
    clf.height = clf.width = 8
    return clf


def jpeg():
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), (30, 160, 40)).save(buf, "JPEG")
    return buf.getvalue()


def test_diagnosis_top_class():
    clf = make_classifier([0.9, 0.07, 0.03])
    d = diagnose_leaf(jpeg(), clf)
    assert (d["crop"], d["disease"], d["confident"]) == ("Tomato", "Early blight", True)
    assert clf.interpreter.seen.shape == (1, 8, 8, 3)
    assert clf.interpreter.seen.max() <= 1.0


def test_low_confidence_flagged():
    d = diagnose_leaf(jpeg(), make_classifier([0.4, 0.35, 0.25]))
    assert not d["confident"] and d["note"]


def test_logits_are_softmaxed():
    preds = make_classifier([2.0, -1.0, 0.5]).predict(jpeg())
    assert abs(sum(p for _, p in preds) - 1) < 1e-5


def test_int8_input_quantised():
    clf = make_classifier([0.1, 0.8, 0.1], dtype=np.int8, quant=(1 / 255, -128))
    d = diagnose_leaf(jpeg(), clf)
    assert d["healthy"]
    assert clf.interpreter.seen.dtype == np.int8


def test_pretty_label():
    assert pretty_label("Corn_(maize)___Common_rust_") == ("Corn (maize)", "Common rust")

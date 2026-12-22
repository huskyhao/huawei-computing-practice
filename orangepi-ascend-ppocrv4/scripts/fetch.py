"""Download the registered recognition graph. No model is bundled."""
import hashlib
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = ("https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.7.0/"
       "onnx/PP-OCRv4/rec/ch_PP-OCRv4_rec_infer.onnx")
SHA = "48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b"
MODEL = ROOT / "models/rec.onnx"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def acquire():
    MODEL.parent.mkdir(exist_ok=True)
    if not MODEL.exists():
        with urlopen(URL, timeout=120) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != SHA:
            raise ValueError("Unexpected ONNX digest")
        with MODEL.open("xb") as f:
            f.write(payload)
    if digest(MODEL) != SHA:
        raise ValueError("Check models/rec.onnx against the upstream registry")
    print(SHA, MODEL.name, MODEL.stat().st_size, flush=True)


if __name__ == "__main__":
    acquire()

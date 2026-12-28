import base64, hashlib, io
import numpy as np
from PIL import Image, ImageChops, ExifTags

Image.MAX_IMAGE_PIXELS = 30_000_000
AI_MARKS = [b"trainedAlgorithmicMedia", b"Stable Diffusion", b"Midjourney", b"DALL-E", b"ComfyUI", b"Negative prompt:"]

def _uri(a: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(a.astype(np.uint8)).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def analyze(data: bytes) -> dict:
    src = Image.open(io.BytesIO(data))
    if src.format not in ("JPEG", "PNG", "WEBP"):
        raise ValueError("Use a JPG, PNG or WEBP image")
    exif = {str(ExifTags.TAGS.get(k, k)): str(v)[:80] for k, v in src.getexif().items()}
    img = src.convert("RGB")
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    ela = np.asarray(ImageChops.difference(img, Image.open(buf)), dtype=float)
    spec = np.abs(np.fft.fftshift(np.fft.fft2(np.asarray(img.convert("L"), dtype=float))))
    h, w = spec.shape
    y, x = np.ogrid[:h, :w]
    high = np.hypot((y - h / 2) / h, (x - w / 2) / w) > 0.3
    small = img.convert("L").resize((9, 8))
    px = np.asarray(small, dtype=int)
    phash = f"{int(''.join('1' if b else '0' for b in (px[:, 1:] > px[:, :-1]).flat), 2):016x}"
    marks = [m.decode() for m in AI_MARKS if m in data]
    c2pa = b"c2pa" in data
    return {
        "sha256": hashlib.sha256(data).hexdigest(), "dhash": phash,
        "resolution": f"{src.width}x{src.height}", "mime": Image.MIME[src.format], "size": len(data),
        "exif_fields": len(exif), "software": exif.get("Software"),
        "c2pa": "present_not_validated" if c2pa else "missing_inconclusive",
        "ai_markers": marks,
        "ela_score": round(float(min(ela.std() / 8, 1)), 3),
        "fft_score": round(float(min(spec[high].mean() / (spec.mean() + 1e-9), 1)), 3),
        "heatmap": _uri(np.clip(ela * 20, 0, 255)),
    }

def verdict(s: dict) -> dict:
    if s["ai_markers"]:
        return {"verdict": "likely_ai_generated", "basis": "File declares a generator", "suspicion": 0.9}
    score = round(0.6 * s["ela_score"] + 0.4 * s["fft_score"], 3)
    return {"verdict": "inconclusive_needs_review", "suspicion": score,
            "basis": "Heuristics only, uncalibrated; no trained detector loaded"}

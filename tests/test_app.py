import io
from fastapi.testclient import TestClient
from PIL import Image
from backend.main import app

def test_scan(monkeypatch):
    for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    b = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(b, "PNG")
    r = TestClient(app).post("/api/v1/analyze/image", files={"file": ("a.png", b.getvalue())})
    assert r.status_code == 200 and r.json()["llm"] == "rules"

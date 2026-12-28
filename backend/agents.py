import json, os
import httpx

SYSTEM = ("You are a skeptical media-forensics reporter. In under 120 words explain these signals. "
          "Never change the verdict or claim proof. Missing metadata is inconclusive. Mention recompression false positives.")

async def _groq(c, key, text):
    r = await c.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {key}"},
        json={"model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
              "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

async def _gemini(c, key, text):
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    r = await c.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key},
        json={"systemInstruction": {"parts": [{"text": SYSTEM}]}, "contents": [{"parts": [{"text": text}]}]})
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

async def _anthropic(c, key, text):
    r = await c.post("https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
        json={"model": os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5"), "max_tokens": 1000,
              "system": SYSTEM, "messages": [{"role": "user", "content": text}]})
    r.raise_for_status()
    return next(b["text"] for b in r.json()["content"] if b["type"] == "text")

async def report(signals: dict, result: dict) -> tuple[str, str]:
    text = json.dumps({**{k: v for k, v in signals.items() if k != "heatmap"}, **result})
    async with httpx.AsyncClient(timeout=30) as c:
        for name, fn in (("GROQ", _groq), ("GEMINI", _gemini), ("ANTHROPIC", _anthropic)):
            if key := os.getenv(f"{name}_API_KEY"):
                try:
                    return await fn(c, key, text), name.lower()
                except Exception as e:
                    print(f"{name} failed: {type(e).__name__}")
    return f"{result['basis']}. Treat this as triage and get a human review.", "rules"

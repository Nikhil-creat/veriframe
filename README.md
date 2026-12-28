# VeriFrame X
Image forensics triage: hashing, metadata and C2PA presence, ELA, FFT, duplicate check, LLM summary (Groq, then Gemini, then Anthropic, then rules).

```mermaid
flowchart LR
  UI --> API --> Forensics --> Reporter --> SQLite
```
## Run
`cp .env.example .env`, add a key, `pip install -r requirements.txt`, `make dev`, open http://localhost:8000
## Not yet built
Trained CNN and Grad-CAM, video, audio, C2PA signature validation, vector RAG. Scores are uncalibrated heuristics.

## Cloudflare edition
See the edge/ folder (Workers, D1, Workers AI).

## Cloudflare edition
See the edge/ folder (Workers, D1, Workers AI).

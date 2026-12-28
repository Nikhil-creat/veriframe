import html, json, os, sqlite3, time, uuid
from collections import defaultdict
from pathlib import Path
from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from . import agents, forensics

app = FastAPI(title="VeriFrame X")
DB = os.getenv("DB_PATH", "veriframe.db")
hits: dict[str, list[float]] = defaultdict(list)

def q(sql: str, args: tuple = ()) -> list:
    con = sqlite3.connect(DB)
    with con:
        rows = con.execute(sql, args).fetchall()
    con.close()
    return rows

q("CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, ts REAL, sha TEXT, dhash TEXT, data TEXT)")
q("CREATE TABLE IF NOT EXISTS reviews(case_id TEXT, ts REAL, label TEXT, notes TEXT)")
q("DELETE FROM cases WHERE ts < ?", (time.time() - 86400 * int(os.getenv("RETENTION_DAYS", "7")),))

def admin(token: str = "", x_token: str = Header("")):
    need = os.getenv("ADMIN_TOKEN")
    if need and need not in (token, x_token):
        raise HTTPException(401, "Admin token required")

def load(cid: str) -> dict:
    if not (row := q("SELECT data FROM cases WHERE id=?", (cid,))):
        raise HTTPException(404, "Case not found")
    return json.loads(row[0][0])

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/api/v1/analyze/image")
async def analyze(request: Request, file: UploadFile = File(...)):
    ip = request.client.host if request.client else "?"
    hits[ip] = [t for t in hits[ip] if t > time.time() - 60]
    if len(hits[ip]) >= 10:
        raise HTTPException(429, "Too many scans, wait a minute")
    hits[ip].append(time.time())
    data = await file.read(8_000_001)
    if len(data) > 8_000_000:
        raise HTTPException(413, "Image must be under 8 MB")
    t = time.time()
    try:
        s = forensics.analyze(data)
    except Exception:
        raise HTTPException(415, "Use a valid JPG, PNG or WEBP image")
    r = forensics.verdict(s)
    dup = q("SELECT id FROM cases WHERE dhash=?", (s["dhash"],))
    summary, llm = await agents.report(s, r)
    case = {"id": uuid.uuid4().hex[:12], "name": (file.filename or "upload")[:100], **s, **r,
            "duplicate_of": dup[0][0] if dup else None, "summary": summary, "llm": llm,
            "trace": [["Planner", "Image: audio and video tools skipped"],
                      ["Provenance", f"C2PA {s['c2pa']}, {s['exif_fields']} EXIF fields"],
                      ["Forensics", f"ELA {s['ela_score']}, FFT {s['fft_score']}"],
                      ["Case memory", "Seen before" if dup else "No match"],
                      ["Reporter", f"Written by {llm}"]],
            "latency_ms": int((time.time() - t) * 1000)}
    stored = {k: v for k, v in case.items() if k != "heatmap"}
    q("INSERT INTO cases VALUES(?,?,?,?,?)", (case["id"], time.time(), s["sha256"], s["dhash"], json.dumps(stored)))
    return case

@app.get("/api/v1/cases", dependencies=[Depends(admin)])
def cases():
    return [json.loads(r[0]) for r in q("SELECT data FROM cases ORDER BY ts DESC LIMIT 50")]

@app.get("/api/v1/cases/{cid}/report", response_class=HTMLResponse, dependencies=[Depends(admin)])
def printable(cid: str):
    rows = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(str(v))}</td></tr>" for k, v in load(cid).items())
    return f"<meta charset=utf-8><h1>VeriFrame X forensic report</h1><table border=1>{rows}</table><p>Triage signals only.</p>"

class Review(BaseModel):
    label: str = Field(max_length=40)
    notes: str = Field("", max_length=2000)

@app.post("/api/v1/cases/{cid}/review", dependencies=[Depends(admin)])
def review(cid: str, body: Review):
    load(cid)
    q("INSERT INTO reviews VALUES(?,?,?,?)", (cid, time.time(), body.label, body.notes))
    return {"saved": True}

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent.parent / "frontend" / "index.html")

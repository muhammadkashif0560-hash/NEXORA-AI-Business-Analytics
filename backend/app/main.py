import json, os, logging
from datetime import datetime
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, File, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from . import db, agents as A, orchestrator, approvals, importer
from .seed import seed

log = logging.getLogger("nexora")
app = FastAPI(title="NEXORA AI", version="1.0.0", description="Autonomous Multi-Agent Business Intelligence & Management Platform")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:3000").split(",")], allow_methods=["*"], allow_headers=["*"])

def auth(x_api_key: str = Header(default="")):
    k = os.getenv("API_KEY", "")
    if k and x_api_key != k: raise HTTPException(401, "Invalid or missing X-API-Key")

@app.on_event("startup")
def _startup(): seed()   # creates schema + demo data on first run only

@app.exception_handler(Exception)
async def _err(request: Request, exc: Exception):
    log.exception("unhandled"); return JSONResponse(status_code=500, content=dict(error="Internal server error", detail=str(exc)[:200]))

class Query_(BaseModel):
    query: str = Field(min_length=3, max_length=1000)

@app.get("/api/health")
def health():
    try: n = db.query("SELECT COUNT(*) AS n FROM products")[0]["n"]; ok = True
    except Exception as e: n, ok = 0, False
    return dict(status="ok" if ok else "degraded", database="postgresql" if db.is_pg() else "sqlite", products=n, gemini=bool(os.getenv("GEMINI_API_KEY")), time=datetime.now().isoformat(timespec="seconds"))

@app.get("/api/dashboard", dependencies=[Depends(auth)])
def dashboard():
    s, f, i, c, m = (A.AGENTS[k]() for k in ("sales", "finance", "inventory", "customer", "marketing"))
    alerts = [dict(agent=r["agent"], severity=x["severity"], text=x["text"]) for r in (s, f, i, c, m) for x in r["insights"] if x["severity"] == "high"]
    return dict(kpis=s["kpis"][:2] + f["kpis"][3:5] + c["kpis"][1:2] + i["kpis"][1:2], revenue_trend=s["charts"]["revenue_trend"], daily=s["charts"]["daily"], top_products=s["charts"]["top_products"][:5],
                channels=s["charts"]["channels"], alerts=alerts, pending_approvals=len(approvals.list_approvals("pending")), summaries={r["agent"]: r["summary"] for r in (s, f, i, c, m)})

for name in ("sales", "finance", "inventory", "customer", "marketing"):
    app.add_api_route(f"/api/{name}" if name != "customer" else "/api/customers", (lambda fn: (lambda: fn()))(A.AGENTS[name]), methods=["GET"], dependencies=[Depends(auth)])

@app.post("/api/ai/query", dependencies=[Depends(auth)])
def ai_query(body: Query_): return orchestrator.run(body.query)

@app.get("/api/workflows", dependencies=[Depends(auth)])
def workflows():
    return db.query("SELECT id,query,created_at,agents FROM workflows ORDER BY id DESC LIMIT 20")

@app.get("/api/workflows/{wid}", dependencies=[Depends(auth)])
def workflow(wid: int):
    r = db.query("SELECT * FROM workflows WHERE id=?", (wid,))
    if not r: raise HTTPException(404, "workflow not found")
    w = r[0]; w["agents"] = json.loads(w["agents"] or "[]"); w["trace"] = json.loads(w["trace"] or "[]"); w["report"] = json.loads(w["report"] or "{}"); return w

@app.get("/api/approvals", dependencies=[Depends(auth)])
def list_approvals(status: str | None = Query(default=None, pattern="^(pending|approved|rejected)$")): return approvals.list_approvals(status)

def _decide(aid, ok):
    try: return approvals.decide(aid, ok)
    except KeyError as e: raise HTTPException(404, str(e))
    except ValueError as e: raise HTTPException(409, str(e))

@app.post("/api/approvals/{aid}/approve", dependencies=[Depends(auth)])
def approve(aid: int): return _decide(aid, True)
@app.post("/api/approvals/{aid}/reject", dependencies=[Depends(auth)])
def reject(aid: int): return _decide(aid, False)

@app.post("/api/import/{table}", dependencies=[Depends(auth)])
async def import_csv(table: str, file: UploadFile = File(...)):
    raw = await file.read()
    if len(raw) > 2_000_000: raise HTTPException(413, "File too large (max 2 MB)")
    try: res = importer.import_csv(table, raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e: raise HTTPException(422, str(e))
    if res["errors"]: raise HTTPException(422, res)
    return res

@app.post("/api/admin/reset-demo", dependencies=[Depends(auth)])
def reset_demo(): seed(force=True); return dict(status="demo data reset")

"""Loopback-only frontend and BAND runtime. Run from the project root."""

import asyncio, json, uuid
from contextlib import asynccontextmanager, suppress
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
import band_club as b
import marketplace as market
from club import TOOLS, respond
from accounts import router, require, database
from handoff import handoff

history = Path(".band-club/dashboard.json")
jobs = json.loads(history.read_text()) if history.exists() else {}
for j in jobs.values():
    if j["state"] == "running":
        j["state"] = "interrupted"


def record(d, role, result):
    job = jobs.setdefault(
        d["run"],
        {"steps": [], "created": datetime.now().isoformat(), "state": "running"},
    )
    job.update(
        {
            k: d[k]
            for k in (
                "goal",
                "people",
                "start",
                "budget",
                "gap",
                "estimate",
                "demo",
                "partners",
            )
            if k in d
        }
    )
    job["steps"].append(
        {"role": role, "text": result, "at": datetime.now().isoformat()}
    )
    if role == "onboarding":
        job["state"] = "complete"
    if len(jobs) > 100:
        jobs.pop(next(iter(jobs)))
    persist()


def persist():
    history.parent.mkdir(exist_ok=True, mode=0o700)
    tmp = history.with_suffix(".tmp")
    tmp.write_text(json.dumps(jobs))
    tmp.replace(history)


@asynccontextmanager
async def lifespan(app):
    b.OBSERVER = record
    task = asyncio.create_task(b.serve()) if b.CONFIG.exists() else None
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def protect(req: Request, call_next):
    if req.method == "POST" and (
        req.headers.get("origin") != str(req.base_url).rstrip("/")
        or req.headers.get("content-type") != "application/json"
    ):
        return JSONResponse({"detail": "Use the local dashboard."}, status_code=403)
    result = await call_next(req)
    if req.url.path.startswith("/api/"):
        result.headers["Cache-Control"] = "no-store"
    return result


@app.get("/api/state")
async def state(request: Request):
    user = require(request)
    with database() as db:
        club = db.execute("SELECT club FROM settings WHERE id=1").fetchone()[0]
        approved = {r[0]: True for r in db.execute("SELECT job FROM approvals")}
    return dict(
        user=user,
        club=club,
        approved=approved,
        ready=b.READY,
        jobs=jobs,
        tools={k: v[0] for k, v in TOOLS.items()},
        roles=b.ROLES,
        partners=market.AGENTS,
    )


@app.post("/api/tool")
def tool(request: Request, body: dict):
    require(request)
    role = body.get("role")
    q = str(body.get("text", ""))[:12000]
    if role == "handoff":
        return {"text": handoff(q)}
    if role not in TOOLS:
        raise HTTPException(400, "Unknown tool")
    if (
        role == "organizer"
        and q.strip()
        and q.split()[0].upper() in {"SAVE", "TAG", "DELETE"}
    ):
        require(request, 1)
    return {"text": respond(role, q, "local-dashboard")}


@app.post("/api/approval")
def approval(request: Request, body: dict):
    user = require(request, 1)
    key = body.get("id")
    if (
        not isinstance(key, str)
        or jobs.get(key, {}).get("state") != "complete"
        or type(body.get("approved")) != bool
    ):
        raise HTTPException(400, "Select a completed proposal.")
    with database() as db:
        if body["approved"]:
            db.execute(
                "INSERT OR REPLACE INTO approvals VALUES(?,?)", (key, user["id"])
            )
        else:
            db.execute("DELETE FROM approvals WHERE job=?", (key,))
    return {"ok": True}


@app.delete("/api/proposal/{key}")
def delete_proposal(key: str, request: Request):
    require(request)
    job = jobs.get(key)
    if not job:
        raise HTTPException(404, "Proposal not found.")
    if job.get("state") == "running":
        raise HTTPException(409, "Wait for the active agent workflow to finish before deleting it.")
    jobs.pop(key)
    b.RUNS.pop(key, None)
    persist()
    with database() as db:
        db.execute("DELETE FROM approvals WHERE job=?", (key,))
    return {"ok": True}


@app.post("/api/partner")
async def partner(request: Request, body: dict):
    require(request)
    try:
        answer = await market.query(body.get("key"), body.get("text"))
    except ValueError:
        raise HTTPException(422, "Select a partner and send 1–1,200 characters.")
    if "error" in answer:
        raise HTTPException(502, answer["error"])
    return answer


@app.post("/api/plan")
async def plan(request: Request, body: dict):
    require(request)
    if not b.READY:
        raise HTTPException(
            503, "BAND is offline. Check your connection and restart the dashboard."
        )
    try:
        prompts = market.selected(body.get("partners", {}))
        text = str(body["text"])
        if (
            len(text) > 4000
            or "\n" in text.split("|")[0]
            or not text.startswith("PLAN ")
        ):
            raise ValueError
        d = b.parse(text)
        if datetime.fromisoformat(d["start"]).year > 9998:
            raise ValueError
        probe = d.copy()
        for role in b.ROLES:
            b.step(role, probe)
    except (ValueError, KeyError, IndexError, OverflowError):
        raise HTTPException(
            422,
            "Check event details and optional records. Include a valid date, attendance and budget.",
        )
    cfg = json.loads(b.CONFIG.read_text())
    d.update(run=uuid.uuid4().hex[:12], next="statistics")
    result = b.step("organizer", d)
    d["partner_tasks"] = {
        k: asyncio.create_task(market.query(k, v)) for k, v in prompts.items()
    }
    d["partners"] = {k: {"pending": True} for k in prompts}
    b.RUNS[d["run"]] = d

    def send():
        client = b.RestClient(api_key=cfg["organizer"]["key"])
        client.agent_api_messages.create_agent_chat_message(
            cfg["room"],
            message=b.ChatMessageRequest(
                content=f"Club Ops run {d['run']}\n{result}\nNext: Club Statistics",
                mentions=[{"id": cfg["statistics"]["id"], "name": "Club Statistics"}],
            ),
        )

    record(d, "organizer", result)
    try:
        await asyncio.to_thread(send)
    except Exception as exc:
        print("BAND submission failed", type(exc).__name__, flush=True)
        for task in d["partner_tasks"].values():
            task.cancel()
        d["partners"].clear()
        b.RUNS.pop(d["run"], None)
        jobs[d["run"]]["state"] = "failed"
        persist()
        raise HTTPException(
            502, "BAND could not receive this plan. Check the room and retry."
        )
    return {"id": d["run"]}


app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="dashboard")

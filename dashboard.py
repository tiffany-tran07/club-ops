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
from club import TOOLS, dispatch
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
            for k in ("goal", "people", "start", "budget", "gap", "estimate", "demo")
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
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def protect(req: Request, call_next):
    if req.method == "POST" and (
        req.headers.get("origin") != str(req.base_url).rstrip("/")
        or req.headers.get("content-type") != "application/json"
    ):
        return JSONResponse({"detail": "Use the local dashboard."}, status_code=403)
    return await call_next(req)


@app.get("/api/state")
async def state():
    return dict(
        ready=b.READY,
        jobs=jobs,
        tools={k: v[0] for k, v in TOOLS.items()},
        roles=b.ROLES,
    )


@app.post("/api/tool")
def tool(body: dict):
    role = body.get("role")
    q = str(body.get("text", ""))[:12000]
    if role == "handoff":
        return {"text": handoff(q)}
    if role not in TOOLS:
        raise HTTPException(400, "Unknown tool")
    return {"text": dispatch(role, q, "local-dashboard")}


@app.post("/api/plan")
async def plan(body: dict):
    if not b.READY:
        raise HTTPException(
            503, "BAND is offline. Check your connection and restart the dashboard."
        )
    try:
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
        b.RUNS.pop(d["run"], None)
        jobs[d["run"]]["state"] = "failed"
        persist()
        raise HTTPException(
            502, "BAND could not receive this plan. Check the room and retry."
        )
    return {"id": d["run"]}


app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="dashboard")

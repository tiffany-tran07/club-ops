"""Approved destinations for public, user-selected Chat Protocol prompts."""

import asyncio
import httpx
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
)

SOCKET = Path(".club-auth/market.sock")
AGENTS = {
    "fund": dict(
        name="FUNDFINDER",
        seller="bubbs19",
        address="agent1qtu93v5ha8m5qgmy5hl3yhtgmpspzf8q7tyt28adzn68vg6gpj7m2myqev8",
        example="Find sponsors for a university robotics workshop in San Francisco for 60 engineering students seeking $300 for materials. Include sources and a draft only.",
    ),
    "weather": dict(
        name="Current Weather Data",
        seller="dbakhru",
        address="agent1qtlvx3jd524mzj6lc4pn0puk5sth5lam0kcwyj7zxv9mvngf6682gfj5hat",
        example="What is the weather in San Francisco right now?",
    ),
    "invoice": dict(
        name="Action Shift Vendor Invoice Auditor",
        seller="mykemueller1",
        address="agent1qgkdmt56ntynngahkpsvlyr0r2zr90jam4sg0pm622n2r34gukqxqf3c8a2",
        example="Mozzarella last week $84.00 for 30 lb, today $92.40 for 28 lb; Pepperoni billed 3 cases delivered 2 @ $68.00",
    ),
}
ADDRESSES = {a["address"] for a in AGENTS.values()}


def validate(key, text):
    if (
        not isinstance(key, str)
        or key not in AGENTS
        or not isinstance(text, str)
        or not 1 <= len(text.strip()) <= 1200
    ):
        raise ValueError("Invalid partner or prompt")
    return text.strip()


async def ask(ctx, key, text):
    destination = AGENTS[key]["address"]
    msg = ChatMessage(
        timestamp=datetime.now(timezone.utc),
        msg_id=uuid4(),
        content=[TextContent(type="text", text=validate(key, text))],
    )
    answer, status = await ctx.send_and_receive(
        destination, msg, ChatMessage, timeout=55
    )
    if answer is None:
        return {
            "error": "No reply from "
            + AGENTS[key]["name"]
            + ". Check availability and try again."
        }
    result = "\n".join(
        item.text for item in answer.content if isinstance(item, TextContent)
    ).strip()
    if not result:
        return {"error": "No text returned."}
    try:
        await asyncio.wait_for(
            ctx.send(
                destination,
                ChatAcknowledgement(
                    timestamp=datetime.now(timezone.utc),
                    acknowledged_msg_id=answer.msg_id,
                ),
            ),
            4,
        )
    except Exception:
        pass
    return {"text": result[:10000]}


def attach(agent):
    server = None

    async def handle(reader, writer):
        try:
            try:
                data = json.loads(await asyncio.wait_for(reader.readline(), 3))
                key = data["key"]
                question = validate(key, data["text"])
                # Each invocation needs its own session ID for reply correlation.
                response = await ask(agent._build_context(), key, question)
            except Exception as exc:
                print("Partner transport:", type(exc).__name__, flush=True)
                response = {"error": "Agentverse request failed. Try again."}
            writer.write(json.dumps(response, ensure_ascii=False).encode() + b"\n")
            await writer.drain()
        finally:
            writer.close()

    @agent.on_event("startup")
    async def start(ctx):
        nonlocal server
        SOCKET.parent.mkdir(mode=0o700, exist_ok=True)
        server = await asyncio.start_unix_server(handle, path=SOCKET)
        SOCKET.chmod(0o600)

    @agent.on_event("shutdown")
    async def stop(ctx):
        if server:
            server.close()


async def query(key, text):
    validate(key, text)
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            profile = await client.get(
                "https://agentverse.ai/v1/search/agents/" + AGENTS[key]["address"]
            )
            if profile.is_success and profile.json().get("status") == "inactive":
                return {
                    "error": AGENTS[key]["name"]
                    + " is inactive on Agentverse. Try later."
                }
    except (httpx.HTTPError, ValueError, AttributeError):
        pass
    try:
        reader, writer = await asyncio.open_unix_connection(SOCKET)
        try:
            writer.write(json.dumps(dict(key=key, text=text)).encode() + b"\n")
            await writer.drain()
            return json.loads(await asyncio.wait_for(reader.readline(), 70))
        finally:
            writer.close()
    except (OSError, ValueError, TimeoutError):
        return {
            "error": "Organizer unavailable or timed out. Check the local Agentverse launcher."
        }


PARTNER_STAGE = {
    "calendar": "weather",
    "event_planner": "invoice",
    "sponsor_finder": "fund",
}


def selected(prompts):
    if not isinstance(prompts, dict) or len(prompts) > 3:
        raise ValueError
    return {key: validate(key, text) for key, text in prompts.items()}


async def enrich(role, d, result):
    key = PARTNER_STAGE.get(role)
    if not key or key not in d.get("partner_tasks", {}):
        return result
    response = await d["partner_tasks"].pop(key)
    name = AGENTS[key]["name"]
    d.setdefault("partners", {})[key] = {
        **response,
        "at": datetime.now(timezone.utc).isoformat(),
    }
    if "error" in response:
        return result + "\n" + name + " unavailable. Continue with the club plan."
    # Show raw output only to signed-in users. BAND gets a fixed review step.
    review = {
        "fund": "Review sponsor leads and verify sources before contacting anyone.",
        "invoice": "Review the price and delivery check before approving expenses.",
        "weather": "Check the latest airport observation. This is not a forecast.",
    }[key]
    return result + "\n" + name + " replied in Club Ops. " + review

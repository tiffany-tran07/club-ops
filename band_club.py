"""Run the Club Ops event workflow in a dedicated Band room."""

import asyncio
from marketplace import enrich
import json
import os
import re
import sys
from pathlib import Path
from datetime import datetime, timedelta
from band import Agent
from band.core.simple_adapter import SimpleAdapter
from band_rest import (
    RestClient,
    AgentRegisterRequest,
    ParticipantRequest,
    ChatMessageRequest,
)
from band_rest.human_api_chats.types.create_my_chat_room_request_chat import (
    CreateMyChatRoomRequestChat,
)
from club import respond, TOOLS, fields, number, count
from handoff import handoff

ROLES = [
    "organizer",
    "statistics",
    "calendar",
    "event_planner",
    "sponsor_finder",
    "handoff",
    "onboarding",
]
NAMES = {r: "Club " + r.replace("_", " ").title() for r in ROLES}
STORE = Path(".band-club")
CONFIG = STORE / "agents.json"
EXAMPLE = """PLAN Robotics workshop | 2027-04-15 17:00 | 60 | 300
PAST Social | 60 | 45 | 180
PAST Workshop | 80 | 48 | 360
BUSY Board meeting | 2027-04-15 17:30 | 60
LEAD Circuit Co | robotics education
LEAD Trail Club | outdoors"""
HELP = (
    "Mention Club Organizer with demo, or use this format with public details only. PAST, BUSY and LEAD lines are optional. Events last 90 minutes.\n"
    + EXAMPLE
)


def parse(text):
    lines = text.strip().splitlines()
    goal, when, people, budget = fields(lines[0][5:], 4)
    if len(goal) > 100 or not count(people) or len(lines) > 30:
        raise ValueError
    start = datetime.strptime(when, "%Y-%m-%d %H:%M")
    data = dict(
        goal=goal,
        start=str(start)[:16],
        people=int(people),
        budget=number(budget),
        past=[],
        busy=[],
        lead=[],
    )
    for line in lines[1:]:
        key, _, value = line.partition(" ")
        key = key.lower()
        if key not in ("past", "busy", "lead"):
            raise ValueError
        parts = fields(value, {"past": 4, "busy": 3, "lead": 2}[key])
        if key == "past":
            count(parts[1])
            count(parts[2])
            number(parts[3])
        if key == "busy":
            datetime.strptime(parts[1], "%Y-%m-%d %H:%M")
            if not 0 < count(parts[2]) <= 1440:
                raise ValueError
        data[key].append(value)
    return data


def step(role, d):
    goal, n, b = d["goal"], d["people"], d["budget"]
    t = datetime.fromisoformat(d["start"])
    if role == "organizer":
        return (
            respond(role, f'Event brief | {goal}, {n} seats, ${b:.2f} on {d["start"]}')
            + "\nDraft only. No bookings or outreach."
        )
    if role == "statistics":
        if not d["past"]:
            return "No attendance history supplied. Using the requested capacity."
        rows = [fields(l, 4) for l in d["past"]]
        visits = sum(int(row[2]) for row in rows)
        if visits:
            d["estimate"] = round(sum(float(row[3]) for row in rows) * n / visits, 2)
        return respond(role, "\n".join(d["past"])) + (
            f'\nEstimated cost at capacity: ${d["estimate"]:.2f}' if visits else ""
        )
    if role == "calendar":
        busy = []
        for l in d["busy"]:
            name, when, minutes = fields(l, 3)
            a = datetime.fromisoformat(when)
            busy.append((a, a + timedelta(minutes=int(minutes)), name))
        conflicts = []
        for _ in range(8):
            hits = [
                name
                for a, end, name in busy
                if a < t + timedelta(minutes=90) and t < end
            ]
            if not hits:
                break
            conflicts.extend(hits)
            t += timedelta(days=1)
        else:
            raise ValueError("No open slot in eight days")
        d["start"] = str(t)[:16]
        return (
            "Conflict with " + ", ".join(conflicts) + ". "
            if conflicts
            else "No conflicts in supplied schedule. "
        ) + f'Proposed 90-minute slot: {d["start"]}. Verify campus availability.'
    if role == "event_planner":
        d["gap"] = round(max(0, d.get("estimate", 0) - b), 2)
        return (
            respond(role, f"{goal} | {t.date()} | {n} | {b:.2f}")
            + f'\nEstimated funding gap: ${d["gap"]:.2f}.'
        )
    if role == "sponsor_finder":
        if not d["lead"]:
            return "No sponsor leads supplied. No outreach sent."
        if not d["gap"]:
            return "No projected shortfall established. Skipping a funding request."
        return respond(
            role, "\n".join([f'{goal} | {goal} | {d["gap"]:.2f}', *d["lead"]])
        )
    if role == "handoff":
        tasks = [
            (28, "Confirm room availability"),
            (21, f"Approve ${b:.2f} budget"),
            (2, "Check equipment and volunteers"),
        ]
        if d["gap"]:
            tasks.append((24, f'Review ${d["gap"]:.2f} funding gap'))
        return handoff(
            "Officers\n"
            + "\n".join(
                f"Officers | {(t-timedelta(days=days)).date()} | {task} | {goal}"
                for days, task in tasks
            )
        )
    note = f'{goal} is proposed for {d["start"]} with {n} seats. Room and registration are pending officer approval.'
    return (
        "Member announcement draft\n"
        + respond("onboarding", f"When is {goal} proposed?\nEvent plan | {note}")
        + f'\nOfficer review needed · budget ${b:.2f} · estimated gap ${d["gap"]:.2f}.'
    )


def save(cfg):
    STORE.mkdir(mode=0o700, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    with os.fdopen(
        os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w"
    ) as f:
        json.dump(cfg, f)
    tmp.replace(CONFIG)


def setup(key):
    client = RestClient(api_key=key)
    cfg = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    for r in ROLES:
        if r in cfg:
            continue
        desc = (
            TOOLS[r][0] if r != "handoff" else "Prepare the incoming officer checklist."
        )
        result = client.human_api_agents.register_my_agent(
            agent=AgentRegisterRequest(name=NAMES[r], description=desc)
        ).data
        cfg[r] = {"id": result.agent.id, "key": result.credentials.api_key}
        cfg["owner"] = result.agent.owner_id
        save(cfg)
        print("Registered", NAMES[r], flush=True)
    if "room" not in cfg:
        room = client.human_api_chats.create_my_chat_room(
            chat=CreateMyChatRoomRequestChat(
                title="Club Ops Event Desk",
                participants=[
                    ParticipantRequest(participant_id=cfg[r]["id"]) for r in ROLES
                ],
            )
        ).data
        cfg["room"] = room.id
        save(cfg)
    print("Band room", cfg["room"])


class ClubAdapter(SimpleAdapter):
    def __init__(self, role, cfg):
        super().__init__()
        self.role, self.cfg = role, cfg

    async def on_message(
        self,
        msg,
        tools,
        history,
        participants_msg,
        contacts_msg,
        *,
        is_session_bootstrap,
        room_id,
    ):
        i = ROLES.index(self.role)
        expected = self.cfg[ROLES[i - 1]]["id"] if i else self.cfg["owner"]
        if room_id != self.cfg["room"] or msg.sender_id != expected:
            return await tools.no_reply()
        try:
            if not i:
                request = re.sub(
                    r"^.*?\b(demo|plan)\b",
                    r"\1",
                    msg.content.strip(),
                    count=1,
                    flags=re.I,
                )
                if request.lower() == "demo":
                    d = parse(EXAMPLE)
                    d["demo"] = True
                elif request.lower().startswith("plan "):
                    d = parse(request)
                else:
                    return await tools.send_message(HELP, mentions=[self.cfg["owner"]])
                d["run"] = msg.id[:8]
            else:
                token = re.search(r"Club Ops run ([a-zA-Z0-9-]+)", msg.content)
                if not token:
                    return await tools.no_reply()
                d = RUNS.get(token[1])
                if not d or d.get("next") != self.role:
                    return await tools.no_reply()
            result = await enrich(self.role, d, step(self.role, d))
        except (ValueError, IndexError, OverflowError):
            return await tools.send_message(
                HELP if not i else "Planning paused. Check dates and availability.",
                mentions=[self.cfg["owner"]],
            )
        next_role = ROLES[i + 1] if i + 1 < len(ROLES) else None
        d["next"] = next_role
        if next_role:
            if len(RUNS) >= 100:
                RUNS.pop(next(iter(RUNS)))
            RUNS[d["run"]] = d
        else:
            RUNS.pop(d["run"], None)
        text = (
            ("Fictional demo · " if d.get("demo") else "")
            + "Club Ops run "
            + d["run"]
            + "\n"
            + result
        )
        if next_role:
            text += "\nNext: " + NAMES[next_role]
        await tools.send_message(
            text,
            mentions=[self.cfg[next_role]["id"]] if next_role else [self.cfg["owner"]],
        )
        if OBSERVER:
            OBSERVER(d, self.role, result)
        print(d["run"], self.role, "sent", flush=True)


RUNS = {}
OBSERVER = None
READY = False


async def serve():
    global READY
    cfg = json.loads(CONFIG.read_text())
    agents = [
        Agent.create(
            adapter=ClubAdapter(r, cfg), agent_id=cfg[r]["id"], api_key=cfg[r]["key"]
        )
        for r in ROLES
    ]
    try:
        await asyncio.gather(*(a.start() for a in agents))
        READY = True
        print("Club Ops ready", flush=True)
        await asyncio.Event().wait()
    finally:
        READY = False
        await asyncio.gather(*(a.stop() for a in agents), return_exceptions=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if mode == "demo":
        d = parse(EXAMPLE)
        for r in ROLES:
            print(NAMES[r], step(r, d))
    elif mode == "setup":
        setup(sys.stdin.readline().strip())
    elif mode == "run":
        asyncio.run(serve())

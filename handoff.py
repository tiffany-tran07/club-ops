from datetime import datetime, timezone
from uuid import uuid4
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

DEMO = """Treasurer | Jan 12 | Submit the $450 workshop budget | Board minutes §3
Treasurer | Jan 08 | Reconcile two outstanding receipts | Fall ledger
President | Jan 10 | Renew club recognition | Campus checklist
Events | Jan 09 | Reserve a room for 60 attendees | Workshop notes
All | TBD | Confirm shared drive access with the outgoing board | Transition guide"""
HELP = """Try 'demo treasurer', 'demo president' or 'demo events'.
For your own checklist, send the role on line one, followed by one record per line:
Role | YYYY-MM-DD or TBD | Task | Source
Use All for shared tasks. Send only non-sensitive information."""


def handoff(text):
    lines = text.strip().splitlines()
    if not lines:
        return HELP
    role = lines[0].strip().lower()
    demo = role.startswith("demo ")
    if demo:
        role = role[5:].strip()
        lines = [""] + DEMO.splitlines()
    if not role or len(lines) < 2:
        return HELP
    tasks = []
    for i, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        parts = [s.strip() for s in line.split("|")]
        if len(parts) != 4 or not all(parts):
            return f"Check line {i}. " + HELP
        owner, due, task, source = parts
        if owner.lower() not in (role, "all"):
            continue
        try:
            order = (
                datetime.max
                if due.upper() == "TBD"
                else datetime.strptime(due, "%b %d" if demo else "%Y-%m-%d")
            )
        except ValueError:
            return f"Check the date on line {i}. Use YYYY-MM-DD or TBD."
        tasks.append((order, f"{due} — {task} [{source}]"))
    if not tasks:
        return "No matching records. " + HELP
    title = ("Fictional demo · " if demo else "") + role.title() + " handoff"
    return "\n".join(
        [title]
        + [f"{i}. {task}" for i, (_, task) in enumerate(sorted(tasks), 1)]
        + (
            ["Ask the outgoing board to confirm missing deadlines."]
            if any(d == datetime.max for d, _ in tasks)
            else []
        )
    )


protocol = Protocol(spec=chat_protocol_spec)


@protocol.on_message(ChatMessage)
async def reply(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id
        ),
    )
    query = "\n".join(c.text for c in msg.content if isinstance(c, TextContent))
    await ctx.send(
        sender,
        ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=handoff(query))],
        ),
    )


@protocol.on_message(ChatAcknowledgement)
async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


if __name__ == "__main__":
    agent = Agent(name="club_ops_officer_handoff", mailbox=True, port=8137)
    agent.include(protocol, publish_manifest=True)
    agent.run()

import sys
from datetime import datetime, timezone
from uuid import uuid4
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)
from club import TOOLS, dispatch
import marketplace


def create(key):
    agent = Agent(
        name="club_ops_" + key,
        port=8138 + list(TOOLS).index(key),
        host="127.0.0.1",
        mailbox=True,
        description=TOOLS[key][0]
        + " Send demo for an example. Use non-sensitive data only.",
    )
    if key == "organizer":
        marketplace.attach(agent)
    protocol = Protocol(spec=chat_protocol_spec)

    @protocol.on_message(ChatMessage)
    async def reply(ctx: Context, sender: str, msg: ChatMessage):
        await ctx.send(
            sender,
            ChatAcknowledgement(
                timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id
            ),
        )
        if sender in marketplace.ADDRESSES:
            return
        query = "\n".join(c.text for c in msg.content if isinstance(c, TextContent))
        result = dispatch(key, query, sender)
        await ctx.send(
            sender,
            ChatMessage(
                timestamp=datetime.now(timezone.utc),
                msg_id=uuid4(),
                content=[TextContent(type="text", text=result)],
            ),
        )

    @protocol.on_message(ChatAcknowledgement)
    async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        pass

    agent.include(protocol, publish_manifest=True)
    return agent


if __name__ == "__main__":
    if sys.argv[1] == "init":
        for k in TOOLS:
            print(k, create(k).address)
    else:
        create(sys.argv[1]).run()

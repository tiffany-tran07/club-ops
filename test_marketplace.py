import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from datetime import datetime, timezone
from uuid import uuid4
import marketplace as m


class PartnerTest(IsolatedAsyncioTestCase):
    def test_allowlist(self):
        for invalid in (
            {"other": "test"},
            {"weather": " "},
            {"fund": "x" * 1201},
            ["fund"],
        ):
            with self.assertRaises(ValueError):
                m.selected(invalid)
        self.assertEqual(m.selected({}), {})

    async def test_partner_messages(self):
        ctx = AsyncMock()
        for key, agent in m.AGENTS.items():
            reply = m.ChatMessage(
                timestamp=datetime.now(timezone.utc),
                msg_id=uuid4(),
                content=[m.TextContent(type="text", text="Sample reply")],
            )
            ctx.send_and_receive.return_value = (reply, None)
            self.assertEqual(
                await m.ask(ctx, key, "only this"), {"text": "Sample reply"}
            )
            call = ctx.send_and_receive.await_args
            self.assertEqual(call.args[0], agent["address"])
            self.assertEqual(call.args[1].content[0].text, "only this")
            self.assertEqual(
                ctx.send.await_args.args[1].acknowledged_msg_id, reply.msg_id
            )

    async def test_isolated_results(self):
        data = {
            "partner_tasks": {
                key: asyncio.create_task(
                    asyncio.sleep(
                        0,
                        result=(
                            {"text": "raw result"}
                            if key != "fund"
                            else {"error": "offline"}
                        ),
                    )
                )
                for key in m.AGENTS
            }
        }
        for stage, key in m.PARTNER_STAGE.items():
            out = await m.enrich(stage, data, "original")
            self.assertIn("original", out)
            self.assertNotIn("raw result", out)
            self.assertIn(key, data["partners"])
            self.assertEqual("unavailable" in out, key == "fund")
        self.assertEqual(data["partner_tasks"], {})

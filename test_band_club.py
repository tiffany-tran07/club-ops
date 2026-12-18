from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from types import SimpleNamespace
from band_club import ClubAdapter, ROLES, RUNS, parse, step, EXAMPLE


class Workflow(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        RUNS.clear()
        self.cfg = {role: {"id": role} for role in ROLES}
        self.cfg.update(room="room", owner="owner")

    async def deliver(self, role, sender, content, room="room"):
        tools = AsyncMock()
        msg = SimpleNamespace(id="abcd-1234", sender_id=sender, content=content)
        await ClubAdapter(role, self.cfg).on_message(
            msg, tools, [], None, None, is_session_bootstrap=False, room_id=room
        )
        return tools

    async def test_chain(self):
        content = "@Club Organizer demo"
        sender = "owner"
        replies = []
        for i, role in enumerate(ROLES):
            tools = await self.deliver(role, sender, content)
            call = tools.send_message.await_args
            self.assertEqual(call.kwargs["mentions"], ROLES[i + 1 : i + 2] or ["owner"])
            content = call.args[0]
            replies.append(content)
            sender = role
        self.assertIn("2027-04-16", replies[2])
        self.assertIn("$48.39", replies[4])
        self.assertIn("Circuit Co", replies[4])
        self.assertIn("2027-04-16", replies[-1])
        self.assertFalse(RUNS)

    async def test_reject_untrusted_or_repeated(self):
        for role, sender, room in [
            ("organizer", "owner", "other"),
            ("calendar", "owner", "room"),
            ("calendar", "statistics", "room"),
            ("organizer", "other", "room"),
        ]:
            tools = await self.deliver(role, sender, "Club Ops run old", room)
            tools.no_reply.assert_awaited_once()
            tools.send_message.assert_not_awaited()

    def test_no_shortfall(self):
        d = parse(EXAMPLE.replace("60 | 300", "60 | 900"))
        for role in ROLES[:5]:
            result = step(role, d)
        self.assertIn("Skipping", result)

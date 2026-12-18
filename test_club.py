from unittest import TestCase
from tempfile import TemporaryDirectory
from club import dispatch, TOOLS
from handoff import handoff


class ClubTest(TestCase):
    def test_examples(self):
        expected = [
            "Membership",
            "Innovation Lab",
            "93 visits",
            "405.00",
            "Overlap",
            "Circuit Co",
            "mismatch",
            "Transfer ownership",
            "[email removed]",
            "3 findings",
            "white text",
        ]
        for key, fragment in zip(TOOLS, expected, strict=True):
            with self.subTest(key=key):
                result = dispatch("organizer", "/" + key + " demo", "demo", ":memory:")
                self.assertIn(fragment, result)
                self.assertEqual(result, dispatch(key, "demo", "demo", ":memory:"))
        self.assertIn("receipts", handoff("demo treasurer"))

    def test_storage(self):
        with TemporaryDirectory() as d:

            def ask(text, user="A"):
                return dispatch("organizer", text, user, d + "/test.db")

            self.assertIn("Saved #1", ask("SAVE\nGuide | Meetings are Fridays"))
            self.assertNotIn("Fridays", ask("LIST", "B"))
            self.assertIn("not found", ask("DELETE 1", "B"))
            ask("TAG 1 social")
            self.assertIn("social", ask("LIST"))
            self.assertIn("Fridays", ask("/onboarding When are meetings?"))
            ask("DELETE 1")
            self.assertNotIn("Fridays", ask("LIST"))

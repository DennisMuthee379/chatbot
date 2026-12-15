import unittest

import app


class TopicMatchingTests(unittest.TestCase):
    def test_open_account_matches_account_topic(self):
        topic = app.find_topic("how do I open an account")
        self.assertIsNotNone(topic)
        self.assertEqual(topic["id"], "account")

    def test_opening_hours_matches_hours_topic(self):
        topic = app.find_topic("what are your opening hours")
        self.assertIsNotNone(topic)
        self.assertEqual(topic["id"], "hours")

    def test_unrelated_question_has_no_topic(self):
        self.assertIsNone(app.find_topic("weather tomorrow"))


class ReplyTests(unittest.TestCase):
    def test_store_contacts_are_not_dummy_defaults(self):
        reply = app.get_reply("contact")
        self.assertIn("not configured", reply["answer"])

    def test_delivery_answer_does_not_claim_live_timing(self):
        reply = app.get_reply("how long does delivery take")
        self.assertIn("checkout", reply["answer"].lower())

    def test_unknown_message_returns_default(self):
        reply = app.get_reply("tell me about the moon")
        self.assertIsNone(reply["id"])
        self.assertIn("don't have an answer", reply["answer"])


if __name__ == "__main__":
    unittest.main()

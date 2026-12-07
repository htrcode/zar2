"""Follow-up reminders only reach tickets in the Follow Up category.

Run with: python -m unittest discover -s tests -t .
"""
import os
import tempfile
import types
import unittest

# Keep the JSON ledger away from the real one (must be set before `config` is imported).
_TMP = tempfile.mkdtemp(prefix="zarbot-followup-")
os.environ.setdefault("INVOICE_BOT_DATA", os.path.join(_TMP, "data.json"))

import config  # noqa: E402
from desk.sales import followup_ticket_channel, reminder_targets  # noqa: E402


class _Channel:
    """A ticket channel: just what the reminder reads from it."""

    def __init__(self, channel_id, category_id=None, guild=1):
        self.id = channel_id
        self.category_id = category_id
        self.guild = types.SimpleNamespace(id=guild)


class _Thread:
    """A thread: it has no category of its own, only its parent channel."""

    def __init__(self, channel_id, parent, guild=1):
        self.id = channel_id
        self.parent = parent
        self.guild = types.SimpleNamespace(id=guild)


class _Bot:
    def __init__(self, *channels):
        self._channels = {c.id: c for c in channels}

    def get_channel(self, channel_id):
        return self._channels.get(channel_id)


FOLLOWUP, BILLING, CLOSED, SALES = 900, 901, 902, 777


class FollowUpReminderTests(unittest.TestCase):
    def setUp(self):
        self._saved_guilds = dict(config.TICKET_GUILDS)
        self._saved_sales = config.SALES_CHANNEL_ID
        config.TICKET_GUILDS.clear()
        config.TICKET_GUILDS[1] = config.GuildTickets(
            guild_id=1, name="test server",
            categories={"billing": BILLING, "followup": FOLLOWUP},
            department_roles={}, closed_category_id=CLOSED)
        config.SALES_CHANNEL_ID = SALES
        self.bot = _Bot(_Channel(10, FOLLOWUP), _Channel(11, BILLING),
                        _Channel(12, CLOSED), _Thread(13, _Channel(14, FOLLOWUP)))

    def tearDown(self):
        config.TICKET_GUILDS.clear()
        config.TICKET_GUILDS.update(self._saved_guilds)
        config.SALES_CHANNEL_ID = self._saved_sales

    def deal(self, channel_id):
        """A row shaped like Database.deals_due_for_reminder()."""
        return {"id": 59, "ticket_channel_id": channel_id, "next_follow_up": "2026-12-07"}

    def test_a_followup_ticket_gets_the_reminder(self):
        self.assertEqual(reminder_targets(self.bot, self.deal(10)), [SALES, 10])

    def test_a_billing_ticket_does_not_get_the_reminder(self):
        self.assertIsNone(followup_ticket_channel(self.bot, self.deal(11)))
        self.assertEqual(reminder_targets(self.bot, self.deal(11)), [SALES])

    def test_a_closed_ticket_does_not_get_the_reminder(self):
        self.assertEqual(reminder_targets(self.bot, self.deal(12)), [SALES])

    def test_a_thread_in_the_followup_category_gets_the_reminder(self):
        self.assertEqual(reminder_targets(self.bot, self.deal(13)), [SALES, 13])

    def test_a_deal_without_a_ticket_only_posts_in_sales(self):
        self.assertEqual(reminder_targets(self.bot, {"id": 59, "ticket_channel_id": None}), [SALES])

    def test_a_deleted_ticket_channel_is_skipped(self):
        self.assertEqual(reminder_targets(self.bot, self.deal(999)), [SALES])

    def test_no_followup_category_configured_means_no_ticket_post(self):
        config.TICKET_GUILDS[1] = config.GuildTickets(guild_id=1, name="no follow up",
                                                      categories={"billing": BILLING},
                                                      department_roles={})
        self.assertIsNone(followup_ticket_channel(self.bot, self.deal(10)))
        self.assertEqual(reminder_targets(self.bot, self.deal(10)), [SALES])

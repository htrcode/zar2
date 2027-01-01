"""Keyword auto-responder: config parsing, matching rules and the message handler."""
import os as _os
import tempfile as _tempfile

_os.environ.setdefault("INVOICE_BOT_DATA", _os.path.join(_tempfile.mkdtemp(prefix="zarbot-ledger-"), "data.json"))

import types  # noqa: E402
import unittest  # noqa: E402
from unittest import mock  # noqa: E402

import config  # noqa: E402
from desk.tickets import Tickets  # noqa: E402


def make_cfg(block):
    return config._parse_guild_tickets(1, {"categories": {"tickets": 10}, "auto_responder": block})


class ConfigTests(unittest.TestCase):
    def test_block_parsing(self):
        cfg = make_cfg({
            "channel_ids": [100, 200],
            "cooldown_seconds": 5,
            "rules": {
                "fpanel": {"keywords": ["fpanel", "free panel"], "response": "Free panel link"},
                "status": "Status page link",
                "empty": {"keywords": ["x"], "response": ""},
            },
        })
        self.assertEqual(cfg.auto_reply_channels, (100, 200))
        self.assertEqual(cfg.auto_reply_cooldown, 5)
        self.assertEqual([(r.keywords, r.response) for r in cfg.auto_reply_rules],
                         [(("fpanel", "free panel"), "Free panel link"),
                          (("status",), "Status page link")])

    def test_list_rules_and_rule_channels(self):
        cfg = make_cfg({
            "channel_ids": [100],
            "rules": [
                {"keyword": "fpanel", "message": "From list"},
                {"keywords": "a, b", "reply": "Two keywords", "channel_ids": [300]},
                "not a rule",
                {"keywords": ["no response"]},
            ],
        })
        self.assertEqual(len(cfg.auto_reply_rules), 2)
        self.assertEqual(cfg.auto_reply_rules[0].keywords, ("fpanel",))
        self.assertEqual(cfg.auto_reply_rules[0].response, "From list")
        self.assertEqual(cfg.auto_reply_rules[1].keywords, ("a", "b"))
        self.assertEqual(cfg.auto_reply_rules[1].channel_ids, (300,))

    def test_no_block_by_default(self):
        cfg = config._parse_guild_tickets(1, {"categories": {"tickets": 10}})
        self.assertEqual(cfg.auto_reply_channels, ())
        self.assertEqual(cfg.auto_reply_rules, ())


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.cfg = make_cfg({
            "channel_ids": [100],
            "rules": {
                "fpanel": {"keywords": ["fpanel", "free panel"], "response": "free"},
                "panel": {"keywords": ["panel"], "response": "generic"},
                "hi": {"keywords": ["hi"], "response": "hello"},
                "secret": {"keywords": ["secret"], "response": "only 300", "channel_ids": [300]},
            },
        })

    def match(self, channel, text):
        found = config.match_auto_reply(self.cfg, channel, text)
        return found[1] if found else None

    def test_selected_channel_only(self):
        self.assertEqual(self.match(100, "fpanel"), "fpanel")
        self.assertIsNone(self.match(999, "fpanel"))
        self.assertEqual(self.match(300, "secret"), "secret")
        self.assertIsNone(self.match(100, "secret"))  # its own channel list replaces the server list

    def test_keyword_boundaries_and_case(self):
        self.assertEqual(self.match(100, "FPanel please"), "fpanel")
        self.assertEqual(self.match(100, "free panel?"), "free panel")
        self.assertIsNone(self.match(100, "this is not a match"))  # "hi" inside "this"
        self.assertEqual(self.match(100, "hi"), "hi")

    def test_longest_keyword_wins(self):
        self.assertEqual(self.match(100, "free panel"), "free panel")  # beats "panel"
        self.assertEqual(self.match(100, "panel"), "panel")

    def test_empty_rules_never_match(self):
        cfg = config._parse_guild_tickets(1, {"categories": {"tickets": 10}})
        self.assertIsNone(config.match_auto_reply(cfg, 100, "fpanel"))


class FakeUser:
    def __init__(self, user_id=7):
        self.id, self.mention, self.bot = user_id, f"<@{user_id}>", False


class HandlerTests(unittest.IsolatedAsyncioTestCase):
    def _service(self, cfg):
        service = Tickets.__new__(Tickets)
        service.bot = types.SimpleNamespace(db=types.SimpleNamespace(
            ticket_by_channel=self._no_ticket, touch_ticket=self._no_ticket))
        service._auto_reply_last = {}
        self.cfg = cfg
        return service

    async def _no_ticket(self, *a, **kw):
        return None

    def _message(self, content, channel_id=100, bot=False):
        guild = types.SimpleNamespace(id=1, name="Test Server")
        channel = types.SimpleNamespace(id=channel_id, mention=f"<#{channel_id}>")
        message = types.SimpleNamespace(
            content=content, guild=guild, channel=channel, author=FakeUser(),
            author_bot=bot, replies=[], )
        message.author.bot = bot

        async def reply(text, **kw):
            message.replies.append((text, kw))

        message.reply = reply
        return message

    async def test_reply_in_selected_channel_with_placeholders(self):
        cfg = config._parse_guild_tickets(1, {
            "categories": {"tickets": 10},
            "auto_responder": {
                "channel_ids": [100],
                "cooldown_seconds": 0,
                "rules": {"fpanel": {"keywords": ["fpanel"],
                                     "response": "Hi {user}, panel: {link:free_panel} on {server}"}},
            },
            "dashboard": {"links": {"free_panel": "https://free.example/panel"}},
        })
        service = self._service(cfg)
        message = self._message("fpanel")
        with mock.patch.dict(config.TICKET_GUILDS, {1: cfg}):
            self.assertTrue(await service.handle_auto_reply(message))
        text, kw = message.replies[0]
        self.assertEqual(text, "Hi <@7>, panel: https://free.example/panel on Test Server")
        self.assertTrue(kw["mention_author"])
        self.assertFalse(kw["allowed_mentions"].roles)

    async def test_no_reply_outside_selected_channel(self):
        cfg = make_cfg({"channel_ids": [100], "cooldown_seconds": 0,
                        "rules": {"fpanel": {"keywords": ["fpanel"], "response": "here"}}})
        service = self._service(cfg)
        message = self._message("fpanel", channel_id=999)
        with mock.patch.dict(config.TICKET_GUILDS, {1: cfg}):
            self.assertFalse(await service.handle_auto_reply(message))
        self.assertEqual(message.replies, [])

    async def test_on_message_skips_bots_and_replies_once(self):
        cfg = make_cfg({"channel_ids": [100], "cooldown_seconds": 0,
                        "rules": {"fpanel": {"keywords": ["fpanel"], "response": "here"}}})
        service = self._service(cfg)
        bot_message = self._message("fpanel", bot=True)
        with mock.patch.dict(config.TICKET_GUILDS, {1: cfg}):
            await Tickets.on_message(service, bot_message)
            self.assertEqual(bot_message.replies, [])
            user_message = self._message("fpanel")
            await Tickets.on_message(service, user_message)
        self.assertEqual(len(user_message.replies), 1)

    async def test_cooldown_stops_a_quick_repeat(self):
        cfg = make_cfg({"channel_ids": [100], "cooldown_seconds": 60,
                        "rules": {"fpanel": {"keywords": ["fpanel"], "response": "here"}}})
        service = self._service(cfg)
        with mock.patch.dict(config.TICKET_GUILDS, {1: cfg}), \
                mock.patch("desk.tickets.time.monotonic", return_value=1000.0):
            first = self._message("fpanel")
            self.assertTrue(await service.handle_auto_reply(first))
            second = self._message("fpanel")
            self.assertFalse(await service.handle_auto_reply(second))
        self.assertEqual(second.replies, [])
        with mock.patch.dict(config.TICKET_GUILDS, {1: cfg}), \
                mock.patch("desk.tickets.time.monotonic", return_value=1100.0):
            third = self._message("fpanel")
            self.assertTrue(await service.handle_auto_reply(third))


if __name__ == "__main__":
    unittest.main()

"""The new ticket dashboard (/ticketpanel): config, overview counts, view and commands."""
import os as _os
import tempfile as _tempfile

# Keep the JSON ledger away from the real one (must be set before `config` is imported).
_os.environ.setdefault("INVOICE_BOT_DATA", _os.path.join(_tempfile.mkdtemp(prefix="zarbot-ledger-"), "data.json"))

import shutil  # noqa: E402
import tempfile  # noqa: E402
import types  # noqa: E402
import unittest  # noqa: E402
import warnings  # noqa: E402
from unittest import mock  # noqa: E402

import config  # noqa: E402
from desk import views  # noqa: E402
from desk.database import Database  # noqa: E402
from desk.tickets import TicketPanel, Tickets  # noqa: E402

warnings.filterwarnings("ignore", category=DeprecationWarning)


def walk(view):
    out = []

    def visit(node):
        if isinstance(node, dict):
            out.append(node)
            for value in node.values():
                visit(value)
        elif isinstance(node, (list, tuple)):
            for item in node:
                visit(item)

    visit(view.to_components())
    return out


def texts(view):
    parts = []
    embed = getattr(view, "embed", None)
    if embed is not None:
        parts += [embed.description or "", embed.title or "", (embed.footer.text or "")]
    parts += [n.get("content", "") for n in walk(view) if n.get("type") == 10]
    return "\n".join(parts)


class FakeUser:
    def __init__(self, user_id=7, name="Bibi"):
        self.id, self.display_name, self.mention = user_id, name, f"<@{user_id}>"


class FakeGuild:
    def __init__(self, guild_id=1, name="Test Server"):
        self.id, self.name = guild_id, name


class FakeInteraction:
    def __init__(self, guild, user=None, values=()):
        self.guild, self.user = guild, user or FakeUser()
        self.client = types.SimpleNamespace()
        self.data = {"values": list(values)}
        self.sent, self._done = [], False
        self.response = types.SimpleNamespace(defer=self._defer, is_done=lambda: self._done,
                                              send_message=self._send)
        self.followup = types.SimpleNamespace(send=self._send)

    async def _defer(self, **kw):
        self._done = True

    async def _send(self, *a, **kw):
        self._done = True
        self.sent.append(kw)


class ConfigTests(unittest.TestCase):
    def cfg(self, **dashboard):
        return config._parse_guild_tickets(
            1, {"categories": {"tickets": 10, "billing": 20}, "dashboard": dashboard})

    def test_default_dashboard_categories_match_the_panel(self):
        cfg = self.cfg()
        self.assertEqual([c.key for c in cfg.dashboard_categories],
                         ["host_purchase", "technical_support", "general_support", "free_servers"])
        self.assertEqual([c.label for c in cfg.dashboard_categories],
                         ["Host Purchase", "Technical Support", "General Support", "Free Servers"])
        self.assertEqual(cfg.dashboard_channel_id, None)

    def test_dashboard_block_per_server(self):
        cfg = self.cfg(channel_id=55, brand="Acme", tagline="HELP",
                       categories={"host_purchase": {"department": "billing", "label": "Buy"},
                                   "custom": {"label": "Other", "department": "tickets"}},
                       links={"website": "https://acme.example", "bad": "not-a-url"})
        self.assertEqual(cfg.dashboard_channel_id, 55)
        self.assertEqual((cfg.dashboard_brand, cfg.dashboard_tagline), ("Acme", "HELP"))
        self.assertEqual([c.key for c in cfg.dashboard_categories], ["host_purchase", "custom"])
        first = cfg.dashboard_category("host_purchase")
        self.assertEqual((first.label, first.department), ("Buy", "billing"))
        self.assertEqual(cfg.dashboard_category("CUSTOM").label, "Other")
        self.assertIsNone(cfg.dashboard_category("missing"))
        self.assertEqual([(l.key, l.url) for l in cfg.dashboard_links],
                         [("website", "https://acme.example"), ("bad", "")])

    def test_bundled_banner_exists_and_old_panel_is_unchanged(self):
        cfg = self.cfg()
        self.assertTrue(_os.path.exists(cfg.dashboard_banner))
        self.assertEqual(cfg.panel_title, config.TICKET_PANEL_TITLE)
        self.assertEqual(cfg.panel_button, config.TICKET_PANEL_BUTTON)


class ViewTests(unittest.TestCase):
    def cfg(self, **dashboard):
        return config._parse_guild_tickets(
            1, {"categories": {"tickets": 10}, "dashboard": dashboard})

    def test_dashboard_shows_heading_categories_overview_and_links(self):
        cfg = self.cfg(links={"website": {"label": "Website", "url": "https://acme.example"},
                              "faq": {"label": "FAQ", "url": ""}})
        view = views.TicketDashboardView(object(), cfg,
                                         {"open": 18, "in_progress": 7, "closed_24h": 42})
        nodes = walk(view)
        body = texts(view)
        # One V2 container with the brand side colour: everything lives inside the box.
        self.assertIsInstance(view, views.discord.ui.LayoutView)
        self.assertFalse(hasattr(view, "embed"))
        containers = [n for n in nodes if n.get("type") == 17]
        self.assertEqual(len(containers), 1)
        self.assertEqual(containers[0]["accent_color"],
                         views.discord.Colour.from_str(views.config.BRAND_COLOR).value)
        self.assertEqual(len(view.children), 1)
        children = containers[0]["components"]
        # Order inside the box: banner, header, divider, question, select, divider,
        # overview, divider, footer buttons.
        self.assertEqual(children[0]["type"], 12)  # banner at the top
        self.assertEqual(children[0]["items"][0]["media"]["url"],
                         "attachment://ticket_dashboard_banner.png")
        self.assertEqual(children[-1]["type"], 1)  # link buttons in the footer
        self.assertEqual(children[-1]["components"][0]["label"], "Website")
        types = [c["type"] for c in children]
        self.assertEqual(types[1], 10)                 # brand heading
        self.assertEqual(types[2], 14)                 # thin divider
        self.assertEqual(types[3], 10)                 # select heading
        self.assertEqual(types[5], 1)                  # select menu row
        self.assertEqual(children[5]["components"][0]["type"], 3)
        self.assertEqual(types[6], 14)                 # thin divider
        self.assertEqual(types[7], 10)                 # overview heading
        self.assertEqual(types[9], 14)                 # thin divider before footer
        self.assertEqual(len([t for t in types if t == 14]), 3)
        self.assertIn("## HectorHosting", body)
        self.assertIn("Select a Ticket Category", body)
        self.assertIn("Choose the option that best fits your request.", body)
        self.assertIn("Open: **18**", body)
        self.assertIn("In Progress: **7**", body)
        self.assertIn("Closed (24h): **42**", body)
        selects = [n for n in nodes if n.get("type") == 3]
        self.assertEqual(len(selects), 1)
        self.assertEqual(selects[0]["custom_id"], "tdash:category")
        self.assertEqual(selects[0]["placeholder"], "Select a Ticket Category")
        self.assertEqual([(o["label"], o["value"]) for o in selects[0]["options"]],
                         [("Host Purchase", "host_purchase"),
                          ("Technical Support", "technical_support"),
                          ("General Support", "general_support"),
                          ("Free Servers", "free_servers")])
        buttons = [n for n in nodes if n.get("type") == 2]
        self.assertFalse([b for b in buttons if str(b.get("custom_id") or "").startswith("tdash:open:")])
        self.assertEqual([(b["label"], b.get("url"), bool(b.get("disabled"))) for b in buttons],
                         [("Website", "https://acme.example", False),
                          ("FAQ", None, True)])  # footer stays visible, no emoji
        self.assertTrue(all(not b.get("emoji") for b in buttons))

    def test_old_ticket_panel_is_still_available(self):
        view = views.TicketOpenPanelView(object())
        ids = {n.get("custom_id") for n in walk(view)}
        self.assertIn("ticketopen:create", ids)


class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.dir = tempfile.mkdtemp(prefix="zarbot-dashboard-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db = Database(_os.path.join(self.dir, "t.db"))
        await self.db.connect()
        self.addAsyncCleanup(self.db.close)

    async def test_overview_counts(self):
        create = lambda subject, kind="support": self.db.create_ticket(
            1, subject=subject, kind=kind, priority="normal", client_discord_id=7,
            client_name="Bibi", channel_id=None, guild_id=1)
        open_id = await create("open unclaimed")
        claimed_id = await create("claimed open")
        await self.db.set_ticket_claimed(1, claimed_id, 9)
        pending_id = await create("pending")
        await self.db.set_ticket_status(1, pending_id, "pending")
        closed_id = await create("closed today")
        await self.db.set_ticket_status(1, closed_id, "closed", "done")
        old_id = await create("closed long ago")
        await self.db.set_ticket_status(1, old_id, "closed", "done")
        await self.db.conn.execute("UPDATE tickets SET closed_at=datetime('now','-2 days') WHERE id=?",
                                   (old_id,))
        await self.db.conn.commit()
        await self.db.create_ticket(
            1, subject="other server", kind="support", priority="normal", client_discord_id=7,
            client_name="Bibi", channel_id=None, guild_id=None)
        overview = await self.db.ticket_overview(1)
        self.assertEqual(overview, {"open": 1, "in_progress": 2, "closed_24h": 1})

    async def test_dashboards_are_saved_listed_and_removed(self):
        row_id = await self.db.add_ticket_dashboard(1, 1, 500, 501)
        self.assertEqual(row_id, await self.db.add_ticket_dashboard(1, 1, 500, 501))  # no duplicate
        rows = await self.db.ticket_dashboards(1)
        self.assertEqual([(r["channel_id"], r["message_id"]) for r in rows], [(500, 501)])
        self.assertEqual(await self.db.ticket_dashboards(2), [])
        await self.db.remove_ticket_dashboard(row_id)
        self.assertEqual(await self.db.ticket_dashboards(1), [])


class FlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_selecting_a_category_opens_a_ticket_in_its_department(self):
        cfg = config._parse_guild_tickets(1, {
            "categories": {"tickets": 10, "billing": 20, "support": 30, "free": 40},
            "dashboard": {"categories": {"host_purchase": {"department": "billing", "kind": "purchase"}}}})
        calls = []

        class Service:
            def begin_create(self, uid):
                return True

            def end_create(self, uid):
                pass

            async def open_ticket(self, interaction, **kw):
                calls.append(kw)

        service = Service()
        interaction = FakeInteraction(FakeGuild(1), FakeUser(7), values=["host_purchase"])
        interaction.data = {"custom_id": "tdash:category", "values": ["host_purchase"]}
        interaction.client.tickets = service
        with mock.patch.dict(config.TICKET_GUILDS, {1: cfg}):
            view = views.TicketDashboardView(object(), cfg)
            await view.on_category(interaction)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["client"].id, 7)
        self.assertEqual(calls[0]["department"], "billing")
        self.assertEqual(calls[0]["kind"], "purchase")
        self.assertIn("Host Purchase", calls[0]["subject"])
        self.assertTrue(interaction._done)


class CommandTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.dir = tempfile.mkdtemp(prefix="zarbot-dashboard-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db = Database(_os.path.join(self.dir, "t.db"))
        await self.db.connect()
        self.addAsyncCleanup(self.db.close)
        self.cfg = config._parse_guild_tickets(1, {
            "categories": {"tickets": 10},
            "dashboard": {"channel_id": 60, "links": {"website": "https://acme.example"}}})
        self.guild = FakeGuild(1)
        self.edits = []

        edits = self.edits

        class Channel:
            id = 60
            guild = self.guild
            mention = "<#60>"

            async def send(self, **kw):
                self.sent = kw
                return types.SimpleNamespace(id=90)

            def get_partial_message(self, message_id):
                async def edit(**kw):
                    edits.append(kw)
                return types.SimpleNamespace(edit=edit)

        self.channel = Channel()

    def _service(self):
        service = Tickets.__new__(Tickets)
        service.bot = types.SimpleNamespace(db=self.db, get_channel=lambda cid: self.channel if cid == 60 else None)
        service.bot.tickets = service
        service._dashboard_pending, service._tasks = set(), set()
        return service

    async def test_post_and_refresh_commands(self):
        service = self._service()
        bot = types.SimpleNamespace(db=self.db, tickets=service, get_channel=service.bot.get_channel)
        panel = TicketPanel.__new__(TicketPanel)
        panel.bot = bot
        with mock.patch.dict(config.TICKET_GUILDS, {1: self.cfg}):
            posted = FakeInteraction(self.guild)
            await TicketPanel.post_cmd.callback(panel, posted, None)
            self.assertIn("New ticket dashboard posted",
                          "\n".join(texts(v["view"]) for v in posted.sent if "view" in v))
            rows = await self.db.ticket_dashboards(1)
            self.assertEqual([(r["channel_id"], r["message_id"]) for r in rows], [(60, 90)])
            self.assertTrue(self.channel.sent["view"].__class__ is views.TicketDashboardView)
            self.assertNotIn("embed", self.channel.sent)
            self.assertIn("file", self.channel.sent)  # banner attached
            refreshed = FakeInteraction(self.guild)
            await TicketPanel.refresh_cmd.callback(panel, refreshed)
            self.assertIn("Refreshed **1**",
                          "\n".join(texts(v["view"]) for v in refreshed.sent if "view" in v))
            self.assertEqual(len(self.edits), 1)
            self.assertIsNone(self.edits[0]["embed"])
            self.assertIsNone(self.edits[0]["content"])
            self.assertIn("view", self.edits[0])
            self.assertEqual(self.edits[0]["attachments"][0].filename, "ticket_dashboard_banner.png")

    def test_commands_exist_with_expected_names(self):
        post, refresh, setup = TicketPanel.post_cmd, TicketPanel.refresh_cmd, TicketPanel.setup_cmd
        self.assertEqual((post.name, refresh.name, setup.name), ("post", "refresh", "setup"))
        self.assertEqual([(p.name, p.required) for p in post.parameters], [("channel", False)])
        # The old commands are kept.
        self.assertEqual(Tickets.panel.name, "panel")
        self.assertEqual(Tickets.dashboard.name, "dashboard")


if __name__ == "__main__":
    unittest.main()

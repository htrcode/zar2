"""/ticket grant and /ticket revoke: one member gets access to every ticket in a server."""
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

import discord  # noqa: E402

from desk.database import Database  # noqa: E402
from desk.tickets import Tickets  # noqa: E402
from tests.test_departments import _Category, _Channel, _Departments, _Guild, _Member, _Role  # noqa: E402

warnings.filterwarnings("ignore", category=DeprecationWarning)


def http_error(cls, status=500):
    return cls(types.SimpleNamespace(status=status, reason="x"), "boom")


def text_of(view):
    out = []

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == 10:
                out.append(node["content"])
            for child in node.get("components", []) or []:
                walk(child)

    for top in view.to_components():
        walk(top)
    return "\n".join(out)


class Chan(_Channel):
    """A ticket channel that records permission changes and messages."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.perm_calls, self.sent, self.perm_error = [], [], None
        self.overwrites = {}

    async def set_permissions(self, target, *, overwrite=None, reason=None):
        if self.perm_error:
            raise self.perm_error
        self.perm_calls.append((target, overwrite, reason))
        if overwrite is None:
            self.overwrites.pop(target, None)
        else:
            self.overwrites[target] = overwrite

    async def send(self, **kw):
        self.sent.append(kw)


class FakeInteraction:
    def __init__(self, channel, user, guild):
        self.channel, self.channel_id, self.user, self.guild = channel, channel.id, user, guild
        self.sent, self._done = [], False
        self.response = types.SimpleNamespace(defer=self._defer, is_done=lambda: self._done,
                                              send_message=self._send)
        self.followup = types.SimpleNamespace(send=self._send)

    async def _defer(self, **kw):
        self._done = True

    async def _send(self, *a, **kw):
        self._done = True
        self.sent.append(kw["view"])

    @property
    def text(self):
        return "\n".join(text_of(v) for v in self.sent)


class Base(_Departments, unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.dir = tempfile.mkdtemp(prefix="zarbot-grants-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db = Database(_os.path.join(self.dir, "t.db"))
        await self.db.connect()
        self.addAsyncCleanup(self.db.close)
        self.billing_cat, self.support_cat = _Category(111, "Billing"), _Category(222, "Technical Support")
        self.channel = Chan(category=self.billing_cat)
        self.other = Chan(channel_id=501, category=self.support_cat, name="ticket-0002")
        self.guild = _Guild([self.billing_role, self.support_role, self.manager_role],
                            [self.billing_cat, self.support_cat])
        self.owner, self.friend, self.outsider = _Member(7), _Member(22), _Member(23)
        self.staff = _Member(9, administrator=True)
        for member in (self.owner, self.friend, self.outsider, self.staff):
            self.guild.members[member.id] = member
        self.channels = {self.channel.id: self.channel, self.other.id: self.other}
        self.guild._channels.update(self.channels)
        self.service = Tickets.__new__(Tickets)
        self.service.bot = types.SimpleNamespace(db=self.db, get_channel=self.channels.get)
        self.service._moving, self.service._moved = set(), {}
        self.service._staff_users = {}
        self.service._blocked_users = {}
        self.service.request_refresh = lambda ticket_id: None
        self.service._log = mock.AsyncMock()
        self.service.save_transcript = mock.AsyncMock(return_value=None)
        self.ticket_id = await self.db.create_ticket(
            1, subject="Need a VPS", kind="support", priority="normal", client_discord_id=7,
            client_name="Bibi", channel_id=self.channel.id, guild_id=1)
        self.second_id = await self.db.create_ticket(
            1, subject="Node down", kind="support", priority="normal", client_discord_id=7,
            client_name="Bibi", channel_id=self.other.id, guild_id=1)

    async def grant(self, member=None):
        return await self.service.grant_ticket_staff(self.guild, member or self.friend, self.staff)

    async def revoke(self, member=None):
        return await self.service.revoke_ticket_staff(self.guild, member or self.friend, self.staff)

    def overwrite_for(self, overwrites, user_id):
        return next(ow for target, ow in overwrites.items()
                    if getattr(target, "id", None) == user_id and not isinstance(target, _Role))


# ---------------------------------------------------------------------------
class GrantTests(Base):
    async def test_grant_saves_it_and_covers_every_open_ticket(self):
        updated, failed = await self.grant()
        self.assertEqual((updated, failed), (2, 0))
        for channel in (self.channel, self.other):
            target, overwrite, reason = channel.perm_calls[0]
            self.assertIs(target, self.friend)
            for allowed in ("view_channel", "send_messages", "manage_messages", "read_message_history"):
                self.assertTrue(getattr(overwrite, allowed), allowed)
            self.assertIn("ticket staff access", reason.lower())
        self.assertEqual(await self.db.ticket_staff_users(1), [22])
        self.assertIn(22, self.service.granted_staff_ids(self.guild))
        self.assertIn("ticket.staff_grant", [a["action"] for a in await self.db.recent_audit(20)])

    async def test_a_closed_ticket_is_left_alone(self):
        await self.db.set_ticket_status(1, self.second_id, "closed", "done")
        updated, failed = await self.grant()
        self.assertEqual((updated, failed), (1, 0))
        self.assertEqual(self.other.perm_calls, [])

    async def test_the_granted_member_can_manage_every_department(self):
        await self.grant()
        self.assertTrue(self.service.can_manage(self.friend, self.guild, "support"))
        self.assertTrue(self.service.can_manage(self.friend, self.guild, "billing"))
        self.assertTrue(self.service.is_ticket_staff_member(self.friend, self.guild))
        self.assertFalse(self.service.can_manage(self.outsider, self.guild, "support"))
        self.assertFalse(self.service.is_ticket_staff_member(self.outsider, self.guild))

    async def test_a_grant_in_one_server_does_not_leak_into_another(self):
        await self.grant()
        elsewhere = _Guild([self.billing_role], [])
        elsewhere.id = 2
        self.assertFalse(self.service.is_ticket_staff_member(self.friend, elsewhere))
        self.assertEqual(self.service.granted_staff_ids(elsewhere), set())

    async def test_refusals_change_nothing(self):
        bot_user = _Member(30)
        bot_user.bot = True
        billing_staff = _Member(31, [self.billing_role])
        for member, expected in ((bot_user, "Bots"), (billing_staff, "through their roles")):
            with self.assertRaisesRegex(ValueError, expected):
                await self.grant(member)
        await self.grant()
        with self.assertRaisesRegex(ValueError, "already has ticket access"):
            await self.grant()
        self.assertEqual(await self.db.ticket_staff_users(1), [22])
        self.assertEqual(len(self.channel.perm_calls), 1)
        self.assertEqual(len(self.other.perm_calls), 1)

    async def test_a_failed_channel_edit_keeps_the_grant_and_is_reported(self):
        self.other.perm_error = http_error(discord.HTTPException, 500)
        updated, failed = await self.grant()
        self.assertEqual((updated, failed), (1, 1))
        self.assertEqual(await self.db.ticket_staff_users(1), [22])   # kept, so a retry can finish
        self.assertIn(22, self.service.granted_staff_ids(self.guild))
        self.other.perm_error = None
        # /ticket sync uses the same overwrite list, so it can finish the missed ticket.
        self.assertTrue(await self.service.sync_permissions(self.guild, self.second_id))

    async def test_the_grant_loads_again_after_a_restart(self):
        await self.grant()
        fresh = Tickets.__new__(Tickets)
        fresh.bot = types.SimpleNamespace(db=self.db, get_channel=self.channels.get)
        fresh._staff_users = {}
        await fresh._load_staff_users()
        self.assertEqual(fresh.granted_staff_ids(self.guild), {22})

    async def test_one_grant_failure_does_not_stop_the_other_tickets(self):
        self.channel.perm_error = http_error(discord.HTTPException, 500)
        updated, failed = await self.grant()
        self.assertEqual((updated, failed), (1, 1))
        self.assertEqual(len(self.other.perm_calls), 1)


class RevokeTests(Base):
    async def test_revoke_takes_back_the_access_everywhere_and_forgets_it(self):
        await self.grant()
        await self.db.set_ticket_status(1, self.second_id, "closed", "done")
        updated, failed = await self.revoke()
        self.assertEqual((updated, failed), (2, 0))       # closed tickets are cleaned too
        for channel in (self.channel, self.other):
            target, overwrite, _ = channel.perm_calls[-1]
            self.assertIs(target, self.friend)
            self.assertFalse(overwrite.view_channel)      # explicit deny: a role cannot let them in
            self.assertFalse(overwrite.send_messages)
        self.assertEqual(await self.db.ticket_staff_users(1), [])
        self.assertEqual(self.service.granted_staff_ids(self.guild), set())
        self.assertEqual(self.service.blocked_user_ids(self.guild), {22})
        self.assertEqual(await self.db.ticket_blocked_users(1), [22])
        self.assertIn("ticket.staff_revoke", [a["action"] for a in await self.db.recent_audit(20)])

    async def test_revoke_refuses_someone_who_was_not_granted(self):
        with self.assertRaisesRegex(ValueError, "not given access"):
            await self.revoke(self.outsider)
        self.assertEqual(self.channel.perm_calls, [])

    async def test_revoke_removes_access_given_by_hand_in_discord(self):
        self.channel.overwrites[self.friend] = discord.PermissionOverwrite(view_channel=True)
        updated, failed = await self.revoke()
        self.assertEqual((updated, failed), (1, 0))
        self.assertEqual(self.channel.perm_calls[-1][:2], (self.friend, None))
        self.assertEqual(self.other.perm_calls, [])
        self.assertNotIn(self.friend, self.channel.overwrites)

    async def test_revoke_keeps_the_owner_and_added_members_own_tickets(self):
        self.channel.overwrites[self.owner] = discord.PermissionOverwrite(view_channel=True)
        with self.assertRaisesRegex(ValueError, "not given access"):
            await self.revoke(self.owner)
        self.assertEqual(self.channel.perm_calls, [])
        self.assertIn(self.owner, self.channel.overwrites)

    async def test_revoke_refuses_member_whose_access_comes_from_a_role(self):
        role_staff = _Member(31, [self.billing_role])
        with self.assertRaisesRegex(ValueError, "through their roles"):
            await self.revoke(role_staff)
        self.assertEqual(self.channel.perm_calls, [])

    async def test_a_failed_revoke_keeps_the_grant_so_it_can_be_retried(self):
        await self.grant()
        self.other.perm_error = http_error(discord.HTTPException, 500)
        with self.assertRaisesRegex(ValueError, "still recorded"):
            await self.revoke()
        self.assertEqual(await self.db.ticket_staff_users(1), [22])
        self.other.perm_error = None
        await self.revoke()
        self.assertEqual(await self.db.ticket_staff_users(1), [])

    async def test_revoke_keeps_access_that_did_not_come_from_the_grant(self):
        await self.db.add_ticket_member(1, self.second_id, 22)   # /ticket add on one ticket
        await self.grant()
        await self.revoke()
        target, overwrite, _ = self.other.perm_calls[-1]
        self.assertIs(target, self.friend)
        self.assertTrue(overwrite is not None and overwrite.view_channel)   # still added to it
        self.assertEqual(await self.db.ticket_members(self.second_id), [22])
        self.assertEqual(await self.db.ticket_staff_users(1), [])

    async def test_a_missing_channel_or_overwrite_is_not_an_error(self):
        await self.grant()
        self.channels.pop(self.other.id)          # channel deleted: skipped
        self.guild._channels.pop(self.other.id)
        self.channel.perm_error = http_error(discord.NotFound, 404)  # overwrite already gone
        updated, failed = await self.revoke()
        self.assertEqual((updated, failed), (1, 0))
        self.assertEqual(await self.db.ticket_staff_users(1), [])

    async def test_revoke_also_blocks_old_ticket_channels_missing_from_the_database(self):
        old = Chan(channel_id=777, category=self.billing_cat, name="ticket-0037")
        self.channels[old.id], self.guild._channels[old.id] = old, old
        await self.grant()
        self.assertTrue(old.overwrites[self.friend].view_channel)   # grant reaches old channels too
        updated, failed = await self.revoke()
        self.assertEqual(failed, 0)
        self.assertFalse(old.overwrites[self.friend].view_channel)
        self.assertFalse(old.overwrites[self.friend].send_messages)

    async def test_revoke_keeps_a_granted_members_own_ticket(self):
        own = Chan(channel_id=888, category=self.billing_cat, name="ticket-0003")
        self.channels[own.id], self.guild._channels[own.id] = own, own
        await self.db.create_ticket(22, subject="Mine", kind="support", priority="normal",
                                    client_discord_id=22, client_name="Dan",
                                    channel_id=own.id, guild_id=1)
        await self.grant()
        await self.revoke()
        self.assertTrue(own.overwrites[self.friend].view_channel)

    async def test_a_new_ticket_denies_a_revoked_member_even_with_a_role(self):
        await self.grant()
        await self.revoke()
        opened = Tickets._overwrites(
            self.guild, 7, department="billing",
            staff_user_ids=self.service.granted_staff_ids(self.guild),
            blocked_user_ids=self.service.blocked_user_ids(self.guild))
        denied = self.overwrite_for(opened, 22)
        self.assertFalse(denied.view_channel)
        self.assertFalse(denied.send_messages)

    async def test_grant_after_revoke_gives_access_again_and_lifts_the_block(self):
        await self.grant()
        await self.revoke()
        updated, failed = await self.grant()
        self.assertEqual(failed, 0)
        self.assertEqual(self.service.blocked_user_ids(self.guild), set())
        self.assertEqual(await self.db.ticket_blocked_users(1), [])
        self.assertTrue(self.channel.overwrites[self.friend].view_channel)
        self.assertTrue(self.channel.overwrites[self.friend].send_messages)

    async def test_a_block_loads_again_after_a_restart(self):
        await self.grant()
        await self.revoke()
        fresh = Tickets.__new__(Tickets)
        fresh.bot = types.SimpleNamespace(db=self.db, get_channel=self.channels.get)
        fresh._staff_users = {}
        await fresh._load_staff_users()
        self.assertEqual(fresh.blocked_user_ids(self.guild), {22})
        self.assertEqual(fresh.granted_staff_ids(self.guild), set())


class RebuildTests(Base):
    """Close, reopen and Move rebuild the whole permission list, so the grant must survive them."""

    async def test_overwrites_give_a_granted_member_staff_rights(self):
        opened = Tickets._overwrites(self.guild, 7, department="billing", staff_user_ids=[22])
        granted = self.overwrite_for(opened, 22)
        self.assertTrue(granted.view_channel and granted.send_messages and granted.manage_messages)
        closed = Tickets._overwrites(self.guild, 7, closed=True, department="billing", staff_user_ids=[22])
        locked = self.overwrite_for(closed, 22)
        self.assertFalse(locked.view_channel or locked.send_messages)   # locked like the staff roles
        self.assertTrue(locked.read_message_history)

    async def test_granted_access_survives_close_reopen_and_move(self):
        await self.grant()
        await self.service.close_ticket(self.guild, self.ticket_id, self.staff, "done")
        closed = self.overwrite_for(self.channel.edits[-1]["overwrites"], 22)
        self.assertFalse(closed.view_channel)
        await self.service.reopen_ticket(self.guild, self.ticket_id, self.staff)
        self.assertTrue(self.overwrite_for(self.channel.edits[-1]["overwrites"], 22).view_channel)
        mover = _Member(9, [self.support_role], manage_channels=True)
        await self.service.move_ticket(self.guild, self.ticket_id, mover, "support", "Needs tech", "support-0001")
        moved = self.channel.edits[-1]["overwrites"]
        self.assertTrue(self.overwrite_for(moved, 22).view_channel)
        self.assertTrue(self.overwrite_for(moved, 22).send_messages)

    async def test_a_revoked_member_is_not_brought_back_by_a_later_rebuild(self):
        await self.grant()
        await self.revoke()
        await self.service.close_ticket(self.guild, self.ticket_id, self.staff, "done")
        closed = self.overwrite_for(self.channel.edits[-1]["overwrites"], 22)
        self.assertFalse(closed.view_channel)
        self.assertFalse(closed.send_messages)


class CommandTests(Base):
    def interaction(self, user=None):
        return FakeInteraction(self.channel, user or self.staff, self.guild)

    async def test_grant_and_revoke_from_a_command(self):
        done = self.interaction()
        await Tickets.grant_cmd.callback(self.service, done, self.friend)
        self.assertIn("can now see and manage every ticket", done.text)
        self.assertEqual(await self.db.ticket_staff_users(1), [22])
        gone = self.interaction()
        await Tickets.revoke_cmd.callback(self.service, gone, self.friend)
        self.assertIn("no longer has ticket access", gone.text)
        self.assertEqual(await self.db.ticket_staff_users(1), [])

    async def test_a_granted_member_cannot_grant_access_to_anyone_else(self):
        await self.grant()
        done = self.interaction(self.friend)
        await Tickets.grant_cmd.callback(self.service, done, self.outsider)
        self.assertIn("Only this server's ticket staff or an administrator", done.text)
        self.assertEqual(await self.db.ticket_staff_users(1), [22])

    async def test_errors_are_shown_to_staff(self):
        bot_user = _Member(30)
        bot_user.bot = True
        done = self.interaction()
        await Tickets.grant_cmd.callback(self.service, done, bot_user)
        self.assertIn("❌", done.text)

    def test_the_commands_exist_with_the_expected_options(self):
        grant, revoke = Tickets.grant_cmd, Tickets.revoke_cmd
        self.assertEqual((grant.name, revoke.name), ("grant", "revoke"))
        for command in (grant, revoke):
            self.assertEqual([(p.name, p.required) for p in command.parameters], [("member", True)])


if __name__ == "__main__":
    unittest.main()

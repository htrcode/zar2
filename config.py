"""Configuration for the invoice / ticket / sales bot.

No .env file needed
-------------------
Fill in the values in the "EDIT THESE" block below (use the Pterodactyl file
manager to edit this file on the server). If you *do* set environment
variables / Startup variables on the panel, those take priority over the
values written here (same names, e.g. ``DISCORD_BOT_TOKEN``, ``GUILD_ID``).

Channel routing
---------------
``INVOICE_CHANNEL_ID``     new invoices are posted here (and nowhere else).
``STATEMENTS_CHANNEL_ID``  Sales Statements and Expense Statements are posted here.

Do not commit your real token to a public repository.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Union

BASE_DIR = Path(__file__).resolve().parent

# ==========================================================================
# EDIT THESE
# ==========================================================================
BOT_TOKEN = ""  # paste your bot token between the quotes

# Your server id(s). One id, or several separated by commas: "123,456".
# The bot must already be IN the server. Leave "" to sync commands globally.
GUILD_ID = ""

INVOICE_CHANNEL_ID = 0  # channel id where new invoices are posted
STATEMENTS_CHANNEL_ID = 0  # channel id for Sales / Expense Statements

# --- Companies (multi-company finance) ---------------------------------------
# Every sale, expense, revenue entry and invoice is stored against one of these
# three companies (key -> name), and its statement is posted only to that
# company's own channel. A company channel may live in another server; the bot
# must be a member there with View Channel + Send Messages.
#
# Fill in the channel ids here, or as panel / environment variables:
#   COMPANY_ZARBUNEX_STATEMENT_CHANNEL_ID, COMPANY_HECTORHOST_STATEMENT_CHANNEL_ID,
#   COMPANY_MATRIXMC_STATEMENT_CHANNEL_ID
#   COMPANY_ZARBUNEX_INVOICE_CHANNEL_ID, ... (optional: invoice cards; defaults
#   to the same company's statement channel)
#   COMPANY_ZARBUNEX_NAME, ... (optional display-name override)
# Leave an id at 0 until you have the real channel: the commands then refuse to
# save instead of posting one company's money into another company's channel.
COMPANY_CONFIG = {
    "zarbunex": {"name": "Zarbunex PVT LTD", "statement_channel_id": 1556286235310297180, "invoice_channel_id": 1570954767189020853},
    "hectorhost": {"name": "HectorHost", "statement_channel_id": 1556284232219758774, "invoice_channel_id": 1570954767189020853},
    "matrixmc": {"name": "MatrixMC", "statement_channel_id": 1556286093425508453, "invoice_channel_id": 1570954767189020853},
}

# Roles allowed to use the finance / invoice / ticket / sales commands
# (server administrators always can). Role ids separated by commas: "111,222"
STAFF_ROLE_IDS = ""

BRAND_TAGLINE = ""  # small line under every card title, e.g. "Hector Hosting"
UTC_OFFSET_HOURS = 5.5  # fallback offset for dates (5.5 = India / IST)
TIMEZONE = "Asia/Kolkata"  # used for due dates, follow-ups and reports
CURRENCY = "INR"  # INR shows ₹ with Indian digit grouping

# --- Live USD prices -----------------------------------------------------
# Cards posted with /embed show the USD equivalent next to every INR price
# ("₹999 / month" becomes "₹999 / $10.64 per month") and are edited when the rate
# changes. The free feeds only update once a day, so the bot checks every
# FX_REFRESH_MINUTES (30-60) but calls the feed only when a new rate can exist.
FX_ENABLED = True
FX_REFRESH_MINUTES = 60
FX_API_URLS = ""  # optional: your own comma-separated feed URLs (JSON with rates.INR) instead of the defaults

# Optional extra channel ids (comma separated) that also receive every
# invoice / payment card. Usually leave empty.
TRANSACTION_CHANNEL_IDS = ""
LOG_CHANNEL_ID = 0  # overdue-invoice alerts and general logs (optional)

# --- Tickets -------------------------------------------------------------
# Category ids (Discord: User Settings > Advanced > Developer Mode, then right-click the
# category > Copy Category ID). Leave 0 for any category you do not have.
TICKET_DEFAULT_CATEGORY_ID = 0  # "Tickets" - every new ticket is created here (falls back to Billing if 0)
TICKET_CATEGORY_ID = 0  # "Billing" category (kept as before)
TICKET_SUPPORT_CATEGORY_ID = 0  # "Technical Support" category (also a Complete Purchase target)
TICKET_PARTNERSHIP_CATEGORY_ID = 0  # "Partnership" category (also a Complete Purchase target)
TICKET_RECRUITMENT_CATEGORY_ID = 0  # "Recruitment" category
TICKET_ACTIVE_CLIENTS_CATEGORY_ID = 0  # "Active Clients" category
TICKET_OUTDATED_CLIENTS_CATEGORY_ID = 0  # "Outdated Clients" category
TICKET_FOLLOWUP_CATEGORY_ID = 0  # "Follow Up" category
TICKET_FREE_USERS_CATEGORY_ID = 0  # "Free Users" category (free-tier clients)
TICKET_CLOSED_CATEGORY_ID = 0  # closed tickets are moved here (optional)
TICKET_STAFF_ROLE_IDS = "1306187155147849790"  # roles that see every ticket (falls back to STAFF_ROLE_IDS)

# --- Department staff roles (one set per ticket category) ------------------
# Staff with a category's role(s) can see and manage that category's tickets, and
# access is handed over when a ticket is moved. One id, or several separated by
# commas: "111,222". Leave "" for a category your team does not split up: then
# TICKET_STAFF_ROLE_IDS (any ticket staff) cover it, exactly as before.
TICKET_DEFAULT_STAFF_ROLE_IDS = "1306187155147849790"  # "Tickets" (the default category)
TICKET_BILLING_STAFF_ROLE_IDS = "1306187155147849790"  # "Billing"
TICKET_SUPPORT_STAFF_ROLE_IDS = "1306187155147849790"  # "Technical Support"
TICKET_PARTNERSHIP_STAFF_ROLE_IDS = "1306187155147849790"  # "Partnership"
TICKET_RECRUITMENT_STAFF_ROLE_IDS = "1306187155147849790"  # "Recruitment"
TICKET_ACTIVE_CLIENTS_STAFF_ROLE_IDS = "1306187155147849790"  # "Active Clients"
TICKET_OUTDATED_CLIENTS_STAFF_ROLE_IDS = "1306187155147849790"  # "Outdated Clients"
TICKET_FOLLOWUP_STAFF_ROLE_IDS = "1306187155147849790"  # "Follow Up"
TICKET_FREE_USERS_STAFF_ROLE_IDS = "1306187155147849790"  # "Free Users"
# Roles that may see and manage EVERY ticket whatever its department (managers,
# supervisors). They are never removed when a ticket moves. Administrators and
# the ticket owner always keep access too.
TICKET_CROSS_DEPARTMENT_ROLE_IDS = "1306187155147849790"

TICKET_LOG_CHANNEL_ID = 0  # close/reopen logs, stale-ticket digest
TICKET_TRANSCRIPT_CHANNEL_ID = 0  # long-term transcript archive (falls back to the log channel)
TICKET_AUTO_CLOSE_HOURS = 24  # open tickets are closed this many hours after creation (unless kept open)
TICKET_CLOSED_DELETE_HOURS = 12  # closed tickets are deleted this many hours after they were closed
TICKET_PREFIX = "ticket"
TICKET_CLOSED_PREFIX = "closed"
TICKET_STALE_DAYS = 3  # tickets idle this long show up as stale
TICKET_MAX_OPEN_PER_USER = 3  # 0 = unlimited (staff are never limited)

# --- Keyword auto-responder ------------------------------------------------
# The bot replies with a message when someone writes a keyword, but ONLY in
# the channels you list here. Example:
#   AUTO_RESPONDER_CHANNEL_IDS = "111,222"
#   AUTO_RESPONDER_RULES = {"fpanel": "Here is the Free Panel: https://..."}
# One rule with several keywords:
#   AUTO_RESPONDER_RULES = {"free_panel": {"keywords": ["fpanel", "free panel"],
#                                         "response": "Here is the Free Panel: https://..."}}
# A server can set its own block as "auto_responder" in ticket_guilds.json
# (channel_ids, cooldown_seconds, rules) — see that file.
AUTO_RESPONDER_CHANNEL_IDS = ""
AUTO_RESPONDER_COOLDOWN_SECONDS = 10
AUTO_RESPONDER_RULES = {}

# Public panel content. Each server can override these in ticket_guilds.json
# (panel_title / panel_description / panel_button).
TICKET_PANEL_TITLE = "Need Hosting? Create a Ticket"
TICKET_PANEL_DESCRIPTION = ("Create a ticket and our team will assist you. Our staff will identify your request "
                            "and route your ticket to the appropriate department.")
TICKET_PANEL_BUTTON = "Create Ticket"

# --- Sales pipeline ------------------------------------------------------
SALES_CHANNEL_ID = 0  # follow-up reminders (falls back to the ticket log / log channel)
FOLLOWUP_CHECK_MINUTES = 30
SALES_LOOKAHEAD_DAYS = 7

# --- Business details printed on invoice PDFs -----------------------------
BUSINESS_NAME = "HectorHost"
BUSINESS_TAGLINE = "Keep it Running."
BUSINESS_EMAIL = "hectorhostingofficial@gmail.com"
BUSINESS_PHONE = "+91 90489 94076"
BUSINESS_ADDRESS = "Palakkad, Kerala"
BUSINESS_TAX_ID = ""  # e.g. "GSTIN: 32ABCDE1234F1Z5"
PAYMENT_INSTRUCTIONS = "Pay via UPI: viswavisu2005@oksbi"
REFUND_POLICY = "Refunds are only available within 24 hours after the purchase has been made."
TERMS = "Payment is due by the due date shown|Services may be suspended for overdue invoices"
FOOTER_SERVICES = ""  # e.g. "web hosting, game server hosting and virtual machines"
BRAND_COLOR = "#6D28D9"  # accent colour on PDFs
INVOICE_PREFIX = "INV"

# Needed so ticket transcripts contain message text. Turn on
# "Message Content Intent" in the Discord Developer Portal (Bot tab).
# If it is not enabled the bot still starts, just without transcript text.
ENABLE_MESSAGE_CONTENT = True
# ==========================================================================


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _ids(name: str, fallback: Union[str, int, List[int], None]) -> List[int]:
    """List of ids: environment variable first, then the value written above."""
    raw = _env(name)
    if not raw:
        raw = fallback  # type: ignore[assignment]
    if raw in (None, "", 0):
        return []
    if isinstance(raw, int):
        return [raw]
    if isinstance(raw, (list, tuple)):
        return [int(x) for x in raw if int(x)]
    return [int(x) for x in str(raw).replace(";", ",").split(",") if x.strip().isdigit()]


def _one(name: str, fallback: Union[str, int, None]) -> Optional[int]:
    found = _ids(name, fallback)
    return found[0] if found else None


def _text(name: str, fallback: str) -> str:
    return (_env(name) or str(fallback)).strip()


def _number(name: str, fallback: float, cast=int):
    raw = _env(name)
    try:
        return cast(raw) if raw else cast(fallback)
    except ValueError:
        raise RuntimeError(f"{name} must be a number, got {raw!r}")


def _flag(name: str, fallback: bool) -> bool:
    raw = _env(name).lower()
    if not raw:
        return bool(fallback)
    return raw not in ("0", "false", "no", "off")


def _path(value: str, *candidates: str) -> str:
    """First existing file among the configured value and the bundled defaults."""
    for candidate in (value, *candidates):
        if not candidate:
            continue
        p = Path(candidate)
        p = p if p.is_absolute() else BASE_DIR / p
        if p.exists():
            return str(p)
    return str(BASE_DIR / (candidates[-1] if candidates else value))


# ---- core -----------------------------------------------------------------
TOKEN: str = _text("DISCORD_BOT_TOKEN", "") or _text("DISCORD_TOKEN", "") or BOT_TOKEN.strip()
GUILD_IDS: List[int] = _ids("GUILD_ID", GUILD_ID)
GUILD_ID: Optional[int] = GUILD_IDS[0] if GUILD_IDS else None  # first server (kept for older code)
INVOICE_CHANNEL_ID: Optional[int] = _one("INVOICE_CHANNEL_ID", INVOICE_CHANNEL_ID)
STATEMENTS_CHANNEL_ID: Optional[int] = _one("STATEMENTS_CHANNEL_ID", STATEMENTS_CHANNEL_ID)
STAFF_ROLE_IDS: List[int] = _ids("STAFF_ROLE_IDS", STAFF_ROLE_IDS)
LOG_CHANNEL_ID: Optional[int] = _one("LOG_CHANNEL_ID", LOG_CHANNEL_ID)
TRANSACTION_CHANNEL_IDS: List[int] = _ids("TRANSACTION_CHANNEL_IDS", TRANSACTION_CHANNEL_IDS)

BRAND_TAGLINE: str = _text("BRAND_TAGLINE", BRAND_TAGLINE)
UTC_OFFSET_HOURS: float = _number("UTC_OFFSET_HOURS", UTC_OFFSET_HOURS, float)
TIMEZONE: str = _text("TIMEZONE", TIMEZONE)
CURRENCY: str = _text("CURRENCY", CURRENCY).upper()
ENABLE_MESSAGE_CONTENT: bool = _flag("ENABLE_MESSAGE_CONTENT", ENABLE_MESSAGE_CONTENT)
FX_ENABLED: bool = _flag("FX_ENABLED", FX_ENABLED)
FX_REFRESH_MINUTES: int = min(60, max(30, _number("FX_REFRESH_MINUTES", FX_REFRESH_MINUTES)))
FX_API_URLS: List[str] = [u.strip() for u in _text("FX_API_URLS", FX_API_URLS).split(",") if u.strip()]

# ---- storage --------------------------------------------------------------
#: JSON ledger behind Sales / Expense Statements and quick invoices.
DATA_FILE: Path = Path(os.environ.get("INVOICE_BOT_DATA") or BASE_DIR / "data.json")
#: SQLite database behind itemised invoices, tickets, deals and P&L.
_db = Path(_env("DB_PATH") or "data/bot.db")
DB_PATH: str = str(_db if _db.is_absolute() else BASE_DIR / _db)

# ---- tickets --------------------------------------------------------------
TICKET_CATEGORY_ID: Optional[int] = _one("TICKET_CATEGORY_ID", TICKET_CATEGORY_ID)
TICKET_CLOSED_CATEGORY_ID: Optional[int] = _one("TICKET_CLOSED_CATEGORY_ID", TICKET_CLOSED_CATEGORY_ID)
TICKET_SUPPORT_CATEGORY_ID: Optional[int] = _one("TICKET_SUPPORT_CATEGORY_ID", TICKET_SUPPORT_CATEGORY_ID)
TICKET_PARTNERSHIP_CATEGORY_ID: Optional[int] = _one("TICKET_PARTNERSHIP_CATEGORY_ID", TICKET_PARTNERSHIP_CATEGORY_ID)
TICKET_DEFAULT_CATEGORY_ID: Optional[int] = _one("TICKET_DEFAULT_CATEGORY_ID", TICKET_DEFAULT_CATEGORY_ID)
TICKET_RECRUITMENT_CATEGORY_ID: Optional[int] = _one("TICKET_RECRUITMENT_CATEGORY_ID", TICKET_RECRUITMENT_CATEGORY_ID)
TICKET_ACTIVE_CLIENTS_CATEGORY_ID: Optional[int] = _one("TICKET_ACTIVE_CLIENTS_CATEGORY_ID", TICKET_ACTIVE_CLIENTS_CATEGORY_ID)
TICKET_OUTDATED_CLIENTS_CATEGORY_ID: Optional[int] = _one("TICKET_OUTDATED_CLIENTS_CATEGORY_ID", TICKET_OUTDATED_CLIENTS_CATEGORY_ID)
TICKET_FOLLOWUP_CATEGORY_ID: Optional[int] = _one("TICKET_FOLLOWUP_CATEGORY_ID", TICKET_FOLLOWUP_CATEGORY_ID)
TICKET_FREE_USERS_CATEGORY_ID: Optional[int] = _one("TICKET_FREE_USERS_CATEGORY_ID", TICKET_FREE_USERS_CATEGORY_ID)
# Every ticket category staff can move a ticket to: key -> (label, config variable, category id).
TICKET_CATEGORIES = {
    "tickets": ("Tickets", "TICKET_DEFAULT_CATEGORY_ID", TICKET_DEFAULT_CATEGORY_ID),
    "billing": ("Billing", "TICKET_CATEGORY_ID", TICKET_CATEGORY_ID),
    "support": ("Technical Support", "TICKET_SUPPORT_CATEGORY_ID", TICKET_SUPPORT_CATEGORY_ID),
    "partnership": ("Partnership", "TICKET_PARTNERSHIP_CATEGORY_ID", TICKET_PARTNERSHIP_CATEGORY_ID),
    "recruitment": ("Recruitment", "TICKET_RECRUITMENT_CATEGORY_ID", TICKET_RECRUITMENT_CATEGORY_ID),
    "active": ("Active Clients", "TICKET_ACTIVE_CLIENTS_CATEGORY_ID", TICKET_ACTIVE_CLIENTS_CATEGORY_ID),
    "outdated": ("Outdated Clients", "TICKET_OUTDATED_CLIENTS_CATEGORY_ID", TICKET_OUTDATED_CLIENTS_CATEGORY_ID),
    "followup": ("Follow Up", "TICKET_FOLLOWUP_CATEGORY_ID", TICKET_FOLLOWUP_CATEGORY_ID),
    "free": ("Free Users", "TICKET_FREE_USERS_CATEGORY_ID", TICKET_FREE_USERS_CATEGORY_ID),
}
#: Ticket category key -> the variable that lists that department's staff roles.
TICKET_DEPARTMENT_ROLE_ENV: Dict[str, str] = {
    "tickets": "TICKET_DEFAULT_STAFF_ROLE_IDS",
    "billing": "TICKET_BILLING_STAFF_ROLE_IDS",
    "support": "TICKET_SUPPORT_STAFF_ROLE_IDS",
    "partnership": "TICKET_PARTNERSHIP_STAFF_ROLE_IDS",
    "recruitment": "TICKET_RECRUITMENT_STAFF_ROLE_IDS",
    "active": "TICKET_ACTIVE_CLIENTS_STAFF_ROLE_IDS",
    "outdated": "TICKET_OUTDATED_CLIENTS_STAFF_ROLE_IDS",
    "followup": "TICKET_FOLLOWUP_STAFF_ROLE_IDS",
    "free": "TICKET_FREE_USERS_STAFF_ROLE_IDS",
}
#: Roles that may manage every ticket, whatever its department (never removed on a move).
TICKET_CROSS_DEPARTMENT_ROLE_IDS: List[int] = _ids("TICKET_CROSS_DEPARTMENT_ROLE_IDS",
                                                   TICKET_CROSS_DEPARTMENT_ROLE_IDS)
#: Department staff role ids per category key (parsed once, at import).
TICKET_DEPARTMENT_ROLE_IDS: Dict[str, List[int]] = {
    key: _ids(var, globals().get(var, "")) for key, var in TICKET_DEPARTMENT_ROLE_ENV.items()
}
#: Every role used by any department (used to clean up access when a ticket moves).
ALL_DEPARTMENT_ROLE_IDS: List[int] = sorted({rid for ids in TICKET_DEPARTMENT_ROLE_IDS.values()
                                             for rid in ids})
TICKET_STAFF_ROLE_IDS: List[int] = _ids("TICKET_STAFF_ROLE_IDS", TICKET_STAFF_ROLE_IDS) or STAFF_ROLE_IDS
TICKET_LOG_CHANNEL_ID: Optional[int] = _one("TICKET_LOG_CHANNEL_ID", TICKET_LOG_CHANNEL_ID) or LOG_CHANNEL_ID
TICKET_TRANSCRIPT_CHANNEL_ID: Optional[int] = _one("TICKET_TRANSCRIPT_CHANNEL_ID",
                                                    TICKET_TRANSCRIPT_CHANNEL_ID)
TICKET_AUTO_CLOSE_HOURS: int = max(1, _number("TICKET_AUTO_CLOSE_HOURS", TICKET_AUTO_CLOSE_HOURS))
TICKET_CLOSED_DELETE_HOURS: int = max(1, _number("TICKET_CLOSED_DELETE_HOURS", TICKET_CLOSED_DELETE_HOURS))
TICKET_PREFIX: str = _text("TICKET_PREFIX", TICKET_PREFIX)
TICKET_CLOSED_PREFIX: str = _text("TICKET_CLOSED_PREFIX", TICKET_CLOSED_PREFIX)
TICKET_STALE_DAYS: int = _number("TICKET_STALE_DAYS", TICKET_STALE_DAYS)
TICKET_MAX_OPEN_PER_USER: int = _number("TICKET_MAX_OPEN_PER_USER", TICKET_MAX_OPEN_PER_USER)
TICKET_PANEL_TITLE: str = _text("TICKET_PANEL_TITLE", TICKET_PANEL_TITLE)
TICKET_PANEL_DESCRIPTION: str = _text("TICKET_PANEL_DESCRIPTION", TICKET_PANEL_DESCRIPTION)
TICKET_PANEL_BUTTON: str = _text("TICKET_PANEL_BUTTON", TICKET_PANEL_BUTTON)
_tdir = Path(_env("TICKET_TRANSCRIPT_DIR") or "data/transcripts")
TICKET_TRANSCRIPT_DIR: str = str(_tdir if _tdir.is_absolute() else BASE_DIR / _tdir)

# ---- per-guild ticket systems ---------------------------------------------
# Every Discord server can run its own ticket system: its own categories, staff
# roles, panel and log channels. The setup for each server lives in
# ``ticket_guilds.json`` next to this file (copy ``ticket_guilds.example.json``
# and fill in the ids). Servers that are not listed there cannot open or manage
# tickets, so a category or role id is never borrowed from another server.
#
# When the file does not exist, the flat ``TICKET_*`` values above are used for
# every server: that is the single-server behaviour this bot had before, so an
# existing installation keeps working without any change.
TICKET_GUILDS_FILE: Path = Path(_env("TICKET_GUILDS_FILE") or BASE_DIR / "ticket_guilds.json")
TICKET_CATEGORY_LABELS: Dict[str, str] = {key: entry[0] for key, entry in TICKET_CATEGORIES.items()}


def _as_ids(value) -> List[int]:
    """Ids from a JSON list, a single int, or a comma separated string."""
    if value in (None, "", 0):
        return []
    if isinstance(value, int):
        return [value] if value else []
    if isinstance(value, (list, tuple, set)):
        found = []
        for item in value:
            try:
                number = int(item)
            except (TypeError, ValueError):
                continue
            if number:
                found.append(number)
        return found
    return _ids("", value)


def _first_id(value) -> Optional[int]:
    found = _as_ids(value)
    return found[0] if found else None


@dataclass(frozen=True)
class TicketDashboardCategory:
    """One option of the new ticket dashboard's category picker."""

    key: str
    label: str
    description: str
    emoji: str
    department: str
    kind: str = "support"
    terms: str = ""


@dataclass(frozen=True)
class TicketDashboardLink:
    """One link button under the new ticket dashboard."""

    key: str
    label: str
    url: str
    emoji: str = ""


TICKET_DASHBOARD_HEADING = "Select a Ticket Category"
TICKET_DASHBOARD_HINT = "Choose the option that best fits your request."
#: Grey text inside the category select menu (defaults to the heading when unset).
TICKET_DASHBOARD_PLACEHOLDER = "Select a Ticket Category"
TICKET_DASHBOARD_BRAND = "HectorHosting"
TICKET_DASHBOARD_TAGLINE = "GAME Servers | VPS | WEB Hosting | BOT Hosting."
TICKET_DASHBOARD_BANNER = "assets/ticket_dashboard_banner.png"
#: Same text on every category's confirmation card (shown before the ticket is created).
TICKET_DASHBOARD_OFFERS = "No current offers right now. Check back later for new deals."
#: The hidden (ephemeral) text shown when a member clicks the FAQ button.
TICKET_DASHBOARD_FAQ = ("Need help? Pick a category and create a ticket. "
                        "Our team will reply inside your ticket channel.")
TICKET_DASHBOARD_CATEGORIES = (
    TicketDashboardCategory("host_purchase", "Host Purchase", "Buy new servers and hosting plans",
                            "", "billing", "purchase",
                            "• This ticket is for buying new servers and hosting plans.\n"
                            "• Staff will confirm the plan, price and payment details in the ticket."),
    TicketDashboardCategory("technical_support", "Technical Support",
                            "Server issues, errors & troubleshooting", "", "support", "support",
                            "• This ticket is for server issues, errors and troubleshooting.\n"
                            "• Add your server details so staff can check the problem faster."),
    TicketDashboardCategory("general_support", "General Support",
                            "General queries, account & assistance", "", "tickets", "support",
                            "• This ticket is for general questions, account help and assistance.\n"
                            "• Describe your request clearly so staff can help you."),
    TicketDashboardCategory("free_servers", "Free Servers",
                            "Claim, manage or request free servers", "", "free", "support",
                            "• This ticket is for free server claims, management and requests.\n"
                            "• Free servers follow the free plan limits and rules."),
)
TICKET_DASHBOARD_LINKS = (
    TicketDashboardLink("client_panel", "Client Panel", "", ""),
    TicketDashboardLink("free_panel", "Free Panel", "", ""),
    TicketDashboardLink("website", "Website", "", ""),
    TicketDashboardLink("status", "Status", "", ""),
    TicketDashboardLink("faq", "FAQ", "", ""),
)
_TICKET_KINDS = ("purchase", "enquiry", "support")


@dataclass(frozen=True)
class AutoReplyRule:
    """One keyword auto-reply: any keyword in a selected channel gets ``response``."""

    keywords: tuple
    response: str
    channel_ids: tuple = ()  # empty = the server's selected auto-responder channels


def _auto_responder_settings(raw) -> dict:
    """The ``auto_responder`` block of a server: selected channels and keyword rules."""
    raw = raw if isinstance(raw, dict) else {}
    channels = tuple(_as_ids(raw.get("channel_ids") or raw.get("channels")))
    try:
        cooldown = max(0, int(raw.get("cooldown_seconds", AUTO_RESPONDER_COOLDOWN_SECONDS)))
    except (TypeError, ValueError):
        cooldown = AUTO_RESPONDER_COOLDOWN_SECONDS
    items = []
    raw_rules = raw.get("rules")
    if isinstance(raw_rules, list):
        items = raw_rules
    elif isinstance(raw_rules, dict):
        for key, value in raw_rules.items():
            key = str(key).strip()
            if not key or key.startswith("_"):
                continue  # comment
            if isinstance(value, str):
                items.append({"keywords": [key], "response": value})
            elif isinstance(value, dict):
                item = dict(value)
                if "keywords" not in item and "keyword" not in item:
                    item["keywords"] = [key]
                items.append(item)
    rules: List[AutoReplyRule] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        raw_keywords = item.get("keywords", item.get("keyword", ()))
        if isinstance(raw_keywords, str):
            raw_keywords = [k.strip() for k in raw_keywords.replace(";", ",").split(",")]
        if not isinstance(raw_keywords, (list, tuple)):
            continue
        keywords = tuple(dict.fromkeys(str(k).strip() for k in raw_keywords if str(k).strip()))
        response = str(item.get("response") or item.get("message") or item.get("reply") or "").strip()
        if not keywords or not response:
            continue
        rules.append(AutoReplyRule(
            keywords=keywords,
            response=response[:2000],
            channel_ids=tuple(_as_ids(item.get("channel_ids") or item.get("channels"))),
        ))
    return {
        "auto_reply_channels": channels,
        "auto_reply_rules": tuple(rules),
        "auto_reply_cooldown": cooldown,
    }


def _keyword_matches(keyword: str, text: str) -> bool:
    """True when ``keyword`` appears in ``text`` as a whole word (case-insensitive)."""
    kw = str(keyword or "").strip().casefold()
    if not kw or not text:
        return False
    pattern = re.escape(kw)
    if kw[0].isalnum():
        pattern = r"(?<![a-z0-9])" + pattern
    if kw[-1].isalnum():
        pattern += r"(?![a-z0-9])"
    return re.search(pattern, text) is not None


def match_auto_reply(cfg: "GuildTickets", channel_id, content):
    """The (rule, keyword) that answers ``content`` in ``channel_id``, or None.

    Only the server's selected channels (or a rule's own channels) are answered.
    When several keywords match, the longest one wins, so "free panel" is picked
    over "panel". One message gets at most one reply.
    """
    text = str(content or "").casefold()
    if not text or not channel_id:
        return None
    try:
        channel_id = int(channel_id)
    except (TypeError, ValueError):
        return None
    best = None
    for rule in cfg.auto_reply_rules:
        channels = rule.channel_ids or cfg.auto_reply_channels
        if channel_id not in channels:
            continue
        for keyword in rule.keywords:
            if _keyword_matches(keyword, text) and (best is None or len(keyword) > len(best[1])):
                best = (rule, keyword)
    return best


def _dashboard_asset(value) -> str:
    """The dashboard banner: an http(s) image URL, a local image file, else the bundled one."""
    text = str(value or "").strip()
    if text.startswith(("http://", "https://")):
        return text
    for candidate in (text, TICKET_DASHBOARD_BANNER):
        if not candidate:
            continue
        path = Path(candidate)
        path = path if path.is_absolute() else BASE_DIR / path
        if path.exists():
            return str(path)
    return ""


def _dashboard_settings(raw) -> dict:
    """The ``dashboard`` block of a server: wording, categories and link buttons."""
    raw = raw if isinstance(raw, dict) else {}
    defaults = {c.key: c for c in TICKET_DASHBOARD_CATEGORIES}
    overrides = raw.get("categories")
    categories: List[TicketDashboardCategory] = []
    if isinstance(overrides, dict) and overrides:
        for key, value in overrides.items():
            key = str(key).strip().lower()[:40]
            if not key or key.startswith("_"):
                continue  # comment
            base = defaults.get(key)
            if isinstance(value, str):
                value = {"department": value}
            if not isinstance(value, dict):
                continue
            if base is None and not value.get("label"):
                continue  # a new option needs its own label
            department = str(value.get("department") or (base.department if base else "tickets"))
            kind = str(value.get("kind") or (base.kind if base else "support")).strip().lower()
            categories.append(TicketDashboardCategory(
                key=key,
                label=str(value.get("label") or (base.label if base else key.title()))[:80],
                description=str(value.get("description") or (base.description if base else ""))[:100],
                emoji=str(value.get("emoji") or (base.emoji if base else ""))[:64],
                department=department.strip().lower() or "tickets",
                kind=kind if kind in _TICKET_KINDS else "support",
                terms=str(value.get("terms") or (base.terms if base else ""))[:1500],
            ))
    if not categories:
        categories = list(TICKET_DASHBOARD_CATEGORIES)
    link_defaults = {link.key: link for link in TICKET_DASHBOARD_LINKS}
    raw_links = raw.get("links")
    links: List[TicketDashboardLink] = []
    if isinstance(raw_links, dict):
        for key, value in raw_links.items():
            key = str(key).strip().lower()[:40]
            if not key or key.startswith("_"):
                continue
            base = link_defaults.get(key) or TicketDashboardLink(key, key.replace("_", " ").title(), "")
            if isinstance(value, str):
                value = {"url": value}
            if not isinstance(value, dict):
                continue
            url = str(value.get("url") or "").strip()
            links.append(TicketDashboardLink(
                key=key,
                label=str(value.get("label") or base.label)[:80],
                url=url if url.startswith(("http://", "https://")) else "",
                emoji=str(value.get("emoji") if value.get("emoji") is not None else base.emoji)[:64],
            ))
    else:
        links = list(TICKET_DASHBOARD_LINKS)
    return {
        "dashboard_channel_id": _first_id(raw.get("channel_id")),
        "dashboard_banner": _dashboard_asset(raw.get("banner")),
        "dashboard_brand": str(raw.get("brand") or TICKET_DASHBOARD_BRAND)[:80],
        "dashboard_tagline": str(raw.get("tagline") or TICKET_DASHBOARD_TAGLINE)[:100],
        "dashboard_heading": str(raw.get("heading") or TICKET_DASHBOARD_HEADING)[:120],
        "dashboard_hint": str(raw.get("hint") or TICKET_DASHBOARD_HINT)[:200],
        "dashboard_placeholder": str(raw.get("placeholder") or raw.get("select_placeholder")
                                    or raw.get("heading") or TICKET_DASHBOARD_PLACEHOLDER)[:150],
        "dashboard_categories": tuple(categories[:25]),
        "dashboard_links": tuple(links[:5]),
        "dashboard_offers": str(raw.get("offers") or TICKET_DASHBOARD_OFFERS)[:1500],
        "dashboard_faq": str(raw.get("faq") or TICKET_DASHBOARD_FAQ)[:2000],
    }


@dataclass(frozen=True)
class GuildTickets:
    """One server's ticket setup (categories, staff roles and channels).

    Everything a ticket workflow needs is read from here for the guild the
    interaction happened in, so two servers can use totally different
    categories, roles and prefixes without touching each other.
    """

    guild_id: Optional[int]
    name: str
    categories: Dict[str, int]           # category key -> Discord category id
    department_roles: Dict[str, List[int]]
    staff_role_ids: tuple = ()
    cross_department_role_ids: tuple = ()
    log_channel_id: Optional[int] = None
    transcript_channel_id: Optional[int] = None
    closed_category_id: Optional[int] = None
    panel_channel_id: Optional[int] = None
    panel_title: str = TICKET_PANEL_TITLE
    panel_description: str = TICKET_PANEL_DESCRIPTION
    panel_button: str = TICKET_PANEL_BUTTON
    # New ticket dashboard (the banner panel with the category picker).
    dashboard_channel_id: Optional[int] = None
    dashboard_banner: str = ""
    dashboard_brand: str = TICKET_DASHBOARD_BRAND
    dashboard_tagline: str = TICKET_DASHBOARD_TAGLINE
    dashboard_heading: str = TICKET_DASHBOARD_HEADING
    dashboard_hint: str = TICKET_DASHBOARD_HINT
    dashboard_placeholder: str = TICKET_DASHBOARD_PLACEHOLDER
    dashboard_categories: tuple = TICKET_DASHBOARD_CATEGORIES
    dashboard_links: tuple = TICKET_DASHBOARD_LINKS
    dashboard_offers: str = TICKET_DASHBOARD_OFFERS
    dashboard_faq: str = TICKET_DASHBOARD_FAQ
    # Keyword auto-responder (only in the selected channels).
    auto_reply_channels: tuple = ()
    auto_reply_rules: tuple = ()
    auto_reply_cooldown: int = AUTO_RESPONDER_COOLDOWN_SECONDS
    prefix: str = "ticket"
    closed_prefix: str = "closed"
    stale_days: int = 3
    max_open_per_user: int = 3
    auto_close_hours: int = 24
    closed_delete_hours: int = 12
    source: str = "config.py"

    @property
    def configured(self) -> bool:
        """True when this server has at least one ticket category."""
        return bool(self.categories)

    @property
    def all_department_role_ids(self) -> List[int]:
        return sorted({rid for ids in self.department_roles.values() for rid in ids})

    def category_id(self, key) -> Optional[int]:
        return self.categories.get(str(key or "").strip().lower())

    def category_key(self, category_id) -> Optional[str]:
        """Key of this server's category for a Discord category id (None when not ours)."""
        if not category_id:
            return None
        for key, cid in self.categories.items():
            if int(cid) == int(category_id):
                return key
        return None

    def label(self, key) -> str:
        return TICKET_CATEGORY_LABELS.get(str(key or "").strip().lower(), "Support")

    def roles(self, key) -> List[int]:
        return list(self.department_roles.get(str(key or "").strip().lower(), ()))

    def dashboard_category(self, key) -> Optional[TicketDashboardCategory]:
        """The new dashboard's option for ``key`` (chosen in its category menu)."""
        key = str(key or "").strip().lower()
        for category in self.dashboard_categories:
            if category.key == key:
                return category
        return None

    def category_hint(self, key) -> str:
        """Where this server configures a category, for error messages."""
        key = str(key or "").strip().lower()
        if self.source == "ticket_guilds.json":
            return f'`categories.{key}` in `ticket_guilds.json` (server `{self.guild_id}`)'
        entry = TICKET_CATEGORIES.get(key)
        return f"`{entry[1]}` in config.py" if entry else "`ticket_guilds.json`"

    def roles_hint(self, key) -> str:
        key = str(key or "").strip().lower()
        if self.source == "ticket_guilds.json":
            return f'`department_roles.{key}` in `ticket_guilds.json` (server `{self.guild_id}`)'
        return f"`{TICKET_DEPARTMENT_ROLE_ENV.get(key, 'TICKET_STAFF_ROLE_IDS')}` in config.py"

    def can_manage(self, member, department: Optional[str] = None) -> bool:
        """Department-scoped staff check for THIS server only."""
        if member is None:
            return False
        permissions = getattr(member, "guild_permissions", None)
        if permissions is not None and (permissions.administrator or permissions.manage_channels):
            return True
        role_ids = {role.id for role in getattr(member, "roles", ()) or ()}
        if role_ids & set(self.staff_role_ids):
            return True
        if role_ids & set(self.cross_department_role_ids):
            return True
        if department:
            return bool(role_ids & set(self.roles(department)))
        # A ticket outside every configured department: any of this server's
        # department staff may help.
        return bool(role_ids & set(self.all_department_role_ids))

    def is_ticket_staff(self, member) -> bool:
        return self.can_manage(member)


def _flat_tickets(guild_id: Optional[int]) -> GuildTickets:
    """The single-server setup from the flat ``TICKET_*`` values above.

    Built fresh on every call so a reloaded or edited setting is picked up (and
    so tests can patch the module globals).
    """
    return GuildTickets(
        guild_id=guild_id,
        name="config.py (single server)",
        categories={key: cid for key, (_label, _var, cid) in TICKET_CATEGORIES.items() if cid},
        department_roles={key: list(ids) for key, ids in TICKET_DEPARTMENT_ROLE_IDS.items() if ids},
        staff_role_ids=tuple(sorted(set(TICKET_STAFF_ROLE_IDS) | set(STAFF_ROLE_IDS))),
        cross_department_role_ids=tuple(TICKET_CROSS_DEPARTMENT_ROLE_IDS),
        log_channel_id=TICKET_LOG_CHANNEL_ID,
        transcript_channel_id=TICKET_TRANSCRIPT_CHANNEL_ID,
        closed_category_id=TICKET_CLOSED_CATEGORY_ID,
        panel_title=TICKET_PANEL_TITLE,
        panel_description=TICKET_PANEL_DESCRIPTION,
        panel_button=TICKET_PANEL_BUTTON,
        **_dashboard_settings({}),
        prefix=TICKET_PREFIX,
        closed_prefix=TICKET_CLOSED_PREFIX,
        stale_days=TICKET_STALE_DAYS,
        max_open_per_user=TICKET_MAX_OPEN_PER_USER,
        auto_close_hours=TICKET_AUTO_CLOSE_HOURS,
        closed_delete_hours=TICKET_CLOSED_DELETE_HOURS,
        **_auto_responder_settings({
            "channel_ids": _ids("AUTO_RESPONDER_CHANNEL_IDS", AUTO_RESPONDER_CHANNEL_IDS),
            "cooldown_seconds": _number("AUTO_RESPONDER_COOLDOWN_SECONDS", AUTO_RESPONDER_COOLDOWN_SECONDS),
            "rules": AUTO_RESPONDER_RULES,
        }),
        source="config.py",
    )


def _parse_guild_tickets(guild_id: int, raw: dict) -> GuildTickets:
    if not isinstance(raw, dict):
        raise RuntimeError(f"ticket_guilds.json: the entry for server {guild_id} must be an object.")
    categories: Dict[str, int] = {}
    for key, value in (raw.get("categories") or {}).items():
        key = str(key).strip().lower()
        if key not in TICKET_CATEGORIES:
            continue  # unknown department: ignored, /ticket setup lists the valid keys
        cid = _first_id(value)
        if cid:
            categories[key] = cid
    department_roles: Dict[str, List[int]] = {}
    for key, value in (raw.get("department_roles") or {}).items():
        key = str(key).strip().lower()
        if key in TICKET_CATEGORIES:
            ids = _as_ids(value)
            if ids:
                department_roles[key] = ids
    try:
        stale_days = int(raw.get("stale_days", TICKET_STALE_DAYS))
        max_open = int(raw.get("max_open_per_user", TICKET_MAX_OPEN_PER_USER))
        auto_close_hours = int(raw.get("auto_close_hours", TICKET_AUTO_CLOSE_HOURS))
        closed_delete_hours = int(raw.get("closed_delete_hours", TICKET_CLOSED_DELETE_HOURS))
    except (TypeError, ValueError):
        raise RuntimeError(f"ticket_guilds.json: stale_days, max_open_per_user, auto_close_hours and "
                           f"closed_delete_hours must be numbers (server {guild_id}).")
    return GuildTickets(
        guild_id=guild_id,
        name=str(raw.get("name") or f"server {guild_id}")[:80],
        categories=categories,
        department_roles=department_roles,
        staff_role_ids=tuple(_as_ids(raw.get("staff_role_ids"))),
        cross_department_role_ids=tuple(_as_ids(raw.get("cross_department_role_ids"))),
        log_channel_id=_first_id(raw.get("log_channel_id")),
        transcript_channel_id=_first_id(raw.get("transcript_channel_id")),
        closed_category_id=_first_id(raw.get("closed_category_id")),
        panel_channel_id=_first_id(raw.get("panel_channel_id")),
        panel_title=str(raw.get("panel_title") or TICKET_PANEL_TITLE)[:256],
        panel_description=str(raw.get("panel_description") or TICKET_PANEL_DESCRIPTION)[:3500],
        panel_button=str(raw.get("panel_button") or TICKET_PANEL_BUTTON)[:80],
        **_dashboard_settings(raw.get("dashboard")),
        prefix=str(raw.get("prefix") or TICKET_PREFIX)[:20],
        closed_prefix=str(raw.get("closed_prefix") or TICKET_CLOSED_PREFIX)[:20],
        stale_days=max(stale_days, 1),
        max_open_per_user=max(max_open, 0),
        auto_close_hours=max(auto_close_hours, 1),
        closed_delete_hours=max(closed_delete_hours, 1),
        **_auto_responder_settings(raw.get("auto_responder")),
        source="ticket_guilds.json",
    )


def _load_ticket_guilds(path: Path) -> Dict[int, GuildTickets]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"{path.name} could not be read ({exc}). Fix the JSON or remove the file.")
    if not isinstance(raw, dict):
        raise RuntimeError(f"{path.name} must be a JSON object keyed by Discord server id.")
    guilds: Dict[int, GuildTickets] = {}
    for key, value in raw.items():
        if str(key).startswith("_") or str(key).startswith("//"):
            continue  # comments
        try:
            guild_id = int(key)
        except (TypeError, ValueError):
            raise RuntimeError(f"{path.name}: {key!r} is not a Discord server id.")
        guilds[guild_id] = _parse_guild_tickets(guild_id, value)
    return guilds


#: Server id -> its ticket setup (empty when ``ticket_guilds.json`` is absent).
TICKET_GUILDS: Dict[int, GuildTickets] = _load_ticket_guilds(TICKET_GUILDS_FILE)


def _ticket_guilds_mtime() -> float:
    try:
        return TICKET_GUILDS_FILE.stat().st_mtime
    except OSError:
        return 0.0


_TICKET_GUILDS_MTIME: float = _ticket_guilds_mtime()


def reload_ticket_guilds(force: bool = False) -> Dict[int, GuildTickets]:
    """Re-read ``ticket_guilds.json`` when it changed on disk (used by /ticketpanel refresh).

    The loaded dict is updated in place so every module that holds a reference sees the new
    wording, categories, terms, offers and FAQ text without a bot restart.
    """
    global _TICKET_GUILDS_MTIME
    mtime = _ticket_guilds_mtime()
    if not force and mtime == _TICKET_GUILDS_MTIME:
        return TICKET_GUILDS
    fresh = _load_ticket_guilds(TICKET_GUILDS_FILE)
    TICKET_GUILDS.clear()
    TICKET_GUILDS.update(fresh)
    _TICKET_GUILDS_MTIME = mtime
    return TICKET_GUILDS


def tickets_for(guild) -> GuildTickets:
    """Ticket configuration for a server (a Guild, a guild id, or None).

    With ``ticket_guilds.json`` present only the servers listed there are
    configured; any other server gets an empty setup so nothing leaks across
    servers. Without the file the flat ``TICKET_*`` values apply everywhere.
    """
    guild_id = getattr(guild, "id", guild)
    try:
        guild_id = int(guild_id) if guild_id else None
    except (TypeError, ValueError):
        guild_id = None
    if guild_id and guild_id in TICKET_GUILDS:
        return TICKET_GUILDS[guild_id]
    if TICKET_GUILDS:
        return GuildTickets(guild_id=guild_id, name=f"unconfigured server {guild_id or '?'}",
                            categories={}, department_roles={}, staff_role_ids=(),
                            cross_department_role_ids=(), source="ticket_guilds.json")
    return _flat_tickets(guild_id)


def ticket_guild_ids() -> List[int]:
    """Servers that have a ticket setup of their own."""
    return sorted(TICKET_GUILDS)

# ---- sales pipeline -------------------------------------------------------
SALES_CHANNEL_ID: Optional[int] = _one("SALES_CHANNEL_ID", SALES_CHANNEL_ID) or TICKET_LOG_CHANNEL_ID or LOG_CHANNEL_ID
FOLLOWUP_CHECK_MINUTES: int = _number("FOLLOWUP_CHECK_MINUTES", FOLLOWUP_CHECK_MINUTES)
SALES_LOOKAHEAD_DAYS: int = _number("SALES_LOOKAHEAD_DAYS", SALES_LOOKAHEAD_DAYS)

# ---- invoice PDFs ---------------------------------------------------------
BUSINESS_NAME: str = _text("BUSINESS_NAME", BUSINESS_NAME)
BUSINESS_TAGLINE: str = _text("BUSINESS_TAGLINE", BUSINESS_TAGLINE)
BUSINESS_ADDRESS: str = _text("BUSINESS_ADDRESS", BUSINESS_ADDRESS)
BUSINESS_EMAIL: str = _text("BUSINESS_EMAIL", BUSINESS_EMAIL)
BUSINESS_PHONE: str = _text("BUSINESS_PHONE", BUSINESS_PHONE)
BUSINESS_TAX_ID: str = _text("BUSINESS_TAX_ID", BUSINESS_TAX_ID)
TERMS: str = _text("TERMS", TERMS)
PAYMENT_INSTRUCTIONS: str = _text("PAYMENT_INSTRUCTIONS", PAYMENT_INSTRUCTIONS)
REFUND_POLICY: str = _text("REFUND_POLICY", REFUND_POLICY)
FOOTER_SERVICES: str = _text("FOOTER_SERVICES", FOOTER_SERVICES)
BRAND_COLOR: str = _text("BRAND_COLOR", BRAND_COLOR)
INVOICE_PREFIX: str = _text("INVOICE_PREFIX", INVOICE_PREFIX)
SIGNATURE_PATH: str = _path(_env("SIGNATURE_PATH"), "assets/signature.png", "signature.png")
LOGO_PATH: str = _path(_env("LOGO_PATH"), "assets/logo.png", "logo.png")

# ---- companies ------------------------------------------------------------
@dataclass(frozen=True)
class Company:
    """One of the configured companies: a stable key, a display name and its channels."""

    key: str
    name: str
    statement_channel_id: Optional[int] = None
    invoice_channel_id: Optional[int] = None

    @property
    def statement_env(self) -> str:
        return f"COMPANY_{self.key.upper()}_STATEMENT_CHANNEL_ID"

    @property
    def invoice_env(self) -> str:
        return f"COMPANY_{self.key.upper()}_INVOICE_CHANNEL_ID"

    def channel_id(self, kind: str = "statement") -> Optional[int]:
        """Statement channel, or the invoice channel (which falls back to the statement channel)."""
        if kind == "invoice":
            return self.invoice_channel_id or self.statement_channel_id
        return self.statement_channel_id


COMPANIES: Dict[str, Company] = {
    key: Company(
        key=key,
        name=_text(f"COMPANY_{key.upper()}_NAME", cfg.get("name", key)),
        statement_channel_id=_one(f"COMPANY_{key.upper()}_STATEMENT_CHANNEL_ID",
                                  cfg.get("statement_channel_id", 0)),
        invoice_channel_id=_one(f"COMPANY_{key.upper()}_INVOICE_CHANNEL_ID",
                                cfg.get("invoice_channel_id", 0)),
    )
    for key, cfg in COMPANY_CONFIG.items()
}


def get_company(value) -> Optional[Company]:
    """Company by key (``hectorhost``) or display name (``HectorHost``); None if unknown/empty."""
    if not value:
        return None
    text = str(value).strip()
    if text.lower() in COMPANIES:
        return COMPANIES[text.lower()]
    for company in COMPANIES.values():
        if company.name.casefold() == text.casefold():
            return company
    return None


def company_name(value) -> str:
    """Display name for a stored company key (``—`` when unset, so old rows stay readable)."""
    company = get_company(value)
    if company:
        return company.name
    return str(value).strip() if value else "—"


# ---- ticket departments ---------------------------------------------------
def department_roles(key, guild=None) -> List[int]:
    """Staff role ids for a ticket category key in a server (empty when unset)."""
    return tickets_for(guild).roles(key)


def department_role_env(key) -> str:
    """The variable that configures a ticket category's staff roles."""
    return TICKET_DEPARTMENT_ROLE_ENV.get(str(key or "").strip().lower(), "TICKET_STAFF_ROLE_IDS")


def department_label(key) -> str:
    """Display label of a ticket category key (``Support`` when it is unknown)."""
    return TICKET_CATEGORY_LABELS.get(str(key or "").strip().lower(), "Support")


def category_key(category_id, guild=None) -> Optional[str]:
    """Key of a server's ticket category for a Discord category id (None when not ours)."""
    return tickets_for(guild).category_key(category_id)

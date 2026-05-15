import os
import functools
from telegram import Update
from telegram.ext import ContextTypes


def _allowed_ids() -> set[int]:
    raw = os.environ.get("ALLOWED_USER_IDS", "")
    ids = set()
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


def require_auth(handler):
    @functools.wraps(handler)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user = update.effective_user
        if user is None or user.id not in _allowed_ids():
            return
        return await handler(update, context, *args, **kwargs)
    return wrapper


_STATUS_ICON = {
    "online": "🟢",
    "offline": "🔴",
    "starting": "🟡",
    "stopping": "🟡",
    "loading": "🟡",
    "preparing": "🟡",
    "saving": "🟡",
}


def format_status(d: dict) -> str:
    status = d.get("status", "unknown")
    icon = _STATUS_ICON.get(status, "⚪")
    address = d.get("address", "—")
    players = d.get("players", [])
    count = d.get("player_count", 0)

    lines = [
        f"{icon} *{status.capitalize()}*",
        f"📡 `{address}`",
        f"👥 Players: {count}",
    ]
    if players:
        lines.append("• " + "\n• ".join(players))
    return "\n".join(lines)


def format_player_list(players: list[str]) -> str:
    if not players:
        return "No players are currently online."
    return "Online players:\n• " + "\n• ".join(players)

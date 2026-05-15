import asyncio
import re
from telegram import Update
from telegram.ext import CommandHandler, ContextTypes

from .aternos_client import AternosClient, AternosError
from .utils import require_auth, format_status, format_player_list

_PLAYER_RE = re.compile(r'^[a-zA-Z0-9_]{1,16}$')

_WELCOME = (
    "*Aternos Server Bot*\n\n"
    "Available commands:\n"
    "/servers — list all servers\n"
    "/status — current server status\n"
    "/startserver — start the server\n"
    "/stopserver — stop the server\n"
    "/players — show online players\n"
    "/op `<player>` — give OP\n"
    "/deop `<player>` — remove OP\n"
    "/ban `<player>` — ban player\n"
    "/unban `<player>` — unban player\n"
    "/kick `<player>` — kick player"
)


def _executor(loop: asyncio.AbstractEventLoop):
    async def run(func, *args, **kwargs):
        return await loop.run_in_executor(None, lambda: func(*args, **kwargs))
    return run


def build_handlers(client: AternosClient) -> list[CommandHandler]:
    loop = asyncio.get_event_loop()
    run = _executor(loop)

    @require_auth
    async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(_WELCOME, parse_mode="Markdown")

    @require_auth
    async def cmd_servers(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            servers = await run(client.list_servers)
        except AternosError as e:
            await update.message.reply_text(f"Error: {e}")
            return
        if not servers:
            await update.message.reply_text("No servers found on your account.")
            return
        lines = [f"• `{s['name']}` — {s['status']}" for s in servers]
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    @require_auth
    async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            data = await run(client.get_status)
        except AternosError as e:
            await update.message.reply_text(f"Error: {e}")
            return
        await update.message.reply_text(format_status(data), parse_mode="Markdown")

    @require_auth
    async def cmd_startserver(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Starting server... This may take a few minutes.")
        try:
            await run(client.start_server)
        except AternosError as e:
            await update.message.reply_text(f"Error: {e}")
            return
        await update.message.reply_text("Start command sent.")

    @require_auth
    async def cmd_stopserver(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Stopping server...")
        try:
            await run(client.stop_server)
        except AternosError as e:
            await update.message.reply_text(f"Error: {e}")
            return
        await update.message.reply_text("Stop command sent.")

    @require_auth
    async def cmd_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            players = await run(client.get_players)
        except AternosError as e:
            await update.message.reply_text(f"Error: {e}")
            return
        await update.message.reply_text(format_player_list(players))

    async def _player_command(update: Update, context: ContextTypes.DEFAULT_TYPE, mc_cmd: str, label: str):
        if not context.args:
            await update.message.reply_text(f"Usage: /{mc_cmd.split()[0]} <player>")
            return
        player = context.args[0]
        if not _PLAYER_RE.match(player):
            await update.message.reply_text("Invalid player name.")
            return
        try:
            await run(client.send_command, f"{mc_cmd} {player}")
        except AternosError as e:
            await update.message.reply_text(f"Error: {e}")
            return
        await update.message.reply_text(f"{label} {player}.")

    @require_auth
    async def cmd_op(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await _player_command(update, context, "op", "Gave OP to")

    @require_auth
    async def cmd_deop(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await _player_command(update, context, "deop", "Removed OP from")

    @require_auth
    async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await _player_command(update, context, "ban", "Banned")

    @require_auth
    async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await _player_command(update, context, "pardon", "Unbanned")

    @require_auth
    async def cmd_kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await _player_command(update, context, "kick", "Kicked")

    return [
        CommandHandler("start", cmd_start),
        CommandHandler("servers", cmd_servers),
        CommandHandler("status", cmd_status),
        CommandHandler("startserver", cmd_startserver),
        CommandHandler("stopserver", cmd_stopserver),
        CommandHandler("players", cmd_players),
        CommandHandler("op", cmd_op),
        CommandHandler("deop", cmd_deop),
        CommandHandler("ban", cmd_ban),
        CommandHandler("unban", cmd_unban),
        CommandHandler("kick", cmd_kick),
    ]

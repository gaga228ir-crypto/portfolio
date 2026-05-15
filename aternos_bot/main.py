import os
from dotenv import load_dotenv

load_dotenv()

from telegram.ext import Application
from .aternos_client import AternosClient, AternosError
from .bot import build_handlers


def main():
    username = os.environ["ATERNOS_USERNAME"]
    password = os.environ["ATERNOS_PASSWORD"]
    server_name = os.environ.get("ATERNOS_SERVER") or None
    bot_token = os.environ["TELEGRAM_BOT_TOKEN"]

    print("Logging in to Aternos...")
    try:
        client = AternosClient(username, password, server_name)
    except AternosError as e:
        print(f"Failed to connect to Aternos: {e}")
        raise SystemExit(1)
    print("Logged in. Starting bot...")

    app = Application.builder().token(bot_token).build()
    for handler in build_handlers(client):
        app.add_handler(handler)

    print("Bot is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()

import asyncio
import json
import logging
import os
from aiohttp import web
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import requests

load_dotenv()

BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
CHAT_ID = int(os.environ.get('TELEGRAM_CHAT_ID', '0'))
NODE_URL = os.environ.get('NODE_URL', 'http://localhost:8080')
HOST = os.environ.get('BOT_HOST', '0.0.0.0')
PORT = int(os.environ.get('BOT_PORT', '8090'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tg-bot")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Memecoin trader bot ready. Use /afk_on to enable, /afk_off to disable, /status to check.")

async def afk_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        requests.post(f"{NODE_URL}/afk/start", timeout=5)
        await update.message.reply_text("AFK mode enabled.")
    except Exception as e:
        await update.message.reply_text(f"Failed to enable AFK: {e}")

async def afk_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        requests.post(f"{NODE_URL}/afk/stop", timeout=5)
        await update.message.reply_text("AFK mode disabled.")
    except Exception as e:
        await update.message.reply_text(f"Failed to disable AFK: {e}")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        r = requests.get(f"{NODE_URL}/status", timeout=5)
        data = r.json()
        await update.message.reply_text(json.dumps(data, indent=2))
    except Exception as e:
        await update.message.reply_text(f"Failed to fetch status: {e}")

async def aiohttp_notify(request: web.Request):
    try:
        payload = await request.json()
        text = payload.get('text', '')
        if not text:
            return web.json_response({"ok": False, "error": "missing text"}, status=400)
        if CHAT_ID == 0:
            return web.json_response({"ok": False, "error": "CHAT_ID not set"}, status=500)
        # send via bot API
        application: Application = request.app['bot_app']
        await application.bot.send_message(chat_id=CHAT_ID, text=text)
        return web.json_response({"ok": True})
    except Exception as e:
        logger.exception("notify error")
        return web.json_response({"ok": False, "error": str(e)}, status=500)

async def init_app() -> web.Application:
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("afk_on", afk_on))
    application.add_handler(CommandHandler("afk_off", afk_off))
    application.add_handler(CommandHandler("status", status))

    # aiohttp app for /notify endpoint
    web_app = web.Application()
    web_app['bot_app'] = application
    web_app.add_routes([web.post('/notify', aiohttp_notify)])

    # Start bot polling in background
    asyncio.create_task(application.initialize())
    asyncio.create_task(application.start())
    asyncio.create_task(application.updater.start_polling())

    return web_app

if __name__ == '__main__':
    if not BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN not set")
    if CHAT_ID == 0:
        print("Warning: TELEGRAM_CHAT_ID not set; notifications will fail.")

    loop = asyncio.get_event_loop()
    app = loop.run_until_complete(init_app())
    web.run_app(app, host=HOST, port=PORT)
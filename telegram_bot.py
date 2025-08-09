import os
import json
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from telegram import Bot

EVENT_DIR = Path(os.getenv("EVENT_DIR", "events"))
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

if TELEGRAM_TOKEN is None or CHAT_ID is None:
    raise RuntimeError("TELEGRAM_TOKEN and TELEGRAM_CHAT_ID environment variables are required.")

bot = Bot(token=TELEGRAM_TOKEN)


def send_message(text: str):
    try:
        bot.send_message(chat_id=CHAT_ID, text=text)
    except Exception as e:
        print("Telegram send error", e)


class EventHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        if not event.src_path.endswith(".json"):
            return
        try:
            with open(event.src_path, "r") as f:
                data = json.load(f)
            self.process_event(data)
        except Exception as e:
            print("Event read error", e)

    def process_event(self, event):
        etype = event.get("type")
        if etype in ["PURCHASED", "SOLD", "SELL_SIGNAL", "BUY_SIGNAL", "BUY_SIGNAL_VOLUME"]:
            msg = f"Event: {etype}\nDetails: {json.dumps(event, indent=2)[:1000]}"
            send_message(msg)


def main():
    EVENT_DIR.mkdir(parents=True, exist_ok=True)
    send_message("🤖 Telegram bot started and listening for trade events.")
    event_handler = EventHandler()
    observer = Observer()
    observer.schedule(event_handler, str(EVENT_DIR), recursive=False)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()
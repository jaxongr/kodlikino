import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
WEB_PORT = int(os.getenv("WEB_PORT", "8080"))
WEB_SECRET_KEY = os.getenv("WEB_SECRET_KEY", "kodli-kino-secret-2024")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "0"))
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/your_channel")

DB_PATH = "database/kodli_kino.db"

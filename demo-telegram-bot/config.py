"""Bot configuration."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATABASE_PATH = Path("data/bot.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"

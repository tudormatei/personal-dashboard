import os
from pathlib import Path
from zoneinfo import ZoneInfo


DB_PATH = Path(__file__).parent.parent / "db" / "db.sqlite3"
TIMEZONE = ZoneInfo(os.getenv("TZ") or "Europe/Amsterdam")

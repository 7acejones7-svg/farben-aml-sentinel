from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SETTINGS = json.loads((BASE_DIR / "config" / "settings.json").read_text(encoding="utf-8"))
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = BASE_DIR / SETTINGS["database"]
STATIC_DIR = BASE_DIR / "static"
LOCALES_DIR = BASE_DIR / "app" / "i18n" / "locales"
REFERENCE_TIME = SETTINGS["reference_time"]
SEED = int(SETTINGS["seed"])

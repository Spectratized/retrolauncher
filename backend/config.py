import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ART_DIR = DATA_DIR / "artwork"
WEB_DIR = BASE_DIR / "web"

GAMES_FILE = DATA_DIR / "games.json"
FOLDERS_FILE = DATA_DIR / "folders.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
EMULATORS_FILE = DATA_DIR / "emulators.json"

for d in [DATA_DIR, ART_DIR, WEB_DIR]:
    d.mkdir(parents=True, exist_ok=True)

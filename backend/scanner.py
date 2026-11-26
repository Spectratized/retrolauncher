import os
import re
from pathlib import Path
from typing import List, Dict, Any
from backend.database import get_folders, get_emulators, upsert_game
from backend.art_fetcher import resolve_game_artwork
from backend.n64_art import download_and_prepare_n64_art

def clean_game_title(filename: str) -> str:
    """Clean ROM or file names like 'Mario Party 2 (USA).z64' -> 'Mario Party 2'."""
    stem = Path(filename).stem
    # Handle patterns like 007 - GoldenEye
    if stem.startswith("007 - "):
        stem = "GoldenEye 007"
    # Remove tags like (USA), (U), [!], (v1.1), (Rev A), etc.
    stem = re.sub(r'[\(\[][^\)\]]*[\)\]]', '', stem)
    # Remove underscores, extra dashes
    stem = stem.replace('_', ' ').replace('-', ' ')
    # Clean whitespace
    return ' '.join(stem.split()).strip()

def scan_all_folders() -> List[Dict[str, Any]]:
    folders = get_folders()
    emulators = {e["id"]: e for e in get_emulators()}
    new_games = []

    for folder_cfg in folders:
        folder_path = folder_cfg.get("path")
        if not folder_path or not os.path.exists(folder_path):
            continue

        folder_type = folder_cfg.get("type", "pc")
        extensions = [ext.lower() for ext in folder_cfg.get("extensions", [".exe"])]
        emulator_id = folder_cfg.get("emulator_id")
        emu_info = emulators.get(emulator_id, {})
        platform = emu_info.get("platform", "PC" if folder_type == "pc" else "Emulator")
        category = "pc" if folder_type == "pc" else "emulator"

        recursive = folder_cfg.get("recursive", True)
        walker = os.walk(folder_path) if recursive else [(folder_path, [], os.listdir(folder_path))]

        for root, _, files in walker:
            for file in files:
                ext = Path(file).suffix.lower()
                if ext in extensions:
                    full_path = str(Path(root) / file)
                    raw_title = clean_game_title(file)
                    game_id = re.sub(r'[^\w\-]', '_', raw_title.lower())

                    # Skip standard uninstallers or helper tools if scanning PC folders
                    if folder_type == "pc" and any(skip in raw_title.lower() for skip in ["unins", "setup", "crash", "helper", "patcher"]):
                        continue

                    # If N64 ROM, use high-speed Libretro boxart matcher
                    if "n64" in platform.lower() or ext in [".z64", ".n64", ".v64"]:
                        art = download_and_prepare_n64_art(file, game_id)
                    else:
                        art = resolve_game_artwork(raw_title, platform, local_folder=root)

                    game = {
                        "id": game_id,
                        "title": raw_title,
                        "platform": platform,
                        "category": category,
                        "path": full_path,
                        "emulator_id": emulator_id,
                        "args": "",
                        "cover": art["cover"],
                        "hero": art["hero"],
                        "logo": art.get("logo", ""),
                        "description": f"Classic {raw_title} on {platform}.",
                        "developer": "Nintendo / Rare / Midway / Konami",
                        "release_year": "N64 Era",
                        "favorite": False,
                        "last_played": None,
                        "play_count": 0
                    }
                    upsert_game(game)
                    new_games.append(game)

    return new_games

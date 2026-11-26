import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from backend.config import GAMES_FILE, FOLDERS_FILE, SETTINGS_FILE, EMULATORS_FILE

def load_json(path, default):
    if not os.path.exists(path):
        save_json(path, default)
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {path}: {e}")
        return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving {path}: {e}")
        return False

# Database API
def get_games() -> List[Dict[str, Any]]:
    return load_json(GAMES_FILE, [])

def save_games(games: List[Dict[str, Any]]) -> bool:
    return save_json(GAMES_FILE, games)

def get_game(game_id: str) -> Optional[Dict[str, Any]]:
    games = get_games()
    for g in games:
        if g.get("id") == game_id:
            return g
    return None

def upsert_game(game_data: Dict[str, Any]) -> Dict[str, Any]:
    games = get_games()
    existing_idx = next((i for i, g in enumerate(games) if g.get("id") == game_data.get("id")), None)
    if existing_idx is not None:
        games[existing_idx].update(game_data)
    else:
        games.append(game_data)
    save_games(games)
    return game_data

def delete_game(game_id: str) -> bool:
    games = get_games()
    new_games = [g for g in games if g.get("id") != game_id]
    if len(new_games) != len(games):
        save_games(new_games)
        return True
    return False

def record_game_launch(game_id: str):
    games = get_games()
    for g in games:
        if g.get("id") == game_id:
            g["last_played"] = datetime.now().isoformat()
            g["play_count"] = g.get("play_count", 0) + 1
            break
    save_games(games)

def get_folders() -> List[Dict[str, Any]]:
    return load_json(FOLDERS_FILE, [
        {
            "id": "sample-pc-folder",
            "name": "PC Games",
            "path": r"C:\Games",
            "type": "pc",
            "extensions": [".exe", ".lnk"],
            "emulator_id": None,
            "recursive": True
        },
        {
            "id": "sample-n64-folder",
            "name": "N64 Roms",
            "path": r"C:\Emulators\ROMs\N64",
            "type": "roms",
            "extensions": [".z64", ".n64", ".v64"],
            "emulator_id": "project64",
            "recursive": True
        }
    ])

def save_folders(folders: List[Dict[str, Any]]) -> bool:
    return save_json(FOLDERS_FILE, folders)

def get_emulators() -> List[Dict[str, Any]]:
    return load_json(EMULATORS_FILE, [
        {
            "id": "project64",
            "name": "Project64 (Nintendo 64)",
            "path": r"C:\Emulators\Project64\Project64.exe",
            "arg_template": '"{rom}"',
            "platform": "Nintendo 64",
            "extensions": [".z64", ".n64", ".v64"]
        },
        {
            "id": "retroarch-n64",
            "name": "RetroArch (Mupen64Plus-Next)",
            "path": r"C:\RetroArch-Win64\retroarch.exe",
            "arg_template": '-L "cores\\mupen64plus_next_libretro.dll" "{rom}"',
            "platform": "Nintendo 64",
            "extensions": [".z64", ".n64", ".v64"]
        },
        {
            "id": "dolphin",
            "name": "Dolphin (GameCube / Wii)",
            "path": r"C:\Emulators\Dolphin-x64\Dolphin.exe",
            "arg_template": '-b -e "{rom}"',
            "platform": "GameCube / Wii",
            "extensions": [".iso", ".gcm", ".rvz", ".wbfs"]
        },
        {
            "id": "ryujinx",
            "name": "Ryujinx (Switch)",
            "path": r"C:\Emulators\Ryujinx\Ryujinx.exe",
            "arg_template": '"{rom}"',
            "platform": "Nintendo Switch",
            "extensions": [".nsp", ".xci"]
        }
    ])

def save_emulators(emulators: List[Dict[str, Any]]) -> bool:
    return save_json(EMULATORS_FILE, emulators)

def get_settings() -> Dict[str, Any]:
    return load_json(SETTINGS_FILE, {
        "sound_effects": True,
        "bg_blur": True,
        "default_view": "carousel", # "carousel" or "grid"
        "theme": "steam_dark",
        "fullscreen_on_launch": True
    })

def save_settings(settings: Dict[str, Any]) -> bool:
    return save_json(SETTINGS_FILE, settings)

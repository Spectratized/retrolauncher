import os
import subprocess
import shlex
from pathlib import Path
from typing import Dict, Any, Tuple
from backend.database import get_emulators, record_game_launch

def launch_game(game: Dict[str, Any]) -> Tuple[bool, str]:
    """Launch an executable, steam URL, or emulator with ROM."""
    game_path = game.get("path", "").strip()
    game_id = game.get("id")
    emulator_id = game.get("emulator_id")
    custom_args = game.get("args", "").strip()

    if not game_path:
        return False, "Game path is empty."

    # 1. URL Scheme (e.g. steam://rungameid/123456)
    if game_path.startswith("steam://") or game_path.startswith("http://") or game_path.startswith("https://"):
        try:
            os.startfile(game_path)
            record_game_launch(game_id)
            return True, f"Launched URL: {game_path}"
        except Exception as e:
            return False, f"Failed to start URL: {e}"

    # 2. Emulator Launch
    if emulator_id:
        emulators = {e["id"]: e for e in get_emulators()}
        emu = emulators.get(emulator_id)
        if not emu:
            return False, f"Configured emulator '{emulator_id}' not found."

        emu_path = emu.get("path")
        if not emu_path or not os.path.exists(emu_path):
            return False, f"Emulator executable not found at: {emu_path}"

        # Cleanly close previous instance of the emulator if still hanging
        emu_name = Path(emu_path).name
        try:
            subprocess.run(["taskkill", "/F", "/IM", emu_name], capture_output=True, text=True)
        except Exception:
            pass

        arg_template = emu.get("arg_template", '"{rom}"')
        command_args = arg_template.replace("{rom}", game_path)
        if custom_args:
            command_args += f" {custom_args}"

        cmd = f'"{emu_path}" {command_args}'
        try:
            working_dir = str(Path(emu_path).parent)
            subprocess.Popen(cmd, shell=True, cwd=working_dir)
            record_game_launch(game_id)
            return True, f"Launched emulator with {Path(game_path).name}"
        except Exception as e:
            return False, f"Failed to launch emulator: {e}"

    # 3. Direct PC Executable or Shortcut (.exe, .lnk, .bat)
    if not os.path.exists(game_path):
        return False, f"File does not exist: {game_path}"

    try:
        working_dir = str(Path(game_path).parent)
        if custom_args:
            cmd = f'"{game_path}" {custom_args}'
            subprocess.Popen(cmd, shell=True, cwd=working_dir)
        else:
            # os.startfile properly launches .lnk shortcuts and UAC-friendly executables
            os.startfile(game_path)

        record_game_launch(game_id)
        return True, f"Launched {Path(game_path).name}"
    except Exception as e:
        return False, f"Failed to launch game: {e}"

import os
import sys
import subprocess
import socket
import uvicorn
from fastapi import FastAPI, HTTPException, Body, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, List

from backend.config import BASE_DIR, DATA_DIR, ART_DIR, WEB_DIR
from backend.database import (
    get_games, get_game, upsert_game, delete_game,
    get_folders, save_folders,
    get_emulators, save_emulators,
    get_settings, save_settings
)
from backend.scanner import scan_all_folders
from backend.launcher import launch_game
from backend.art_fetcher import resolve_game_artwork

app = FastAPI(title="Retro Launcher", version="0.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware to prevent browser caching during development/updates
@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# API Endpoints
@app.get("/api/games")
def api_get_games():
    return get_games()

@app.post("/api/games")
def api_save_game(game: Dict[str, Any] = Body(...)):
    if not game.get("id"):
        game["id"] = game.get("title", "game").lower().replace(" ", "_")
    return upsert_game(game)

@app.delete("/api/games/{game_id}")
def api_delete_game(game_id: str):
    success = delete_game(game_id)
    if not success:
        raise HTTPException(status_code=404, detail="Game not found")
    return {"status": "success", "id": game_id}

@app.post("/api/launch/{game_id}")
def api_launch_game(game_id: str):
    game = get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    success, msg = launch_game(game)
    return {"status": "ok" if success else "error", "message": msg}

@app.get("/api/folders")
def api_get_folders():
    return get_folders()

@app.post("/api/folders")
def api_save_folders(folders: List[Dict[str, Any]] = Body(...)):
    save_folders(folders)
    return {"status": "success", "folders": folders}

@app.get("/api/emulators")
def api_get_emulators():
    return get_emulators()

@app.post("/api/emulators")
def api_save_emulators(emulators: List[Dict[str, Any]] = Body(...)):
    save_emulators(emulators)
    return {"status": "success", "emulators": emulators}

@app.get("/api/browse-file")
def api_browse_file(title: str = "Select Emulator Executable", filter_type: str = "exe"):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        filetypes = [("Executable files", "*.exe;*.bat;*.cmd"), ("All files", "*.*")] if filter_type == "exe" else [("All files", "*.*")]
        selected = filedialog.askopenfilename(title=title, filetypes=filetypes)
        root.destroy()
        return {"status": "ok", "path": selected.replace("/", "\\") if selected else ""}
    except Exception as e:
        return {"status": "error", "message": str(e), "path": ""}

@app.get("/api/browse-folder")
def api_browse_folder(title: str = "Select ROMs Directory"):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        selected = filedialog.askdirectory(title=title)
        root.destroy()
        return {"status": "ok", "path": selected.replace("/", "\\") if selected else ""}
    except Exception as e:
        return {"status": "error", "message": str(e), "path": ""}

@app.get("/api/settings")
def api_get_settings():
    return get_settings()

@app.post("/api/settings")
def api_save_settings(settings: Dict[str, Any] = Body(...)):
    save_settings(settings)
    return {"status": "success", "settings": settings}

@app.post("/api/scan")
def api_scan():
    new_games = scan_all_folders()
    return {"status": "success", "found_count": len(new_games), "games": get_games()}

# Serve cached and downloaded artwork
app.mount("/artwork", StaticFiles(directory=str(ART_DIR)), name="artwork")

# Serve UI frontend
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

@app.get("/")
def serve_index():
    return FileResponse(str(WEB_DIR / "index.html"))

@app.get("/{file_name}")
def serve_root_files(file_name: str):
    file_path = WEB_DIR / file_name
    if file_path.exists() and file_path.is_file():
        return FileResponse(str(file_path))
    return FileResponse(str(WEB_DIR / "index.html"))

def find_available_port(start_port: int = 8800) -> int:
    for p in range(start_port, start_port + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('127.0.0.1', p)) != 0:
                return p
    return start_port

def open_app_window(url: str):
    """Try launching Edge or Chrome in seamless app/kiosk window mode."""
    edge_paths = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]
    chrome_paths = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]

    for path in edge_paths + chrome_paths:
        if os.path.exists(path):
            try:
                subprocess.Popen([
                    path,
                    f"--app={url}",
                    "--start-fullscreen",
                    "--window-size=1920,1080",
                    "--disable-features=TranslateUI",
                    "--autoplay-policy=no-user-gesture-required"
                ])
                print(f"Launched Photo Gallery Game Launcher window via: {path}")
                return
            except Exception as e:
                print(f"Failed to launch browser app mode: {e}")

    import webbrowser
    webbrowser.open(url)

if __name__ == "__main__":
    import threading
    import time

    port = find_available_port(8800)
    url = f"http://localhost:{port}"

    def launch_browser():
        time.sleep(1.2)
        if "--no-browser" not in sys.argv:
            open_app_window(url)

    threading.Thread(target=launch_browser, daemon=True).start()
    print(f"🚀 Retro Launcher v0.4 server running at {url}")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")

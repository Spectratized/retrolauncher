# Retro Launcher (v0.4)

A fullscreen, controller-friendly retro game launcher designed for emulators and ROM collections. Built with a lightweight Python (FastAPI) backend and a vanilla JavaScript / CSS3 frontend.

## Features

- **Widescreen Artwork Gallery**: Displays box art in horizontal landscape cards with smooth 3D carousel and grid views.
- **Three Console Color Themes**: Switch dynamically between Classic Red, Midnight Blue, and Emerald Green themes. Press `T` to cycle themes on the fly.
- **Controller & Gamepad First**: Full navigation support for standard game controllers (analog stick, D-Pad, face buttons, shoulder bumpers) via the HTML5 Gamepad API.
- **In-App Emulator & Directory Manager**: Edit emulator executable paths and ROM folders directly in the settings modal, with native file picker support.
- **Built-in Procedural Audio**: UI sounds synthesized in real-time using the Web Audio API without external audio files.
- **Auto Fullscreen Launching**: Configured to launch games directly into fullscreen mode with matching display resolutions.

## Project Structure

```
retrolauncher/
├── backend/
│   ├── config.py          # Path configurations
│   ├── database.py        # Library and settings storage
│   ├── launcher.py        # Process executor for emulators
│   ├── scanner.py         # ROM directory scanner
│   └── n64_art.py         # Cover art processing utilities
├── data/
│   ├── emulators.json     # Emulator profiles and arguments
│   ├── folders.json       # Monitored ROM directories
│   ├── games.json         # Game library metadata
│   └── artwork/           # Cached box art and backdrops
├── web/
│   ├── index.html         # Main UI layout
│   ├── styles.css         # Theme styles, grid, and animations
│   ├── app.js             # Navigation, gamepad polling, and state
│   └── sounds.js          # Procedural Web Audio synthesizer
├── launcher.py            # Local FastAPI server entry point
├── requirements.txt       # Python dependencies
└── Launch Retro Launcher.bat # Windows double-click start script
```

## Getting Started

### Prerequisites

- Python 3.10+
- An emulator installed on your computer (e.g., Project64, DuckStation, Dolphin)

### Installation

1. Clone your repository:
   ```bash
   git clone https://github.com/<your-username>/retrolauncher.git
   cd retrolauncher
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the launcher:
   ```bash
   python launcher.py
   ```
   Or double-click `Launch Retro Launcher.bat` on Windows.

## Controls

| Action | Controller | Keyboard |
|---|---|---|
| Navigate | Left Stick / D-Pad | Arrow Keys / A, D |
| Play Game | A / Cross | Enter / Space |
| Toggle Favorite | X / Square | X |
| Edit Game | Y / Triangle | Y |
| Toggle Grid / Carousel | Back / View | G |
| Cycle Theme | — | T |
| Search Library | — | / |
| Exit / Pause in Emulator | — | Esc |

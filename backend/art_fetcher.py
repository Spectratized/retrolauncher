import os
import re
import json
import urllib.request
import urllib.parse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from backend.config import ART_DIR

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def clean_filename(name: str) -> str:
    return re.sub(r'[^\w\-_.]', '_', name.lower())

def download_file(url: str, dest_path: Path) -> bool:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                with open(dest_path, "wb") as f:
                    f.write(response.read())
                return True
    except Exception as e:
        print(f"Failed to download {url}: {e}")
    return False

def search_steam_artwork(game_title: str):
    """Search Steam store for games and return box art + hero banner if found."""
    try:
        encoded = urllib.parse.quote(game_title)
        url = f"https://store.steampowered.com/api/storesearch/?term={encoded}&l=english&cc=US"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            items = data.get("items", [])
            if items:
                appid = items[0]["id"]
                cover = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg"
                hero = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero.jpg"
                logo = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/logo.png"
                return {"appid": appid, "cover": cover, "hero": hero, "logo": logo}
    except Exception as e:
        print(f"Steam art search error for {game_title}: {e}")
    return None

def generate_fallback_cover(title: str, platform: str, output_path: Path):
    """Generate a crisp, styled Steam vertical cover art card (600x900) if no image exists."""
    width, height = 600, 900
    # Determine color palette based on platform or title hash
    seed = sum(ord(c) for c in title)
    palettes = [
        ((25, 30, 45), (10, 15, 25), (0, 195, 255)),   # Deep Sci-Fi Cyan
        ((40, 20, 50), (15, 10, 25), (255, 75, 150)),  # Cyberpunk Magenta
        ((20, 45, 35), (10, 25, 18), (0, 230, 150)),   # Emerald / Retro
        ((45, 30, 20), (25, 15, 10), (255, 160, 40)),  # Warm Amber / Vintage
        ((220, 30, 30), (15, 15, 20), (255, 215, 0))   # Nintendo Classic Red & Gold
    ]
    if "nintendo" in platform.lower() or "mario" in title.lower():
        top_color, bottom_color, accent_color = palettes[4]
    else:
        top_color, bottom_color, accent_color = palettes[seed % len(palettes)]

    img = Image.new("RGB", (width, height), bottom_color)
    draw = ImageDraw.Draw(img)

    # Gradient background
    for y in range(height):
        factor = y / height
        r = int(top_color[0] * (1 - factor) + bottom_color[0] * factor)
        g = int(top_color[1] * (1 - factor) + bottom_color[1] * factor)
        b = int(top_color[2] * (1 - factor) + bottom_color[2] * factor)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Ambient geometric grid / glow lines
    for i in range(10):
        opacity_line = 30 + (i * 5)
        draw.line([(0, 150 + i * 50), (width, 250 + i * 50)], fill=(accent_color[0], accent_color[1], accent_color[2], opacity_line), width=2)

    # Platform banner header
    draw.rectangle([(0, 0), (width, 48)], fill=(15, 18, 26))
    draw.line([(0, 48), (width, 48)], fill=accent_color, width=2)
    draw.text((24, 14), platform.upper(), fill=(200, 215, 230))

    # Title block
    # Simple word wrap
    words = title.split()
    lines = []
    current_line = []
    for w in words:
        if len(" ".join(current_line + [w])) < 16:
            current_line.append(w)
        else:
            lines.append(" ".join(current_line))
            current_line = [w]
    if current_line:
        lines.append(" ".join(current_line))

    # Draw centered title box
    start_y = height // 2 - (len(lines) * 40)
    # Backdrop plate for text
    draw.rounded_rectangle([(30, start_y - 30), (width - 30, start_y + len(lines) * 55 + 20)], radius=12, fill=(10, 12, 18, 220), outline=accent_color, width=2)

    for idx, line in enumerate(lines):
        # Draw bold simulated font
        y_pos = start_y + idx * 52
        draw.text((width // 2 - len(line) * 9, y_pos), line, fill=(255, 255, 255))

    # Bottom badge
    draw.line([(0, height - 60), (width, height - 60)], fill=(40, 48, 65), width=1)
    draw.text((width // 2 - 40, height - 42), "GAME READY", fill=accent_color)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, "JPEG", quality=90)
    return True

def generate_fallback_hero(title: str, platform: str, output_path: Path):
    """Generate widescreen ambient hero backdrop (1920x620)."""
    width, height = 1920, 620
    seed = sum(ord(c) for c in title)
    palettes = [
        ((15, 25, 45), (5, 8, 15), (0, 195, 255)),
        ((35, 15, 45), (10, 5, 18), (255, 75, 150)),
        ((15, 35, 25), (5, 15, 10), (0, 230, 150)),
        ((40, 25, 15), (18, 10, 5), (255, 160, 40)),
        ((160, 20, 25), (10, 10, 15), (255, 215, 0))
    ]
    if "nintendo" in platform.lower() or "mario" in title.lower():
        top_color, bottom_color, accent_color = palettes[4]
    else:
        top_color, bottom_color, accent_color = palettes[seed % len(palettes)]

    img = Image.new("RGB", (width, height), bottom_color)
    draw = ImageDraw.Draw(img)

    for x in range(width):
        factor = x / width
        r = int(top_color[0] * (1 - factor) + bottom_color[0] * factor)
        g = int(top_color[1] * (1 - factor) + bottom_color[1] * factor)
        b = int(top_color[2] * (1 - factor) + bottom_color[2] * factor)
        draw.line([(x, 0), (x, height)], fill=(r, g, b))

    # Subtle ambient gradient to bottom for content contrast
    for y in range(height // 2, height):
        fade = (y - height // 2) / (height // 2)
        draw.line([(0, y), (width, y)], fill=(0, 0, 0, int(220 * fade)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, "JPEG", quality=85)
    return True

def resolve_game_artwork(title: str, platform: str, local_folder: Optional[str] = None) -> Dict[str, str]:
    """Check local files, then Steam, then generate fallback images."""
    safe_name = clean_filename(title)
    cover_file = ART_DIR / f"{safe_name}_cover.jpg"
    hero_file = ART_DIR / f"{safe_name}_hero.jpg"
    logo_file = ART_DIR / f"{safe_name}_logo.png"

    # 1. Check if user has local cover art right next to game
    if local_folder and os.path.exists(local_folder):
        for candidate in ["cover.jpg", "cover.png", "boxart.jpg", "boxart.png", "poster.jpg"]:
            c_path = Path(local_folder) / candidate
            if c_path.exists():
                return {
                    "cover": f"/artwork/{c_path.name}",
                    "hero": f"/artwork/{c_path.name}",
                    "logo": ""
                }

    # 2. Check if already cached
    if cover_file.exists() and hero_file.exists():
        return {
            "cover": f"/artwork/{cover_file.name}",
            "hero": f"/artwork/{hero_file.name}",
            "logo": f"/artwork/{logo_file.name}" if logo_file.exists() else ""
        }

    # 3. Try Steam API
    steam_data = search_steam_artwork(title)
    if steam_data:
        download_file(steam_data["cover"], cover_file)
        download_file(steam_data["hero"], hero_file)
        download_file(steam_data["logo"], logo_file)
        return {
            "cover": f"/artwork/{cover_file.name}",
            "hero": f"/artwork/{hero_file.name}",
            "logo": f"/artwork/{logo_file.name}" if logo_file.exists() else ""
        }

    # 4. Fallback generation
    generate_fallback_cover(title, platform, cover_file)
    generate_fallback_hero(title, platform, hero_file)
    return {
        "cover": f"/artwork/{cover_file.name}",
        "hero": f"/artwork/{hero_file.name}",
        "logo": ""
    }

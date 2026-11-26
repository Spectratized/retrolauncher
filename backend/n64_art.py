import os
import re
import json
import urllib.request
import urllib.parse
import difflib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageFilter, ImageDraw
from backend.config import ART_DIR, DATA_DIR

INDEX_FILE = DATA_DIR / "n64_boxarts_index.json"
RAW_DIR = ART_DIR / "n64_raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
GITHUB_RAW_BASE = "https://raw.githubusercontent.com/libretro-thumbnails/Nintendo_-_Nintendo_64/master/Named_Boxarts/"

_INDEX_CACHE = None
_LOOKUP_MAP = None

def get_index():
    global _INDEX_CACHE, _LOOKUP_MAP
    if _INDEX_CACHE is not None:
        return _INDEX_CACHE, _LOOKUP_MAP

    if INDEX_FILE.exists():
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            _INDEX_CACHE = json.load(f)
    else:
        _INDEX_CACHE = []

    _LOOKUP_MAP = {}
    for entry in _INDEX_CACHE:
        norm = normalize_rom_name(entry)
        if "(usa)" in entry.lower():
            _LOOKUP_MAP[norm] = entry
        elif norm not in _LOOKUP_MAP:
            _LOOKUP_MAP[norm] = entry

    return _INDEX_CACHE, _LOOKUP_MAP

def normalize_rom_name(name: str) -> str:
    s = re.sub(r'\.[a-zA-Z0-9]+$', '', name) # remove extension
    s = re.sub(r'[\(\[][^\)\]]*[\)\]]', '', s) # remove (U), [!], etc
    s = s.replace('_', ' ').replace('-', ' ').replace('007', '').strip()
    s = re.sub(r'[^a-zA-Z0-9 ]', '', s.lower())
    return ' '.join(s.split())

def match_n64_boxart(rom_filename: str) -> str:
    _, lookup = get_index()
    norm = normalize_rom_name(rom_filename)
    if not norm:
        return None

    # Exact match
    if norm in lookup:
        return lookup[norm]

    # Fuzzy match
    matches = difflib.get_close_matches(norm, lookup.keys(), n=1, cutoff=0.55)
    if matches:
        return lookup[matches[0]]

    return None

def format_steam_cover(raw_img_path: Path, output_cover_path: Path, output_hero_path: Path):
    """Convert raw N64 box art into Steam 600x900 vertical poster and 1920x620 hero banner."""
    target_w, target_h = 600, 900
    try:
        src = Image.open(raw_img_path).convert("RGBA")

        # 1. Background: blurred and zoomed
        bg = src.copy().resize((target_w, target_h), Image.Resampling.BICUBIC)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=24))
        dark = Image.new("RGBA", (target_w, target_h), (8, 12, 18, 175))
        bg = Image.alpha_composite(bg, dark)

        # Scale original boxart to fit with aesthetic margins
        max_box_w = target_w - 44
        max_box_h = target_h - 130
        scale = min(max_box_w / src.width, max_box_h / src.height)
        new_w, new_h = max(10, int(src.width * scale)), max(10, int(src.height * scale))
        fg = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

        # Shadow
        shadow = Image.new("RGBA", (new_w + 24, new_h + 24), (0, 0, 0, 0))
        s_draw = ImageDraw.Draw(shadow)
        s_draw.rectangle([12, 12, new_w + 12, new_h + 12], fill=(0, 0, 0, 200))
        shadow = shadow.filter(ImageFilter.GaussianBlur(radius=12))

        pos_x = (target_w - new_w) // 2
        pos_y = (target_h - new_h) // 2

        bg.paste(shadow, (pos_x - 12, pos_y - 12), shadow)
        bg.paste(fg, (pos_x, pos_y), fg)

        # Top platform band
        draw = ImageDraw.Draw(bg)
        draw.rectangle([(0, 0), (target_w, 36)], fill=(15, 20, 30))
        draw.line([(0, 36), (target_w, 36)], fill=(230, 40, 40), width=2)
        draw.text((20, 10), "NINTENDO 64", fill=(240, 240, 240))

        output_cover_path.parent.mkdir(parents=True, exist_ok=True)
        bg.convert("RGB").save(output_cover_path, "JPEG", quality=88)

        # 2. Hero banner (1920x620)
        hero_w, hero_h = 1920, 620
        hero_bg = src.resize((hero_w, hero_h), Image.Resampling.BICUBIC)
        hero_bg = hero_bg.filter(ImageFilter.GaussianBlur(radius=32))

        hero_overlay = Image.new("RGBA", (hero_w, hero_h), (5, 8, 14, 0))
        h_draw = ImageDraw.Draw(hero_overlay)
        for x in range(hero_w):
            alpha = 190 if x < 800 else int(190 * (1 - (x - 800) / 1120))
            h_draw.line([(x, 0), (x, hero_h)], fill=(6, 10, 16, max(80, alpha)))
        for y in range(hero_h // 2, hero_h):
            factor = (y - hero_h // 2) / (hero_h // 2)
            h_draw.line([(0, y), (hero_w, y)], fill=(5, 8, 14, int(220 * factor)))

        hero_final = Image.alpha_composite(hero_bg, hero_overlay)
        hero_draw = ImageDraw.Draw(hero_final)
        hero_draw.line([(0, hero_h - 3), (hero_w, hero_h - 3)], fill=(230, 45, 45), width=3)
        hero_final.convert("RGB").save(output_hero_path, "JPEG", quality=85)

        return True
    except Exception as e:
        print(f"Error formatting cover {raw_img_path}: {e}")
        return False

def download_and_prepare_n64_art(rom_filename: str, safe_id: str) -> dict:
    cover_file = ART_DIR / f"{safe_id}_cover.jpg"
    hero_file = ART_DIR / f"{safe_id}_hero.jpg"

    if cover_file.exists() and hero_file.exists():
        return {
            "cover": f"/artwork/{cover_file.name}",
            "hero": f"/artwork/{hero_file.name}"
        }

    matched_name = match_n64_boxart(rom_filename)
    if matched_name:
        raw_dest = RAW_DIR / matched_name
        if not raw_dest.exists():
            encoded = urllib.parse.quote(matched_name)
            url = GITHUB_RAW_BASE + encoded
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=12) as resp:
                    if resp.status == 200:
                        with open(raw_dest, "wb") as f:
                            f.write(resp.read())
            except Exception as e:
                print(f"Failed to download {url}: {e}")

        if raw_dest.exists():
            success = format_steam_cover(raw_dest, cover_file, hero_file)
            if success:
                return {
                    "cover": f"/artwork/{cover_file.name}",
                    "hero": f"/artwork/{hero_file.name}"
                }

    # Fallback to procedural cover
    from backend.art_fetcher import generate_fallback_cover, generate_fallback_hero
    generate_fallback_cover(rom_filename, "Nintendo 64", cover_file)
    generate_fallback_hero(rom_filename, "Nintendo 64", hero_file)
    return {
        "cover": f"/artwork/{cover_file.name}",
        "hero": f"/artwork/{hero_file.name}"
    }

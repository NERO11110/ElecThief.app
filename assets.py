import os
import json
import pygame
from settings import IMAGE_DIR, SAVE_FILE, WIDTH, HEIGHT

def get_font(size: int) -> pygame.font.Font:
    font_candidates = [
        "meiryo", "msjgothic", "hiragino",
        "notosanscjk", "yu-gothic", "arial", "sans-serif"
    ]
    for f in font_candidates:
        try:
            return pygame.font.SysFont(f, size)
        except Exception:
            continue
    return pygame.font.Font(None, size)

def remove_white_and_feather(surface: pygame.Surface, threshold: int = 255, feather_radius: int = 2) -> pygame.Surface:
    surf = surface.convert_alpha()
    w, h = surf.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = surf.get_at((x, y))
            if r >= threshold and g >= threshold and b >= threshold:
                surf.set_at((x, y), (r, g, b, 0))
            elif r >= threshold - 35 and g >= threshold - 35 and b >= threshold - 35:
                alpha = int(
                    a * (1.0 - (min(r, g, b) - (threshold - 35)) / 35.0))
                surf.set_at((x, y), (r, g, b, max(0, min(255, alpha))))

    if feather_radius > 0:
        blurred = surf.copy()
        for y in range(feather_radius, h - feather_radius):
            for x in range(feather_radius, w - feather_radius):
                r, g, b, a = surf.get_at((x, y))
                if a == 0:
                    continue
                neighbors_a = [
                    surf.get_at((x - 1, y))[3],
                    surf.get_at((x + 1, y))[3],
                    surf.get_at((x, y - 1))[3],
                    surf.get_at((x, y + 1))[3],
                ]
                if 0 in neighbors_a:
                    new_a = (a + sum(neighbors_a)) // 5
                    blurred.set_at((x, y), (r, g, b, new_a))
        return blurred
    return surf

def load_game_image(base_name: str, size: tuple, alpha: bool = True, clean_white: bool = False):
    extensions = [".png", ".jpg", ".jpeg", ".webp"]
    for ext in extensions:
        path = os.path.join(IMAGE_DIR, base_name + ext)
        if os.path.exists(path):
            try:
                img = pygame.image.load(path)
                img = img.convert_alpha() if alpha else img.convert()
                img = pygame.transform.smoothscale(img, size)
                if alpha and clean_white:
                    img = remove_white_and_feather(img)
                return img
            except Exception as e:
                print(f"画像読み込みエラー {path}: {e}")
    return None

def load_all_assets() -> dict:
    bg_img = load_game_image("classroom", (WIDTH, HEIGHT), alpha=False)
    teacher_img = load_game_image(
        "teacher1", (230, 340), alpha=True, clean_white=True)
    chairman_img = load_game_image(
        "Chairman", (230, 340), alpha=True, clean_white=True)
    electlom_on = load_game_image(
        "Electlom", (160, 160), alpha=True, clean_white=True)

    electlom_off = None
    if electlom_on:
        electlom_off = electlom_on.copy()
        electlom_off.fill((90, 90, 90, 255),
                          special_flags=pygame.BLEND_RGBA_MULT)

    return {
        "bg": bg_img,
        "teacher": teacher_img,
        "chairman": chairman_img,
        "electlom_on": electlom_on,
        "electlom_off": electlom_off,
        "font_title": get_font(24),
        "font_big": get_font(22),
        "font_medium": get_font(18),
        "font_small": get_font(15),
    }

def load_high_score() -> int:
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return int(data.get("high_score", 0))
        except Exception:
            return 0
    return 0

def save_high_score(score: int) -> None:
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"high_score": int(score)}, f,
                      ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"セーブエラー: {e}")

def load_save_data() -> dict:
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    "high_score": int(data.get("high_score", 0)),
                    "tutorial_done": bool(data.get("tutorial_done", False)),
                }
        except Exception:
            pass
    return {"high_score": 0, "tutorial_done": False}

def save_game_data(high_score: int, tutorial_done: bool) -> None:
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {"high_score": int(high_score),
                "tutorial_done": bool(tutorial_done)},
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        print(f"セーブエラー: {e}")

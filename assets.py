import os
import json
import pygame
from settings import IMAGE_DIR, SAVE_FILE, WIDTH, HEIGHT

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    font_candidates = [
        "meiryo", "msjgothic", "hiragino",
        "notosanscjk", "yu-gothic", "arial", "sans-serif"
    ]
    for f in font_candidates:
        try:
            return pygame.font.SysFont(f, size, bold=bold)
        except Exception:
            continue
    font = pygame.font.Font(None, size)
    font.set_bold(bold)
    return font


def remove_white_and_feather(surface: pygame.Surface, threshold: int = 255, feather_radius: int = 2) -> pygame.Surface:
    surf = surface.convert_alpha()

    if HAS_NUMPY:
        rgb = pygame.surfarray.pixels3d(surf)
        alpha = pygame.surfarray.pixels_alpha(surf)

        r = rgb[:, :, 0].astype(np.float32)
        g = rgb[:, :, 1].astype(np.float32)
        b = rgb[:, :, 2].astype(np.float32)
        min_rgb = np.minimum(np.minimum(r, g), b)

        white_mask = (r >= threshold) & (g >= threshold) & (b >= threshold)
        alpha[white_mask] = 0

        near_white_mask = (~white_mask) & (min_rgb >= threshold - 35)
        factor = 1.0 - (min_rgb[near_white_mask] - (threshold - 35)) / 35.0
        new_a = np.clip(alpha[near_white_mask].astype(
            np.float32) * factor, 0, 255).astype(np.uint8)
        alpha[near_white_mask] = new_a

        del rgb, alpha

        if feather_radius > 0:
            blurred = surf.copy()
            src_a = pygame.surfarray.array_alpha(surf).astype(np.int32)
            dst_a = pygame.surfarray.pixels_alpha(blurred)

            center = src_a[feather_radius:-feather_radius,
                           feather_radius:-feather_radius]
            left = src_a[feather_radius - 1:-feather_radius -
                         1, feather_radius:-feather_radius]
            right = src_a[feather_radius + 1:src_a.shape[0] -
                          feather_radius + 1, feather_radius:-feather_radius]
            up = src_a[feather_radius:-feather_radius,
                       feather_radius - 1:-feather_radius - 1]
            down = src_a[feather_radius:-feather_radius,
                         feather_radius + 1:src_a.shape[1] - feather_radius + 1]

            has_zero_neighbor = (left == 0) | (
                right == 0) | (up == 0) | (down == 0)
            target_mask = (center > 0) & has_zero_neighbor

            avg_a = (center + left + right + up + down) // 5
            dst_slice = dst_a[feather_radius:-feather_radius,
                              feather_radius:-feather_radius]
            dst_slice[target_mask] = avg_a[target_mask].astype(np.uint8)

            del dst_a
            return blurred
        return surf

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


def _make_sound(wave_array: "np.ndarray") -> pygame.mixer.Sound:
    """NumPyの1次元波形(-1.0〜1.0)からPygameのSoundを生成"""
    wave = np.clip(wave_array, -1.0, 1.0)
    pcm = (wave * 32767).astype(np.int16)
    stereo = np.column_stack((pcm, pcm))
    return pygame.sndarray.make_sound(stereo)


def create_sounds() -> dict:
    """外部ファイル不要で効果音をプログラム生成"""
    sounds = {
        "footstep": None,
        "student_step": None,
        "warning": None,
        "overheat": None,
        "hide": None,
        "page": None,
        "gameover": None,
        "bonus": None,
        "chime": None,
    }
    if not HAS_NUMPY:
        return sounds

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        sr = 22050

        # 足音（コツッ）
        t = np.linspace(0, 0.08, int(sr * 0.08), False)
        env = np.exp(-t * 45)
        wave = (np.sin(2 * np.pi * 160 * t) * 0.6 +
                np.random.uniform(-0.3, 0.3, len(t))) * env * 0.35
        sounds["footstep"] = _make_sound(wave)

        # 騒がしい生徒の足音（少し高めで軽いパタパタ音）
        t = np.linspace(0, 0.06, int(sr * 0.06), False)
        env = np.exp(-t * 50)
        wave = (np.sin(2 * np.pi * 280 * t) * 0.5 +
                np.random.uniform(-0.25, 0.25, len(t))) * env * 0.25
        sounds["student_step"] = _make_sound(wave)

        # 警告・出現（ピキッ）
        t = np.linspace(0, 0.18, int(sr * 0.18), False)
        env = np.exp(-t * 14)
        freq = np.linspace(520, 880, len(t))
        wave = np.sin(2 * np.pi * np.cumsum(freq) / sr) * env * 0.3
        sounds["warning"] = _make_sound(wave)

        # オーバーヒート（プシュー＋下降ビープ）
        t = np.linspace(0, 0.45, int(sr * 0.45), False)
        env = np.exp(-t * 5)
        noise = np.random.uniform(-1.0, 1.0, len(t)) * 0.25
        beep = np.sin(2 * np.pi * np.linspace(600, 220, len(t)) * t) * 0.25
        sounds["overheat"] = _make_sound((noise + beep) * env * 0.5)

        # ノートで隠す（サッ）
        t = np.linspace(0, 0.10, int(sr * 0.10), False)
        env = np.sin(np.pi * t / 0.10)
        wave = np.random.uniform(-1.0, 1.0, len(t)) * env * 0.18
        sounds["hide"] = _make_sound(wave)

        # ページめくり（ペラッ）
        t = np.linspace(0, 0.07, int(sr * 0.07), False)
        env = np.sin(np.pi * t / 0.07) * np.exp(-t * 18)
        sounds["page"] = _make_sound(
            np.random.uniform(-1.0, 1.0, len(t)) * env * 0.22)

        # ゲームオーバー（ガーン…：不協和音＋低音ドロップ）
        t = np.linspace(0, 0.7, int(sr * 0.7), False)
        env = np.exp(-t * 3.5)
        low = np.sin(2 * np.pi * np.linspace(180, 75, len(t)) * t) * 0.55
        dissonance = (np.sin(2 * np.pi * 116 * t) * 0.35 +
                      np.sin(2 * np.pi * 123 * t) * 0.35)
        sounds["gameover"] = _make_sound((low + dissonance) * env * 0.55)

        # ギリギリ回避・コンボボーナス（ピロン♪）
        t = np.linspace(0, 0.22, int(sr * 0.22), False)
        env = np.exp(-t * 10)
        wave = (np.sin(2 * np.pi * 880 * t) * 0.5 +
                np.sin(2 * np.pi * 1320 * t) * 0.5) * env * 0.35
        sounds["bonus"] = _make_sound(wave)

        # 放課後のチャイム（キーン…）
        t = np.linspace(0, 0.55, int(sr * 0.55), False)
        env = np.exp(-t * 4)
        wave = np.sin(2 * np.pi * 659 * t) * env * 0.3
        sounds["chime"] = _make_sound(wave)
    except Exception as e:
        print(f"サウンド初期化スキップ: {e}")

    return sounds


def play_sound(assets: dict, name: str) -> None:
    """安全に効果音を再生"""
    snd = assets.get("sounds", {}).get(name)
    if snd:
        snd.play()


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
        "font_onomatopoeia": get_font(26, bold=True),
        "sounds": create_sounds(),
    }


def load_save_data() -> dict:
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    "high_score": int(data.get("high_score", 0)),
                    "tutorial_done": bool(data.get("tutorial_done", False)),
                    "records": list(data.get("records", [])),
                }
        except Exception:
            pass
    return {"high_score": 0, "tutorial_done": False, "records": []}


def save_game_data(high_score: int, tutorial_done: bool, records: list) -> None:
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "high_score": int(high_score),
                    "tutorial_done": bool(tutorial_done),
                    "records": list(records),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        print(f"セーブエラー: {e}")

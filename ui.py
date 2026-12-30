import math
import pygame
from settings import (
    WIDTH, HEIGHT, HEAT_BOOST_THRESHOLD, PHASE_DURATION,
    COLOR_WHITE, COLOR_INK, COLOR_CREAM, COLOR_GREEN,
    COLOR_YELLOW, COLOR_ORANGE, COLOR_RED, COLOR_CYAN, COLOR_PURPLE,
    COLOR_GRAY, COLOR_DARK,
    get_title_by_score, format_clock,
)


def draw_pop_box(
    screen: pygame.Surface,
    rect: tuple,
    bg_color: tuple,
    border_color: tuple = COLOR_INK,
    border_width: int = 3,
    radius: int = 12,
    shadow_offset: int = 4,
) -> None:
    """角丸＋太フチ線＋ドロップシャドウのポップな枠を描画"""
    x, y, w, h = rect
    pygame.draw.rect(
        screen, border_color, (x + shadow_offset, y + shadow_offset, w, h), border_radius=radius
    )
    pygame.draw.rect(screen, bg_color, (x, y, w, h), border_radius=radius)
    pygame.draw.rect(
        screen, border_color, (x, y, w,
                               h), width=border_width, border_radius=radius
    )


def draw_pop_gauge(
    screen: pygame.Surface,
    x: int,
    y: int,
    w: int,
    h: int,
    ratio: float,
    fill_color: tuple,
) -> None:
    """角丸＋ハイライト付きのポップなゲージ"""
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(screen, COLOR_DARK, (x, y, w, h), border_radius=h // 2)
    fill_w = int(w * ratio)
    if fill_w > 0:
        pygame.draw.rect(screen, fill_color, (x, y, max(
            h, fill_w), h), border_radius=h // 2)
        if fill_w > 12:
            pygame.draw.rect(
                screen,
                COLOR_WHITE,
                (x + 6, y + 3, max(4, fill_w - 14), 3),
                border_radius=2,
            )
    pygame.draw.rect(screen, COLOR_INK, (x, y, w, h),
                     width=3, border_radius=h // 2)


def draw_warning_effect(screen: pygame.Surface, assets: dict, progress: float) -> None:
    """接近時のポップな予兆（警戒ストライプ＋シルエット＋震えるオノマトペ）"""
    ticks = pygame.time.get_ticks()

    stripe_h = 10
    offset = int(ticks * 0.15) % 40
    for sx in range(-40, WIDTH + 40, 40):
        pygame.draw.polygon(
            screen,
            COLOR_YELLOW,
            [
                (sx + offset, HEIGHT - stripe_h),
                (sx + offset + 20, HEIGHT - stripe_h),
                (sx + offset + 12, HEIGHT),
                (sx + offset - 8, HEIGHT),
            ],
        )

    shadow_x = int(WIDTH - (1.0 - progress) * 260)
    bob = int(math.sin(ticks * 0.025) * 6)
    sil = pygame.Surface((130, 260), pygame.SRCALPHA)
    pygame.draw.circle(sil, (43, 45, 66, 130), (65, 55), 36)
    pygame.draw.rect(sil, (43, 45, 66, 130),
                     (25, 95, 80, 155), border_radius=30)
    screen.blit(sil, (shadow_x, 125 + bob))

    shake_x = int(math.sin(ticks * 0.08) * 3)
    shake_y = int(math.cos(ticks * 0.09) * 3)
    font = assets["font_onomatopoeia"]
    text_str = "ｶﾂｶﾂ…" if progress > 0.4 else "ｷﾞｼｯ!"
    for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
        outline = font.render(text_str, True, COLOR_WHITE)
        screen.blit(outline, (WIDTH - 150 + shake_x + dx, 135 + shake_y + dy))
    txt = font.render(text_str, True, COLOR_RED if progress <=
                      0.4 else COLOR_INK)
    screen.blit(txt, (WIDTH - 150 + shake_x, 135 + shake_y))


def draw_particles(screen: pygame.Surface, particles: list) -> None:
    """充電スパークや発熱の湯気を描画"""
    for p in particles:
        alpha = max(0, min(255, int(255 * (p["life"] / p["max_life"]))))
        if p["type"] == "spark":
            pygame.draw.circle(
                screen, COLOR_YELLOW, (int(p["x"]), int(
                    p["y"])), max(2, int(p["size"]))
            )
        else:
            s = int(p["size"] * 2)
            surf = pygame.Surface((s + 2, s + 2), pygame.SRCALPHA)
            pygame.draw.circle(
                surf,
                (255, 255, 255, int(alpha * 0.7)),
                (s // 2 + 1, s // 2 + 1),
                max(1, int(p["size"])),
            )
            screen.blit(surf, (int(p["x"] - s // 2), int(p["y"] - s // 2)))


def draw_popups(screen: pygame.Surface, assets: dict, popups: list) -> None:
    """ボーナスやイベントのポップアップ文字を描画"""
    font = assets["font_big"]
    for pop in popups:
        x, y = int(pop["x"]), int(pop["y"])
        text = pop["text"]
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            outline = font.render(text, True, COLOR_INK)
            screen.blit(outline, (x + dx, y + dy))
        txt = font.render(text, True, pop["color"])
        screen.blit(txt, (x, y))


def draw_danger_flash(screen: pygame.Surface, caught_ratio: float) -> None:
    """見つかる寸前に画面の縁を赤く点滅"""
    if caught_ratio <= 0:
        return
    alpha = int(min(130, 40 + 90 * caught_ratio))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (*COLOR_RED, alpha),
                     (0, 0, WIDTH, HEIGHT), width=14)
    screen.blit(overlay, (0, 0))


def draw_boost_aura(screen: pygame.Surface, is_boost: bool, is_turbo: bool) -> None:
    """高熱ブースト・急速充電中に画面の縁を脈打って光らせる"""
    if not (is_boost or is_turbo):
        return
    ticks = pygame.time.get_ticks()
    pulse = (math.sin(ticks * 0.015) + 1.0) * 0.5  # 0.0〜1.0
    alpha = int(45 + 75 * pulse)
    color = COLOR_RED if (is_boost and is_turbo) else (
        COLOR_ORANGE if is_boost else COLOR_YELLOW)
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (*color, alpha), (0, 0, WIDTH, HEIGHT), width=10)
    screen.blit(overlay, (0, 0))


def draw_clock_badge(screen: pygame.Surface, assets: dict, play_frames: int) -> None:
    """左上カードの下に、放課後の時刻と次のチャイムまでのゲージを大きく表示"""
    clock_str = format_clock(play_frames)
    progress = (play_frames % PHASE_DURATION) / PHASE_DURATION

    bx, by = 14, 128
    draw_pop_box(
        screen, (bx, by, 180, 54), COLOR_INK,
        border_color=COLOR_YELLOW, border_width=3, radius=12, shadow_offset=3
    )

    font_small = assets["font_small"]
    font_title = assets["font_title"]
    screen.blit(font_small.render(
        "放課後", True, COLOR_YELLOW), (bx + 12, by + 10))
    screen.blit(font_title.render(clock_str, True,
                COLOR_WHITE), (bx + 68, by + 6))

    bar_x, bar_y, bar_w, bar_h = bx + 12, by + 37, 156, 8
    pygame.draw.rect(screen, COLOR_DARK, (bar_x, bar_y,
                     bar_w, bar_h), border_radius=4)
    fill_w = int(bar_w * progress)
    if fill_w > 0:
        pygame.draw.rect(screen, COLOR_CYAN, (bar_x, bar_y,
                         fill_w, bar_h), border_radius=4)


def draw_combo_badge(screen: pygame.Surface, assets: dict, combo: int) -> None:
    """コンボ数を右上カードの下に派手なバッジで大きく表示"""
    if combo <= 0:
        return
    ticks = pygame.time.get_ticks()
    bob = int(math.sin(ticks * 0.018) * 3)
    bx, by = WIDTH - 205, 130 + bob
    bg_color = COLOR_RED if combo >= 5 else (
        COLOR_ORANGE if combo >= 3 else COLOR_YELLOW)
    draw_pop_box(screen, (bx, by, 190, 58), bg_color,
                 radius=14, shadow_offset=4)

    font_title = assets["font_title"]
    font_small = assets["font_small"]
    mult = 1.0 + (combo - 1) * 0.5
    screen.blit(font_title.render(
        f"{combo} COMBO!", True, COLOR_INK), (bx + 18, by + 6))
    screen.blit(font_small.render(
        f"回避ボーナス x{mult:.1f}", True, COLOR_WHITE), (bx + 22, by + 34))


def draw_ui(
    screen: pygame.Surface,
    assets: dict,
    state: dict,
    btn_retry: pygame.Rect,
    btn_back_title: pygame.Rect,
) -> None:
    font_title = assets["font_title"]
    font_big = assets["font_big"]
    font_medium = assets["font_medium"]
    font_small = assets["font_small"]

    draw_pop_box(screen, (14, 12, 420, 108), COLOR_CREAM, radius=16)

    score = int(state["score"])
    high_score = state["high_score"]
    draw_pop_box(screen, (WIDTH - 246, 12, 232, 108), COLOR_CREAM, radius=16)

    screen.blit(font_big.render(
        f"SCORE: {score}", True, COLOR_INK), (WIDTH - 228, 22))
    screen.blit(font_small.render(
        f"HIGH : {high_score}", True, COLOR_GRAY), (WIDTH - 228, 54))
    rank_name = get_title_by_score(score)
    screen.blit(font_small.render(
        f"称号: {rank_name}", True, (40, 140, 210)), (WIDTH - 228, 80))

    if state["game_state"] == "PLAY":
        watcher = state["current_watcher"]
        if state["is_hiding"]:
            status_text, status_color = "ノートで隠蔽中！", (40, 140, 210)
        elif state["overheat_timer"] > 0:
            status_text, status_color = "アチチ！冷却中...", COLOR_RED
        elif state.get("event_name") == "BLACKOUT":
            status_text, status_color = "【停電】今がチャンス！", COLOR_PURPLE
        elif state.get("event_name") == "TURBO":
            status_text, status_color = "【急速充電】ブースト中！", COLOR_ORANGE
        elif state.get("heat", 0) >= HEAT_BOOST_THRESHOLD and watcher.name == "NONE":
            status_text, status_color = "高熱ブースト！2倍！", COLOR_ORANGE
        else:
            status_text = watcher.label
            status_color = COLOR_INK if watcher.name == "NONE" else COLOR_RED
        screen.blit(font_title.render(
            status_text, True, status_color), (32, 20))

        battery = state["battery"]
        bat_color = COLOR_GREEN if battery > 25 else COLOR_RED
        bat_label = "MAX!" if battery >= 100 else f"{int(battery)}%"
        screen.blit(font_medium.render(
            f"電池 {bat_label}", True, COLOR_INK), (32, 56))
        draw_pop_gauge(screen, 130, 59, 280, 18, battery / 100.0, bat_color)

        heat = state["heat"]
        is_boost = heat >= HEAT_BOOST_THRESHOLD and state["overheat_timer"] == 0
        is_turbo = state.get("event_name") == "TURBO"
        heat_color = (
            COLOR_RED if state["overheat_timer"] > 0 or heat > 85
            else (COLOR_ORANGE if is_boost else COLOR_YELLOW)
        )
        heat_label = (
            "過熱!" if state["overheat_timer"] > 0
            else (f"2倍! {int(heat)}%" if is_boost else f"{int(heat)}%")
        )
        screen.blit(font_medium.render(
            f"発熱 {heat_label}", True, COLOR_INK), (32, 84))
        draw_pop_gauge(screen, 130, 87, 280, 18, heat / 100.0, heat_color)

        # 視認性を強める独立バッジ＆ブーストオーラ
        draw_boost_aura(screen, is_boost, is_turbo)
        draw_clock_badge(screen, assets, state.get("play_frames", 0))
        draw_combo_badge(screen, assets, state.get("combo", 0))

        # ブースト中は充電器のすぐ上に点滅バッジを出す
        if is_boost or is_turbo:
            ticks = pygame.time.get_ticks()
            if (ticks // 140) % 2 == 0:
                b_text = (
                    "超ブースト中!!" if (is_boost and is_turbo)
                    else ("高熱 2倍!!" if is_boost else "急速充電!!")
                )
                b_color = COLOR_RED if (is_boost and is_turbo) else COLOR_ORANGE
                draw_pop_box(screen, (28, 200, 165, 34), b_color,
                             radius=10, shadow_offset=2, border_width=2)
                screen.blit(font_medium.render(
                    b_text, True, COLOR_WHITE), (46, 207))

        # 隠すアクションの視覚表示（下からシュッとスライドするノート）
        hide_anim = state.get("hide_anim", 0.0)
        if hide_anim > 0.02:
            ny = int(HEIGHT - hide_anim * 210)
            draw_pop_box(screen, (28, ny, 175, 170), (116, 185, 255), radius=10)
            pygame.draw.rect(screen, COLOR_INK,
                             (28, ny, 18, 170), border_radius=6)
            draw_pop_box(screen, (62, ny + 35, 120, 44), COLOR_WHITE,
                         radius=8, shadow_offset=0, border_width=2)
            screen.blit(font_medium.render(
                "NOTEBOOK", True, COLOR_INK), (74, ny + 47))
            screen.blit(font_small.render(
                "（隠蔽中）", True, COLOR_WHITE), (86, ny + 96))
    else:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((43, 45, 66, 140))
        screen.blit(overlay, (0, 0))

        draw_pop_box(screen, (110, 125, 480, 210),
                     COLOR_CREAM, radius=20, shadow_offset=6)
        mode_str = "シンプル版" if state["mode"] == "SIMPLE" else "リアル版"
        screen.blit(font_title.render(
            f"GAME OVER! ({mode_str})", True, COLOR_RED), (200, 146))
        screen.blit(font_medium.render(
            state["lose_reason"], True, COLOR_INK), (140, 192))
        final_title = get_title_by_score(score)
        screen.blit(font_medium.render(
            f"獲得称号：{final_title}", True, (40, 140, 210)), (150, 230))

        draw_pop_box(screen, btn_retry, COLOR_YELLOW,
                     radius=10, shadow_offset=3)
        screen.blit(font_small.render("クリック / R でもう一回", True,
                    COLOR_INK), (btn_retry.x + 23, btn_retry.y + 12))
        draw_pop_box(screen, btn_back_title, COLOR_WHITE,
                     radius=10, shadow_offset=3)
        screen.blit(font_small.render(
            "[ T ] タイトル", True, COLOR_INK), (btn_back_title.x + 30, btn_back_title.y + 12))


def draw_title_screen(
    screen: pygame.Surface,
    assets: dict,
    state: dict,
    btn_simple: pygame.Rect,
    btn_real: pygame.Rect,
) -> None:
    """ポップなタイトル画面＆モード選択"""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((43, 45, 66, 130))
    screen.blit(overlay, (0, 0))

    font_title = assets["font_title"]
    font_big = assets["font_big"]
    font_medium = assets["font_medium"]
    font_small = assets["font_small"]

    draw_pop_box(screen, (95, 55, 510, 120),
                 COLOR_CREAM, radius=20, shadow_offset=6)
    screen.blit(font_title.render(
        "放課後！教室でばれずに盗電ゲーム", True, COLOR_INK), (132, 82))
    screen.blit(font_medium.render(
        f"HIGH SCORE: {state['high_score']}", True, (40, 140, 210)), (250, 126))

    draw_pop_box(screen, btn_simple, COLOR_GREEN, radius=16, shadow_offset=5)
    screen.blit(font_big.render(
        "[1] シンプル版", True, COLOR_INK), (btn_simple.x + 28, btn_simple.y + 18))
    screen.blit(font_small.render("充電 / 離す だけ！", True, COLOR_INK),
                (btn_simple.x + 42, btn_simple.y + 56))

    draw_pop_box(screen, btn_real, COLOR_YELLOW, radius=16, shadow_offset=5)
    screen.blit(font_big.render("[2] リアル版", True,
                COLOR_INK), (btn_real.x + 38, btn_real.y + 18))
    screen.blit(font_small.render("隠さないとアウト！", True, COLOR_INK),
                (btn_real.x + 40, btn_real.y + 56))

    draw_pop_box(screen, (60, 365, 580, 44),
                 COLOR_WHITE, radius=12, shadow_offset=3)
    screen.blit(
        font_small.render(
            "充電: 左クリック/Space   隠す(リアル): 右クリック/Shift   [H] ヘルプ", True, COLOR_INK),
        (82, 378),
    )


TUTORIAL_STEPS = [
    (
        "STEP 1 / 3 基本＆高熱ブースト",
        [
            "左クリック / Space長押し で充電器をさして盗電！",
            "発熱が 70%〜99% の間は充電速度＆スコアが 2倍！",
            "100%でオーバーヒートするので寸前で止めよう！",
        ],
        COLOR_GREEN,
    ),
    (
        "STEP 2 / 3 ギリギリ回避とコンボ",
        [
            "「ｶﾂｶﾂ…」「ｷﾞｼｯ!」が鳴ったら接近の合図。",
            "現れる直前で充電をやめる／隠すとコンボ＆ボーナス！",
            "時刻が進むほど難しくなり、停電や急速充電も起きるぞ。",
        ],
        COLOR_YELLOW,
    ),
    (
        "STEP 3 / 3 2つのモードを選べる！",
        [
            "【シンプル版】 充電を離すだけでセーフ！気軽にあそべる。",
            "【リアル版】 見回りが来たら 右クリック / Shift で",
            " ノートを出して充電器を隠さないと即アウト！",
        ],
        COLOR_CYAN,
    ),
]


def draw_tutorial_screen(screen: pygame.Surface, assets: dict, step: int) -> None:
    """初回起動時のポップなチュートリアル画面"""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((43, 45, 66, 155))
    screen.blit(overlay, (0, 0))

    font_title = assets["font_title"]
    font_medium = assets["font_medium"]
    font_small = assets["font_small"]

    title_text, lines, accent_color = TUTORIAL_STEPS[step]

    draw_pop_box(screen, (75, 75, 550, 290),
                 COLOR_CREAM, radius=20, shadow_offset=6)
    draw_pop_box(screen, (95, 95, 510, 48), accent_color,
                 radius=12, shadow_offset=0, border_width=3)
    screen.blit(font_title.render(title_text, True, COLOR_INK), (118, 106))

    for i, line in enumerate(lines):
        screen.blit(font_medium.render(
            line, True, COLOR_INK), (105, 175 + i * 38))

    for i in range(len(TUTORIAL_STEPS)):
        dot_color = COLOR_INK if i == step else COLOR_GRAY
        pygame.draw.circle(screen, dot_color,
                           (WIDTH // 2 - 22 + i * 22, 318), 6)

    is_last = step >= len(TUTORIAL_STEPS) - 1
    btn_label = "はじめる！" if is_last else "つぎへ →"
    draw_pop_box(screen, (430, 300, 170, 44),
                 COLOR_YELLOW, radius=12, shadow_offset=3)
    screen.blit(font_medium.render(btn_label, True, COLOR_INK), (468, 311))
    screen.blit(font_small.render(
        "クリック / Space で進む", True, COLOR_GRAY), (105, 315))

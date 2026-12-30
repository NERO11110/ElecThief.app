import math
import random
import pygame
from settings import (
    WIDTH, HEIGHT, HEAT_BOOST_THRESHOLD, PHASE_DURATION,
    COLOR_WHITE, COLOR_INK, COLOR_CREAM, COLOR_GREEN,
    COLOR_YELLOW, COLOR_ORANGE, COLOR_RED, COLOR_CYAN, COLOR_PURPLE,
    COLOR_GRAY, COLOR_DARK, RECORDS_DEF,
    get_title_by_score, format_clock,
)
from models import (
    EventType, GameContext, Particle, Popup, ScreenState, WatcherKind,
)
from assets import Assets

# ボタン領域の単一情報源（Single Source of Truth）
BTN_SIMPLE = pygame.Rect(110, 235, 220, 95)
BTN_REAL = pygame.Rect(370, 235, 220, 95)
BTN_RETRY = pygame.Rect(145, 274, 225, 40)
BTN_BACK_TITLE = pygame.Rect(390, 274, 165, 40)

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
        "STEP 2 / 3 ギリギリ回避と音の見極め",
        [
            "「ｶﾂｶﾂ…」「ｷﾞｼｯ!」が鳴ったら先生接近の合図。",
            "現れる直前でやめる／隠すとコンボ＆ボーナス！",
            "騒がしい生徒の足音（高め）に騙されるな！",
        ],
        COLOR_YELLOW,
    ),
    (
        "STEP 3 / 3 2つのモードを選べる！",
        [
            "【シンプル版】 充電を離すだけでセーフ！気軽にあそべる。",
            "【リアル版】 見回りが来たら 右クリック / Shift で隠せ！",
            "隠れ続けたら [E] キーでノートをめくって疑いを晴らそう！",
        ],
        COLOR_CYAN,
    ),
]


def draw_pop_box(
    screen: pygame.Surface,
    rect: tuple | pygame.Rect,
    bg_color: tuple,
    border_color: tuple = COLOR_INK,
    border_width: int = 3,
    radius: int = 12,
    shadow_offset: int = 4,
) -> None:
    x, y, w, h = rect
    pygame.draw.rect(screen, border_color, (x + shadow_offset,
                     y + shadow_offset, w, h), border_radius=radius)
    pygame.draw.rect(screen, bg_color, (x, y, w, h), border_radius=radius)
    pygame.draw.rect(screen, border_color, (x, y, w, h),
                     width=border_width, border_radius=radius)


def draw_pop_gauge(
    screen: pygame.Surface,
    x: int,
    y: int,
    w: int,
    h: int,
    ratio: float,
    fill_color: tuple,
) -> None:
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(screen, COLOR_DARK, (x, y, w, h), border_radius=h // 2)
    fill_w = int(w * ratio)
    if fill_w > 0:
        pygame.draw.rect(screen, fill_color, (x, y, max(
            h, fill_w), h), border_radius=h // 2)
        if fill_w > 12:
            pygame.draw.rect(screen, COLOR_WHITE, (x + 6, y + 3,
                             max(4, fill_w - 14), 3), border_radius=2)
    pygame.draw.rect(screen, COLOR_INK, (x, y, w, h),
                     width=3, border_radius=h // 2)


def draw_warning_effect(screen: pygame.Surface, assets: Assets, progress: float) -> None:
    ticks = pygame.time.get_ticks()
    stripe_h = 10
    offset = int(ticks * 0.15) % 40
    for sx in range(-40, WIDTH + 40, 40):
        pygame.draw.polygon(
            screen, COLOR_YELLOW,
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
    font = assets.font_onomatopoeia
    text_str = "ｶﾂｶﾂ…" if progress > 0.4 else "ｷﾞｼｯ!"
    for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
        screen.blit(font.render(text_str, True, COLOR_WHITE),
                    (WIDTH - 150 + shake_x + dx, 135 + shake_y + dy))
    screen.blit(
        font.render(text_str, True, COLOR_RED if progress <=
                    0.4 else COLOR_INK),
        (WIDTH - 150 + shake_x, 135 + shake_y),
    )


def draw_particles(screen: pygame.Surface, particles: list[Particle]) -> None:
    for p in particles:
        alpha = max(0, min(255, int(255 * (p.life / p.max_life))))
        if p.kind == "spark":
            pygame.draw.circle(screen, COLOR_YELLOW,
                               (int(p.x), int(p.y)), max(2, int(p.size)))
        else:
            s = int(p.size * 2)
            surf = pygame.Surface((s + 2, s + 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (255, 255, 255, int(
                alpha * 0.7)), (s // 2 + 1, s // 2 + 1), max(1, int(p.size)))
            screen.blit(surf, (int(p.x - s // 2), int(p.y - s // 2)))


def draw_popups(screen: pygame.Surface, assets: Assets, popups: list[Popup]) -> None:
    font = assets.font_big
    for pop in popups:
        x, y = int(pop.x), int(pop.y)
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            screen.blit(font.render(pop.text, True,
                        COLOR_INK), (x + dx, y + dy))
        screen.blit(font.render(pop.text, True, pop.color), (x, y))


def draw_danger_flash(screen: pygame.Surface, caught_ratio: float) -> None:
    if caught_ratio <= 0:
        return
    alpha = int(min(130, 40 + 90 * caught_ratio))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (*COLOR_RED, alpha),
                     (0, 0, WIDTH, HEIGHT), width=14)
    screen.blit(overlay, (0, 0))


def draw_boost_aura(screen: pygame.Surface, is_boost: bool, is_turbo: bool) -> None:
    if not (is_boost or is_turbo):
        return
    ticks = pygame.time.get_ticks()
    pulse = (math.sin(ticks * 0.015) + 1.0) * 0.5
    alpha = int(45 + 75 * pulse)
    color = COLOR_RED if (is_boost and is_turbo) else (
        COLOR_ORANGE if is_boost else COLOR_YELLOW)
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (*color, alpha), (0, 0, WIDTH, HEIGHT), width=10)
    screen.blit(overlay, (0, 0))


def draw_clock_badge(screen: pygame.Surface, assets: Assets, play_frames: int) -> None:
    clock_str = format_clock(play_frames)
    progress = (play_frames % PHASE_DURATION) / PHASE_DURATION
    bx, by = 14, 128
    draw_pop_box(screen, (bx, by, 180, 54), COLOR_INK,
                 border_color=COLOR_YELLOW, border_width=3, radius=12, shadow_offset=3)
    screen.blit(assets.font_small.render(
        "放課後", True, COLOR_YELLOW), (bx + 12, by + 10))
    screen.blit(assets.font_title.render(
        clock_str, True, COLOR_WHITE), (bx + 68, by + 6))

    bar_x, bar_y, bar_w, bar_h = bx + 12, by + 37, 156, 8
    pygame.draw.rect(screen, COLOR_DARK, (bar_x, bar_y,
                     bar_w, bar_h), border_radius=4)
    fill_w = int(bar_w * progress)
    if fill_w > 0:
        pygame.draw.rect(screen, COLOR_CYAN, (bar_x, bar_y,
                         fill_w, bar_h), border_radius=4)


def draw_combo_badge(screen: pygame.Surface, assets: Assets, combo: int) -> None:
    if combo <= 0:
        return
    ticks = pygame.time.get_ticks()
    bob = int(math.sin(ticks * 0.018) * 3)
    bx, by = WIDTH - 205, 130 + bob
    bg_color = COLOR_RED if combo >= 5 else (
        COLOR_ORANGE if combo >= 3 else COLOR_YELLOW)
    draw_pop_box(screen, (bx, by, 190, 58), bg_color,
                 radius=14, shadow_offset=4)
    mult = 1.0 + (combo - 1) * 0.5
    screen.blit(assets.font_title.render(
        f"{combo} COMBO!", True, COLOR_INK), (bx + 18, by + 6))
    screen.blit(assets.font_small.render(
        f"回避ボーナス x{mult:.1f}", True, COLOR_WHITE), (bx + 22, by + 34))


def draw_hud(screen: pygame.Surface, assets: Assets, ctx: GameContext) -> None:
    draw_pop_box(screen, (14, 12, 420, 108), COLOR_CREAM, radius=16)
    draw_pop_box(screen, (WIDTH - 246, 12, 232, 108), COLOR_CREAM, radius=16)

    score = int(ctx.score)
    screen.blit(assets.font_big.render(
        f"SCORE: {score}", True, COLOR_INK), (WIDTH - 228, 22))
    screen.blit(assets.font_small.render(
        f"HIGH : {ctx.save.high_score}", True, COLOR_GRAY), (WIDTH - 228, 54))
    screen.blit(assets.font_small.render(
        f"称号: {get_title_by_score(score)}", True, (40, 140, 210)), (WIDTH - 228, 80))

    watcher = ctx.current_watcher
    if ctx.is_hiding:
        status_text, status_color = "ノートで隠蔽中！ [E]めくる", (40, 140, 210)
    elif ctx.overheat_timer > 0:
        status_text, status_color = "アチチ！冷却中...", COLOR_RED
    elif ctx.event_type is EventType.BLACKOUT:
        status_text, status_color = "【停電】今がチャンス！", COLOR_PURPLE
    elif ctx.event_type is EventType.TURBO:
        status_text, status_color = "【急速充電】ブースト中！", COLOR_ORANGE
    elif ctx.event_type is EventType.NOISY_HALL:
        status_text, status_color = "【騒がしい廊下】音に注意！", COLOR_CYAN
    elif ctx.heat >= HEAT_BOOST_THRESHOLD and watcher.kind is WatcherKind.NONE:
        status_text, status_color = "高熱ブースト！2倍！", COLOR_ORANGE
    else:
        status_text = watcher.label
        status_color = COLOR_INK if watcher.kind is WatcherKind.NONE else COLOR_RED
    screen.blit(assets.font_title.render(
        status_text, True, status_color), (32, 20))

    bat_color = COLOR_GREEN if ctx.battery > 25 else COLOR_RED
    bat_label = "MAX!" if ctx.battery >= 100 else f"{int(ctx.battery)}%"
    screen.blit(assets.font_medium.render(
        f"電池 {bat_label}", True, COLOR_INK), (32, 56))
    draw_pop_gauge(screen, 130, 59, 280, 18, ctx.battery / 100.0, bat_color)

    is_boost = ctx.heat >= HEAT_BOOST_THRESHOLD and ctx.overheat_timer == 0
    is_turbo = ctx.event_type is EventType.TURBO
    heat_color = (
        COLOR_RED if ctx.overheat_timer > 0 or ctx.heat > 85
        else (COLOR_ORANGE if is_boost else COLOR_YELLOW)
    )
    heat_label = (
        "過熱!" if ctx.overheat_timer > 0
        else (f"2倍! {int(ctx.heat)}%" if is_boost else f"{int(ctx.heat)}%")
    )
    screen.blit(assets.font_medium.render(
        f"発熱 {heat_label}", True, COLOR_INK), (32, 84))
    draw_pop_gauge(screen, 130, 87, 280, 18, ctx.heat / 100.0, heat_color)

    draw_boost_aura(screen, is_boost, is_turbo)
    draw_clock_badge(screen, assets, ctx.play_frames)
    draw_combo_badge(screen, assets, ctx.combo)

    if is_boost or is_turbo:
        if (pygame.time.get_ticks() // 140) % 2 == 0:
            b_text = (
                "超ブースト中!!" if (is_boost and is_turbo)
                else ("高熱 2倍!!" if is_boost else "急速充電!!")
            )
            b_color = COLOR_RED if (is_boost and is_turbo) else COLOR_ORANGE
            draw_pop_box(screen, (28, 200, 165, 34), b_color,
                         radius=10, shadow_offset=2, border_width=2)
            screen.blit(assets.font_medium.render(
                b_text, True, COLOR_WHITE), (46, 207))

    if ctx.hide_anim > 0.02:
        ny = int(HEIGHT - ctx.hide_anim * 210)
        draw_pop_box(screen, (28, ny, 175, 170), (116, 185, 255), radius=10)
        pygame.draw.rect(screen, COLOR_INK, (28, ny, 18, 170), border_radius=6)
        draw_pop_box(screen, (62, ny + 35, 120, 44), COLOR_WHITE,
                     radius=8, shadow_offset=0, border_width=2)
        screen.blit(assets.font_medium.render(
            "NOTEBOOK", True, COLOR_INK), (74, ny + 47))
        screen.blit(assets.font_small.render(
            "[E] ﾍﾟﾗｯとめくる", True, COLOR_WHITE), (58, ny + 96))

        if ctx.suspicion > 0:
            s_color = COLOR_RED if ctx.suspicion > 70 else COLOR_YELLOW
            screen.blit(assets.font_small.render(
                "疑い度", True, COLOR_INK), (60, ny + 122))
            draw_pop_gauge(screen, 60, ny + 142, 125, 12,
                           ctx.suspicion / 100.0, s_color)

    if ctx.hitstop_timer > 0:
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((*COLOR_RED, 95))
        screen.blit(flash, (0, 0))
        screen.blit(assets.font_onomatopoeia.render("アウトォォッ!!", True,
                    COLOR_WHITE), (WIDTH // 2 - 90, HEIGHT // 2 - 20))


def draw_gameover_overlay(screen: pygame.Surface, assets: Assets, ctx: GameContext) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((43, 45, 66, 140))
    screen.blit(overlay, (0, 0))

    score = int(ctx.score)
    draw_pop_box(screen, (110, 125, 480, 210),
                 COLOR_CREAM, radius=20, shadow_offset=6)
    screen.blit(assets.font_title.render(
        f"GAME OVER! ({ctx.mode.label})", True, COLOR_RED), (200, 146))
    screen.blit(assets.font_medium.render(
        ctx.lose_reason, True, COLOR_INK), (140, 192))
    screen.blit(assets.font_medium.render(
        f"獲得称号：{get_title_by_score(score)}", True, (40, 140, 210)), (150, 230))

    draw_pop_box(screen, BTN_RETRY, COLOR_YELLOW, radius=10, shadow_offset=3)
    screen.blit(assets.font_small.render("クリック / R でもう一回", True,
                COLOR_INK), (BTN_RETRY.x + 23, BTN_RETRY.y + 12))
    draw_pop_box(screen, BTN_BACK_TITLE, COLOR_WHITE,
                 radius=10, shadow_offset=3)
    screen.blit(assets.font_small.render(
        "[ T ] タイトル", True, COLOR_INK), (BTN_BACK_TITLE.x + 30, BTN_BACK_TITLE.y + 12))


def draw_title_screen(screen: pygame.Surface, assets: Assets, ctx: GameContext) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((43, 45, 66, 130))
    screen.blit(overlay, (0, 0))

    draw_pop_box(screen, (95, 55, 510, 120),
                 COLOR_CREAM, radius=20, shadow_offset=6)
    screen.blit(assets.font_title.render(
        "放課後！教室でばれずに盗電ゲーム", True, COLOR_INK), (132, 82))
    screen.blit(
        assets.font_medium.render(
            f"HIGH: {ctx.save.high_score}   校則違反: {len(ctx.save.records)}/{len(RECORDS_DEF)}",
            True, (40, 140, 210),
        ),
        (185, 126),
    )

    draw_pop_box(screen, BTN_SIMPLE, COLOR_GREEN, radius=16, shadow_offset=5)
    screen.blit(assets.font_big.render(
        "[1] シンプル版", True, COLOR_INK), (BTN_SIMPLE.x + 28, BTN_SIMPLE.y + 18))
    screen.blit(assets.font_small.render("充電 / 離す だけ！", True,
                COLOR_INK), (BTN_SIMPLE.x + 42, BTN_SIMPLE.y + 56))

    draw_pop_box(screen, BTN_REAL, COLOR_YELLOW, radius=16, shadow_offset=5)
    screen.blit(assets.font_big.render(
        "[2] リアル版", True, COLOR_INK), (BTN_REAL.x + 38, BTN_REAL.y + 18))
    screen.blit(assets.font_small.render(
        "隠す + [E]めくる！", True, COLOR_INK), (BTN_REAL.x + 38, BTN_REAL.y + 56))

    draw_pop_box(screen, (40, 365, 620, 44),
                 COLOR_WHITE, radius=12, shadow_offset=3)
    screen.blit(
        assets.font_small.render(
            "充電:左/Space  隠す:右/Shift  [E]めくる  [A]校則違反リスト  [H]ヘルプ", True, COLOR_INK
        ),
        (60, 378),
    )


def draw_records_screen(screen: pygame.Surface, assets: Assets, unlocked: list[str]) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((43, 45, 66, 165))
    screen.blit(overlay, (0, 0))

    draw_pop_box(screen, (70, 40, 560, 370),
                 COLOR_CREAM, radius=20, shadow_offset=6)
    draw_pop_box(screen, (95, 58, 510, 46), COLOR_ORANGE,
                 radius=12, shadow_offset=0)
    screen.blit(assets.font_title.render(
        f"校則違反リスト ({len(unlocked)}/{len(RECORDS_DEF)})", True, COLOR_INK), (190, 68))

    for i, (rid, name, desc) in enumerate(RECORDS_DEF):
        y = 122 + i * 40
        is_ok = rid in unlocked
        bg = COLOR_YELLOW if is_ok else (225, 225, 230)
        draw_pop_box(screen, (95, y, 510, 34), bg, radius=8,
                     shadow_offset=0, border_width=2)
        mark = "★ " if is_ok else "・ "
        text_color = COLOR_INK if is_ok else COLOR_GRAY
        screen.blit(assets.font_medium.render(
            f"{mark}{name}", True, text_color), (110, y + 6))
        screen.blit(assets.font_small.render(
            desc, True, text_color), (310, y + 9))

    screen.blit(assets.font_small.render(
        "クリック / [A] / [Esc] でタイトルに戻る", True, COLOR_GRAY), (215, 376))


def draw_tutorial_screen(screen: pygame.Surface, assets: Assets, step: int) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((43, 45, 66, 155))
    screen.blit(overlay, (0, 0))

    title_text, lines, accent_color = TUTORIAL_STEPS[step]
    draw_pop_box(screen, (75, 75, 550, 290),
                 COLOR_CREAM, radius=20, shadow_offset=6)
    draw_pop_box(screen, (95, 95, 510, 48), accent_color,
                 radius=12, shadow_offset=0, border_width=3)
    screen.blit(assets.font_title.render(
        title_text, True, COLOR_INK), (118, 106))

    for i, line in enumerate(lines):
        screen.blit(assets.font_medium.render(
            line, True, COLOR_INK), (105, 175 + i * 38))

    for i in range(len(TUTORIAL_STEPS)):
        dot_color = COLOR_INK if i == step else COLOR_GRAY
        pygame.draw.circle(screen, dot_color,
                           (WIDTH // 2 - 22 + i * 22, 318), 6)

    btn_label = "はじめる！" if step >= len(TUTORIAL_STEPS) - 1 else "つぎへ →"
    draw_pop_box(screen, (430, 300, 170, 44),
                 COLOR_YELLOW, radius=12, shadow_offset=3)
    screen.blit(assets.font_medium.render(
        btn_label, True, COLOR_INK), (468, 311))
    screen.blit(assets.font_small.render(
        "クリック / Space で進む", True, COLOR_GRAY), (105, 315))


def render_frame(screen: pygame.Surface, assets: Assets, ctx: GameContext) -> None:
    bg = assets.images.get("bg")
    if bg:
        screen.blit(bg, (0, 0))
    else:
        screen.fill((25, 55, 35))

    if ctx.event_type is EventType.BLACKOUT and ctx.screen is ScreenState.PLAY:
        dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dark.fill((15, 18, 35, 120))
        screen.blit(dark, (0, 0))

    if ctx.screen is ScreenState.TUTORIAL:
        draw_tutorial_screen(screen, assets, ctx.tutorial_step)
    elif ctx.screen is ScreenState.RECORDS:
        draw_records_screen(screen, assets, ctx.save.records)
    elif ctx.screen is ScreenState.TITLE:
        draw_title_screen(screen, assets, ctx)
    else:
        shake_gx = random.randint(-6, 6) if ctx.hitstop_timer > 0 else 0
        shake_gy = random.randint(-4, 4) if ctx.hitstop_timer > 0 else 0

        if ctx.screen is ScreenState.PLAY and ctx.warning_timer > 0:
            draw_warning_effect(
                screen, assets, ctx.warning_timer / max(1, ctx.warning_max))

        w = ctx.current_watcher
        if w.image:
            screen.blit(w.image, (430 + shake_gx, 90 + shake_gy))
        elif w.kind is not WatcherKind.NONE:
            pygame.draw.rect(screen, (220, 40, 40), (460 + shake_gx,
                             110 + shake_gy, 170, 270), border_radius=10)
            screen.blit(assets.font_big.render(w.kind.value, True,
                        COLOR_WHITE), (475 + shake_gx, 130 + shake_gy))

        sx = (random.randint(-3, 3) if ctx.is_charging else 0) + shake_gx
        sy = (random.randint(-2, 2) if ctx.is_charging else 0) + shake_gy
        phone_img = assets.images.get(
            "electlom_on" if ctx.is_charging else "electlom_off")
        if phone_img:
            screen.blit(phone_img, (40 + sx, 250 + sy))
        else:
            pygame.draw.rect(screen, (40, 40, 40),
                             (50 + sx, 270 + sy, 120, 120), border_radius=8)

        draw_particles(screen, ctx.particles)
        draw_popups(screen, assets, ctx.popups)
        if ctx.screen is ScreenState.PLAY and w.out_frames > 0:
            draw_danger_flash(screen, ctx.caught_frames / w.out_frames)

        draw_hud(screen, assets, ctx)
        if ctx.screen is ScreenState.LOSE:
            draw_gameover_overlay(screen, assets, ctx)

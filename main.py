import random
import sys
import pygame
from settings import (
    WIDTH, HEIGHT, FPS, TITLE,
    INITIAL_BATTERY, CHARGE_SPEED, DISCHARGE_SPEED, SCORE_PER_FRAME,
    HEAT_BOOST_THRESHOLD, HEAT_RISE_RATE, HEAT_COOL_RATE, OVERHEAT_LOCK_TIME,
    WARNING_TIME, JUST_SAFE_FRAMES, JUST_SAFE_BONUS,
    FEINT_CHANCE, RETURN_CHANCE,
    PHASE_DURATION, PHASE_BONUS, EVENT_CHANCE, EVENT_DURATION,
    COLOR_WHITE, COLOR_YELLOW, COLOR_CYAN, COLOR_PURPLE, COLOR_ORANGE, COLOR_RED,
    format_clock,
)
from assets import load_all_assets, load_save_data, save_game_data, play_sound
from entities import create_watchers
from ui import (
    draw_warning_effect,
    draw_particles,
    draw_popups,
    draw_danger_flash,
    draw_ui,
    draw_title_screen,
    draw_tutorial_screen,
)

# タイトル画面のモード選択ボタン領域
BTN_SIMPLE = pygame.Rect(110, 235, 220, 95)
BTN_REAL = pygame.Rect(370, 235, 220, 95)

# ゲームオーバー画面のボタン領域
BTN_RETRY = pygame.Rect(145, 274, 225, 40)
BTN_BACK_TITLE = pygame.Rect(390, 274, 165, 40)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    assets = load_all_assets()
    watchers = create_watchers(assets)
    NONE, TEACHER, CHAIRMAN = watchers["NONE"], watchers["TEACHER"], watchers["CHAIRMAN"]

    def add_popup(state: dict, text: str, x: int, y: int, color: tuple) -> None:
        state["popups"].append({
            "text": text,
            "x": x,
            "y": y,
            "color": color,
            "life": 50,
            "max_life": 50,
        })

    def reset_game(high_score: int, mode: str, tutorial_done: bool) -> dict:
        return {
            "mode": mode,
            "tutorial_step": 0,
            "tutorial_done": tutorial_done,
            "battery": INITIAL_BATTERY,
            "heat": 0.0,
            "overheat_timer": 0,
            "caught_frames": 0,
            "score": 0.0,
            "high_score": high_score,
            "game_state": "PLAY",
            "lose_reason": "",
            "current_watcher": NONE,
            "next_watcher": None,
            "watch_timer": 140,
            "warning_timer": 0,
            "warning_max": WARNING_TIME,
            "is_feint": False,
            "is_hiding": False,
            "prev_hiding": False,
            "prev_charging": False,
            "hide_anim": 0.0,
            "combo": 0,
            "just_safe_claimed": False,
            "play_frames": 0,
            "phase_level": 0,
            "event_name": "",       # "", "BLACKOUT", "TURBO"
            "event_timer": 0,
            "particles": [],
            "popups": [],
        }

    save_data = load_save_data()
    tutorial_done = save_data["tutorial_done"]
    state = {
        "mode": "SIMPLE",
        "game_state": "TITLE" if tutorial_done else "TUTORIAL",
        "tutorial_step": 0,
        "tutorial_done": tutorial_done,
        "high_score": save_data["high_score"],
        "score": 0.0,
        "is_hiding": False,
        "overheat_timer": 0,
    }

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_game_data(state["high_score"], state["tutorial_done"])
                pygame.quit()
                sys.exit()

            if state["game_state"] == "TUTORIAL":
                if (
                    (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
                    or (event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN))
                ):
                    if state["tutorial_step"] < 2:
                        state["tutorial_step"] += 1
                    else:
                        state["tutorial_done"] = True
                        save_game_data(state["high_score"], True)
                        state["game_state"] = "TITLE"

            elif state["game_state"] == "TITLE":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if BTN_SIMPLE.collidepoint(event.pos):
                        state = reset_game(
                            state["high_score"], "SIMPLE", state["tutorial_done"])
                    elif BTN_REAL.collidepoint(event.pos):
                        state = reset_game(
                            state["high_score"], "REAL", state["tutorial_done"])
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_1:
                        state = reset_game(
                            state["high_score"], "SIMPLE", state["tutorial_done"])
                    elif event.key == pygame.K_2:
                        state = reset_game(
                            state["high_score"], "REAL", state["tutorial_done"])
                    elif event.key == pygame.K_h:
                        state["tutorial_step"] = 0
                        state["game_state"] = "TUTORIAL"

            elif state["game_state"] == "LOSE":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_r, pygame.K_SPACE):
                        state = reset_game(
                            state["high_score"], state["mode"], state["tutorial_done"])
                    elif event.key == pygame.K_t:
                        state["game_state"] = "TITLE"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if BTN_BACK_TITLE.collidepoint(event.pos):
                        state["game_state"] = "TITLE"
                    elif BTN_RETRY.collidepoint(event.pos):
                        state = reset_game(
                            state["high_score"], state["mode"], state["tutorial_done"])

        keys = pygame.key.get_pressed()
        mouse_buttons = pygame.mouse.get_pressed()

        wants_charge = mouse_buttons[0] or keys[pygame.K_SPACE]
        if state["game_state"] == "PLAY" and state["mode"] == "REAL":
            state["is_hiding"] = mouse_buttons[2] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        else:
            state["is_hiding"] = False

        is_charging = (
            state["game_state"] == "PLAY"
            and wants_charge
            and not state["is_hiding"]
            and state["overheat_timer"] == 0
        )

        if state["game_state"] == "PLAY":
            state["play_frames"] += 1
            difficulty = min(1.0, state["phase_level"]
                             * 0.14 + state["score"] / 25000.0)

            # --- 放課後の時刻（フェーズ進行） ---
            new_phase = state["play_frames"] // PHASE_DURATION
            if new_phase > state["phase_level"]:
                state["phase_level"] = new_phase
                bonus = PHASE_BONUS
                state["score"] += bonus
                state["heat"] = max(0.0, state["heat"] - 35.0)
                play_sound(assets, "chime")
                clock_str = format_clock(state["play_frames"])
                add_popup(state, f"{clock_str} 突破! +{bonus}",
                          230, 145, COLOR_CYAN)

                # 時刻進行時に確率で特殊イベント発生
                if state["event_timer"] == 0 and random.random() < EVENT_CHANCE + 0.15:
                    state["event_name"] = random.choice(["BLACKOUT", "TURBO"])
                    state["event_timer"] = EVENT_DURATION
                    if state["event_name"] == "BLACKOUT":
                        state["current_watcher"] = NONE
                        state["warning_timer"] = 0
                        state["next_watcher"] = None
                        add_popup(state, "停電! 今のうちに充電!", 210, 185, COLOR_PURPLE)
                    else:
                        add_popup(state, "急速充電タイム!", 240, 185, COLOR_ORANGE)

            # --- 特殊イベントタイマー ---
            if state["event_timer"] > 0:
                state["event_timer"] -= 1
                if state["event_timer"] == 0:
                    state["event_name"] = ""

            # --- ノート隠蔽アニメーション & SE ---
            if state["is_hiding"] and not state["prev_hiding"]:
                play_sound(assets, "hide")
            target_anim = 1.0 if state["is_hiding"] else 0.0
            state["hide_anim"] += (target_anim - state["hide_anim"]) * 0.28

            # --- オーバーヒート冷却タイマー ---
            if state["overheat_timer"] > 0:
                state["overheat_timer"] -= 1

            # --- ギリギリ回避ボーナス判定 ---
            if (
                state["warning_timer"] > 0
                and state["warning_timer"] <= JUST_SAFE_FRAMES
                and not state["is_feint"]
                and not state["just_safe_claimed"]
            ):
                stopped_just_in_time = (
                    (state["mode"] == "SIMPLE" and state["prev_charging"]
                     and not is_charging)
                    or (state["mode"] == "REAL" and state["is_hiding"] and not state["prev_hiding"])
                )
                if stopped_just_in_time:
                    state["combo"] += 1
                    state["just_safe_claimed"] = True
                    bonus = int(JUST_SAFE_BONUS *
                                (1.0 + (state["combo"] - 1) * 0.5))
                    state["score"] += bonus
                    play_sound(assets, "bonus")
                    label = f"セーフ! +{bonus}" if state["combo"] == 1 else f"{state['combo']}コンボ! +{bonus}"
                    add_popup(state, label, 180, 210, COLOR_YELLOW)

            # --- 予兆中の足音・警告SE ---
            if state["warning_timer"] > 0 and state["warning_timer"] % 18 == 0:
                play_sound(assets, "footstep")
            if state["warning_timer"] == max(10, int(state["warning_max"] * 0.36)) and not state["is_feint"]:
                play_sound(assets, "warning")

            # --- 見回りの切り替え（停電中はスキップ） ---
            if state["event_name"] != "BLACKOUT":
                if state["warning_timer"] > 0:
                    state["warning_timer"] -= 1
                    if state["warning_timer"] == 0:
                        state["just_safe_claimed"] = False
                        if state["is_feint"]:
                            state["is_feint"] = False
                            state["next_watcher"] = None
                            state["watch_timer"] = random.randint(55, 110)
                        else:
                            state["current_watcher"] = state["next_watcher"]
                            state["next_watcher"] = None
                            state["caught_frames"] = 0
                            w = state["current_watcher"]
                            state["watch_timer"] = random.randint(
                                w.min_time, w.max_time)
                else:
                    state["watch_timer"] -= 1
                    if state["watch_timer"] <= 0:
                        if state["current_watcher"] == NONE:
                            # 難易度が高いほど風紀委員長の出現率アップ
                            chairman_prob = 0.28 + difficulty * 0.32
                            next_w = CHAIRMAN if random.random() < chairman_prob else TEACHER
                            state["next_watcher"] = next_w
                            state["is_feint"] = random.random() < FEINT_CHANCE
                            state["just_safe_claimed"] = False
                            speed_scale = max(0.65, 1.0 - difficulty * 0.28)
                            w_time = max(
                                24, int(WARNING_TIME * next_w.warning_scale * speed_scale))
                            state["warning_timer"] = w_time
                            state["warning_max"] = w_time
                        else:
                            return_prob = RETURN_CHANCE + difficulty * 0.14
                            if random.random() < return_prob and state["battery"] >= 40.0:
                                w = state["current_watcher"]
                                state["next_watcher"] = w
                                state["is_feint"] = False
                                state["just_safe_claimed"] = False
                                state["current_watcher"] = NONE
                                w_time = max(22, int(35 * w.warning_scale))
                                state["warning_timer"] = w_time
                                state["warning_max"] = w_time
                            else:
                                state["current_watcher"] = NONE
                                state["caught_frames"] = 0
                                min_wait = max(
                                    45, int(NONE.min_time * (1.0 - difficulty * 0.32)))
                                max_wait = max(
                                    90, int(NONE.max_time * (1.0 - difficulty * 0.35)))
                                state["watch_timer"] = random.randint(
                                    min_wait, max_wait)

            # --- 充電・発熱・高熱ブースト・スコア ---
            is_heat_boost = is_charging and state["heat"] >= HEAT_BOOST_THRESHOLD
            is_turbo = state["event_name"] == "TURBO"

            if is_charging:
                mult = 2.0 if is_heat_boost else 1.0
                if is_turbo:
                    mult *= 1.5
                state["battery"] += CHARGE_SPEED * \
                    (1.6 if is_heat_boost else 1.0) * (1.5 if is_turbo else 1.0)
                state["score"] += SCORE_PER_FRAME * mult
                state["heat"] += HEAT_RISE_RATE * (1.2 if is_turbo else 1.0)

                if state["heat"] >= 100.0:
                    state["heat"] = 100.0
                    state["overheat_timer"] = OVERHEAT_LOCK_TIME
                    state["combo"] = 0
                    play_sound(assets, "overheat")
                    add_popup(state, "オーバーヒート!", 110, 220, COLOR_ORANGE)
            else:
                state["battery"] -= DISCHARGE_SPEED * (1.0 + difficulty * 0.2)
                cool = HEAT_COOL_RATE * (1.2 if not state["is_hiding"] else 0.7)
                state["heat"] = max(0.0, state["heat"] - cool)

            # --- パーティクル生成（充電スパーク・発熱湯気） ---
            particles = state["particles"]
            if is_charging and random.random() < (0.7 if is_heat_boost else 0.45):
                particles.append({
                    "type": "spark",
                    "x": random.randint(60, 180),
                    "y": random.randint(270, 360),
                    "vx": random.uniform(-2.8, 2.8),
                    "vy": random.uniform(-3.5, -0.5),
                    "size": random.uniform(2.5, 5.0 if is_heat_boost else 4.0),
                    "life": 14,
                    "max_life": 14,
                })
            if (state["heat"] > 70 or state["overheat_timer"] > 0) and random.random() < 0.35:
                particles.append({
                    "type": "steam",
                    "x": random.randint(85, 165),
                    "y": 260,
                    "vx": random.uniform(-0.5, 0.5),
                    "vy": random.uniform(-2.0, -0.8),
                    "size": random.uniform(6, 12),
                    "life": 28,
                    "max_life": 28,
                })
            for p in particles:
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["life"] -= 1
                if p["type"] == "steam":
                    p["size"] += 0.2
            state["particles"] = [p for p in particles if p["life"] > 0]

            # --- ポップアップ更新 ---
            for pop in state["popups"]:
                pop["y"] -= 0.9
                pop["life"] -= 1
            state["popups"] = [pop for pop in state["popups"] if pop["life"] > 0]

            # --- バレ判定 ---
            w = state["current_watcher"]
            clock_str = format_clock(state["play_frames"])
            if w.out_frames > 0:
                if state["prev_charging"] != is_charging:
                    state["caught_frames"] += w.out_frames * \
                        0.6  # 2回カチカチしたらアウト！
                    add_popup(state, "ｶﾁｯ! (ヤバい!)", 180, 230, COLOR_RED)

                caught = is_charging if state["mode"] == "SIMPLE" else (
                    not state["is_hiding"])
                if caught:
                    state["caught_frames"] += 1
                else:
                    # 0に即リセットせず、少しずつ引く（連打すると溜まってバレる）
                    state["caught_frames"] = max(
                        0.0, state["caught_frames"] - 0.30)

                # ← ★判定も if caught: の外に出す（ｶﾁｯ!だけで即アウトにできる）
                if state["caught_frames"] >= w.out_frames:
                    state["game_state"] = "LOSE"
                    state["combo"] = 0
                    play_sound(assets, "gameover")
                    save_game_data(state["high_score"], state["tutorial_done"])
                    state["lose_reason"] = (
                        f"{clock_str} 先生に見つかった！「何してるんだ！」"
                        if w == TEACHER
                        else f"{clock_str} 委員長に通報された！「盗電は校則違反よ！」"
                    )
            else:
                state["caught_frames"] = 0

            # 前フレームの状態を最後に保存
            state["prev_hiding"] = state["is_hiding"]
            state["prev_charging"] = is_charging

            state["battery"] = max(0.0, min(100.0, state["battery"]))

            if int(state["score"]) > state["high_score"]:
                state["high_score"] = int(state["score"])

            if state["battery"] <= 0 and state["game_state"] == "PLAY":
                state["game_state"] = "LOSE"
                play_sound(assets, "gameover")
                save_game_data(state["high_score"], state["tutorial_done"])
                state["lose_reason"] = f"{clock_str} バッテリー切れ...（電源OFF）"

        # --- 描画処理 ---
        if assets["bg"]:
            screen.blit(assets["bg"], (0, 0))
        else:
            screen.fill((25, 55, 35))

        # 停電イベント中は画面を暗くする
        if state.get("event_name") == "BLACKOUT" and state["game_state"] == "PLAY":
            dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            dark.fill((15, 18, 35, 120))
            screen.blit(dark, (0, 0))

        if state["game_state"] == "TUTORIAL":
            draw_tutorial_screen(screen, assets, state["tutorial_step"])
        elif state["game_state"] == "TITLE":
            draw_title_screen(screen, assets, state, BTN_SIMPLE, BTN_REAL)
        else:
            if state["game_state"] == "PLAY" and state["warning_timer"] > 0:
                progress = state["warning_timer"] / max(1, state["warning_max"])
                draw_warning_effect(screen, assets, progress)

            w = state["current_watcher"]
            if w.image:
                screen.blit(w.image, (430, 90))
            elif w != NONE:
                pygame.draw.rect(screen, (220, 40, 40),
                                 (460, 110, 170, 270), border_radius=10)
                screen.blit(assets["font_big"].render(
                    w.name, True, COLOR_WHITE), (475, 130))

            shake_x = random.randint(-3, 3) if is_charging else 0
            shake_y = random.randint(-2, 2) if is_charging else 0
            phone_img = assets["electlom_on"] if is_charging else assets["electlom_off"]
            if phone_img:
                screen.blit(phone_img, (40 + shake_x, 250 + shake_y))
            else:
                pygame.draw.rect(
                    screen, (40, 40, 40), (50 + shake_x, 270 + shake_y, 120, 120), border_radius=8
                )

            draw_particles(screen, state.get("particles", []))
            draw_popups(screen, assets, state.get("popups", []))
            if state["game_state"] == "PLAY" and state["current_watcher"].out_frames > 0:
                draw_danger_flash(
                    screen, state["caught_frames"] / state["current_watcher"].out_frames)

            draw_ui(screen, assets, state, BTN_RETRY, BTN_BACK_TITLE)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()

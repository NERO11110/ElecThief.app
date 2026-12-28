import random
import sys
import pygame
from settings import (
    WIDTH, HEIGHT, FPS, TITLE,
    INITIAL_BATTERY, CHARGE_SPEED, DISCHARGE_SPEED, SCORE_PER_FRAME,
    HEAT_RISE_RATE, HEAT_COOL_RATE, OVERHEAT_LOCK_TIME,
    WARNING_TIME, FEINT_CHANCE, RETURN_CHANCE, COLOR_WHITE
)
from assets import load_all_assets, load_save_data, save_game_data, play_sound
from entities import create_watchers
from ui import (
    draw_warning_effect,
    draw_particles,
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
            "watch_timer": 150,
            "warning_timer": 0,
            "is_feint": False,
            "is_hiding": False,
            "prev_hiding": False,
            "hide_anim": 0.0,
            "particles": [],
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
            # --- ノート隠蔽アニメーション & SE ---
            if state["is_hiding"] and not state["prev_hiding"]:
                play_sound(assets, "hide")
            state["prev_hiding"] = state["is_hiding"]
            target_anim = 1.0 if state["is_hiding"] else 0.0
            state["hide_anim"] += (target_anim - state["hide_anim"]) * 0.28

            # --- オーバーヒート冷却タイマー ---
            if state["overheat_timer"] > 0:
                state["overheat_timer"] -= 1

            # --- 予兆中の足音・警告SE ---
            if state["warning_timer"] > 0 and state["warning_timer"] % 18 == 0:
                play_sound(assets, "footstep")
            if state["warning_timer"] == 20 and not state["is_feint"]:
                play_sound(assets, "warning")

            # --- 見回りの切り替え（予兆・フェイント・二段構え） ---
            if state["warning_timer"] > 0:
                state["warning_timer"] -= 1
                if state["warning_timer"] == 0:
                    if state["is_feint"]:
                        state["is_feint"] = False
                        state["next_watcher"] = None
                        state["watch_timer"] = random.randint(60, 120)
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
                        state["next_watcher"] = TEACHER if random.random(
                        ) < 0.7 else CHAIRMAN
                        state["is_feint"] = random.random() < FEINT_CHANCE
                        state["warning_timer"] = WARNING_TIME
                    else:
                        if random.random() < RETURN_CHANCE and state["battery"] >= 40.0:
                            state["next_watcher"] = state["current_watcher"]
                            state["is_feint"] = False
                            state["current_watcher"] = NONE
                            state["warning_timer"] = 35
                        else:
                            state["current_watcher"] = NONE
                            state["caught_frames"] = 0
                            state["watch_timer"] = random.randint(
                                NONE.min_time, NONE.max_time)

            # --- 充電・発熱・スコア ---
            if is_charging:
                state["battery"] += CHARGE_SPEED
                state["score"] += SCORE_PER_FRAME
                state["heat"] += HEAT_RISE_RATE

                if state["heat"] >= 100.0:
                    state["heat"] = 100.0
                    state["overheat_timer"] = OVERHEAT_LOCK_TIME
                    play_sound(assets, "overheat")
            else:
                state["battery"] -= DISCHARGE_SPEED
                cool = HEAT_COOL_RATE * (1.2 if not state["is_hiding"] else 0.7)
                state["heat"] = max(0.0, state["heat"] - cool)

            # --- パーティクル生成（充電スパーク・発熱湯気） ---
            particles = state["particles"]
            if is_charging and random.random() < 0.45:
                particles.append({
                    "type": "spark",
                    "x": random.randint(60, 180),
                    "y": random.randint(270, 360),
                    "vx": random.uniform(-2.2, 2.2),
                    "vy": random.uniform(-3.0, -0.5),
                    "size": random.uniform(2, 4.5),
                    "life": 14,
                    "max_life": 14,
                })
            if (state["heat"] > 75 or state["overheat_timer"] > 0) and random.random() < 0.35:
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

            # --- バレ判定 ---
            w = state["current_watcher"]
            if w.out_frames > 0:
                if state["mode"] == "SIMPLE":
                    if is_charging:
                        state["caught_frames"] += 1
                        if state["caught_frames"] >= w.out_frames:
                            state["game_state"] = "LOSE"
                            play_sound(assets, "gameover")
                            save_game_data(
                                state["high_score"], state["tutorial_done"])
                            state["lose_reason"] = (
                                "先生に見つかった！「何してるんだ！」"
                                if w == TEACHER
                                else "委員長に通報された！「盗電は校則違反よ！」"
                            )
                else:
                    if not state["is_hiding"]:
                        state["caught_frames"] += 1
                        if state["caught_frames"] >= w.out_frames:
                            state["game_state"] = "LOSE"
                            play_sound(assets, "gameover")
                            save_game_data(
                                state["high_score"], state["tutorial_done"])
                            state["lose_reason"] = (
                                "先生に見つかった！「何してるんだ！」"
                                if w == TEACHER
                                else "委員長に通報された！「盗電は校則違反よ！」"
                            )
                    else:
                        state["caught_frames"] = 0
            else:
                state["caught_frames"] = 0

            state["battery"] = max(0.0, min(100.0, state["battery"]))

            if int(state["score"]) > state["high_score"]:
                state["high_score"] = int(state["score"])

            if state["battery"] <= 0 and state["game_state"] == "PLAY":
                state["game_state"] = "LOSE"
                play_sound(assets, "gameover")
                save_game_data(state["high_score"], state["tutorial_done"])
                state["lose_reason"] = "バッテリー切れ...（電源OFF）"

        # --- 描画処理 ---
        if assets["bg"]:
            screen.blit(assets["bg"], (0, 0))
        else:
            screen.fill((25, 55, 35))

        if state["game_state"] == "TUTORIAL":
            draw_tutorial_screen(screen, assets, state["tutorial_step"])
        elif state["game_state"] == "TITLE":
            draw_title_screen(screen, assets, state, BTN_SIMPLE, BTN_REAL)
        else:
            if state["game_state"] == "PLAY" and state["warning_timer"] > 0:
                progress = state["warning_timer"] / WARNING_TIME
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
            if state["game_state"] == "PLAY" and state["current_watcher"].out_frames > 0:
                draw_danger_flash(
                    screen, state["caught_frames"] / state["current_watcher"].out_frames)

            draw_ui(screen, assets, state, BTN_RETRY, BTN_BACK_TITLE)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()

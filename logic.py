import random
from settings import (
    CHARGE_SPEED, DISCHARGE_SPEED, SCORE_PER_FRAME,
    HEAT_BOOST_THRESHOLD, HEAT_RISE_RATE, HEAT_COOL_RATE, OVERHEAT_LOCK_TIME,
    WARNING_TIME, JUST_SAFE_FRAMES, JUST_SAFE_BONUS,
    FEINT_CHANCE, RETURN_CHANCE,
    PHASE_DURATION, PHASE_BONUS, EVENT_CHANCE, EVENT_DURATION,
    HITSTOP_FRAMES,
    COLOR_YELLOW, COLOR_CYAN, COLOR_PURPLE, COLOR_ORANGE, COLOR_RED,
    RECORD_NAMES, format_clock,
)
from models import (
    EventType, GameContext, GameMode, Particle, ScreenState,
    Watcher, WatcherKind,
)
from assets import Assets, save_game_data


class GameLogic:
    def __init__(self, assets: Assets, watchers: dict[WatcherKind, Watcher]) -> None:
        self.assets = assets
        self.watchers = watchers
        self.none_w = watchers[WatcherKind.NONE]
        self.teacher_w = watchers[WatcherKind.TEACHER]
        self.chairman_w = watchers[WatcherKind.CHAIRMAN]

    def unlock_record(self, ctx: GameContext, rid: str) -> None:
        if rid in ctx.save.records:
            return
        ctx.save.records.append(rid)
        save_game_data(ctx.save)
        name = RECORD_NAMES.get(rid, rid)
        ctx.add_popup(f"違反達成: {name}!", 170, 120, COLOR_YELLOW)
        self.assets.play("bonus")

    def turn_page(self, ctx: GameContext) -> None:
        if ctx.mode is not GameMode.REAL or not ctx.is_hiding or ctx.hitstop_timer > 0:
            return
        ctx.suspicion = max(0.0, ctx.suspicion - 40.0)
        ctx.page_turns += 1
        self.assets.play("page")
        ctx.add_popup("ﾍﾟﾗｯ!", 90, 230, COLOR_CYAN)
        if ctx.page_turns >= 5:
            self.unlock_record(ctx, "page_5")

    def update(self, ctx: GameContext, wants_charge: bool, wants_hide: bool) -> None:
        # 入力状態の反映
        if ctx.screen is ScreenState.PLAY and ctx.mode is GameMode.REAL and ctx.hitstop_timer == 0:
            ctx.is_hiding = wants_hide
        elif ctx.hitstop_timer == 0:
            ctx.is_hiding = False

        ctx.is_charging = (
            ctx.screen is ScreenState.PLAY
            and ctx.hitstop_timer == 0
            and wants_charge
            and not ctx.is_hiding
            and ctx.overheat_timer == 0
        )

        if ctx.screen is not ScreenState.PLAY:
            return

        # ヒットストップ中
        if ctx.hitstop_timer > 0:
            ctx.hitstop_timer -= 1
            if ctx.hitstop_timer == 0:
                ctx.screen = ScreenState.LOSE
                ctx.lose_reason = ctx.pending_lose_reason
                self.unlock_record(ctx, "first_fail")
                save_game_data(ctx.save)
            return

        ctx.play_frames += 1
        difficulty = min(1.0, ctx.phase_level * 0.14 + ctx.score / 25000.0)

        if ctx.phase_level >= 4:
            self.unlock_record(ctx, "reach_1800")

        self._update_phase_and_events(ctx)
        self._update_hide_and_overheat(ctx)
        self._update_just_safe(ctx)
        self._update_watcher(ctx, difficulty)
        self._update_charge_and_heat(ctx, difficulty)
        self._update_particles_and_popups(ctx)
        self._check_caught_and_battery(ctx)

        ctx.prev_hiding = ctx.is_hiding
        ctx.prev_charging = ctx.is_charging
        ctx.battery = max(0.0, min(100.0, ctx.battery))
        if int(ctx.score) > ctx.save.high_score:
            ctx.save.high_score = int(ctx.score)

    def _update_phase_and_events(self, ctx: GameContext) -> None:
        new_phase = ctx.play_frames // PHASE_DURATION
        if new_phase > ctx.phase_level:
            ctx.phase_level = new_phase
            ctx.score += PHASE_BONUS
            ctx.heat = max(0.0, ctx.heat - 35.0)
            self.assets.play("chime")
            clock_str = format_clock(ctx.play_frames)
            ctx.add_popup(f"{clock_str} 突破! +{PHASE_BONUS}",
                          230, 145, COLOR_CYAN)

            if ctx.event_timer == 0 and random.random() < EVENT_CHANCE + 0.15:
                ctx.event_type = random.choice(
                    [EventType.BLACKOUT, EventType.TURBO, EventType.NOISY_HALL]
                )
                ctx.event_timer = EVENT_DURATION
                if ctx.event_type is EventType.BLACKOUT:
                    ctx.blackout_clean = True
                    ctx.current_watcher = self.none_w
                    ctx.warning_timer = 0
                    ctx.next_watcher = None
                    ctx.add_popup("停電! 今のうちに充電!", 210, 185, COLOR_PURPLE)
                elif ctx.event_type is EventType.TURBO:
                    ctx.add_popup("急速充電タイム!", 240, 185, COLOR_ORANGE)
                else:
                    ctx.add_popup("廊下が騒がしい! 音に注意!", 195, 185, COLOR_CYAN)

        if ctx.event_timer > 0:
            if ctx.event_type is EventType.BLACKOUT and not ctx.is_charging:
                ctx.blackout_clean = False
            if ctx.event_type is EventType.NOISY_HALL:
                if ctx.play_frames % 28 == 0 and random.random() < 0.7:
                    self.assets.play("student_step")
                    ctx.add_popup("ﾀｯﾀｯ…(生徒)", 500, 160 +
                                  random.randint(-20, 20), COLOR_CYAN)

            ctx.event_timer -= 1
            if ctx.event_timer == 0:
                if ctx.event_type is EventType.BLACKOUT and ctx.blackout_clean:
                    self.unlock_record(ctx, "blackout_hero")
                ctx.event_type = EventType.NONE

    def _update_hide_and_overheat(self, ctx: GameContext) -> None:
        if ctx.is_hiding and not ctx.prev_hiding:
            self.assets.play("hide")
        target = 1.0 if ctx.is_hiding else 0.0
        ctx.hide_anim += (target - ctx.hide_anim) * 0.28

        if ctx.overheat_timer > 0:
            ctx.overheat_timer -= 1

    def _update_just_safe(self, ctx: GameContext) -> None:
        if not (
            0 < ctx.warning_timer <= JUST_SAFE_FRAMES
            and not ctx.is_feint
            and not ctx.just_safe_claimed
        ):
            return
        stopped_just_in_time = (
            (ctx.mode is GameMode.SIMPLE and ctx.prev_charging and not ctx.is_charging)
            or (ctx.mode is GameMode.REAL and ctx.is_hiding and not ctx.prev_hiding)
        )
        if stopped_just_in_time:
            ctx.combo += 1
            ctx.just_safe_claimed = True
            bonus = int(JUST_SAFE_BONUS * (1.0 + (ctx.combo - 1) * 0.5))
            ctx.score += bonus
            self.assets.play("bonus")
            label = f"セーフ! +{bonus}" if ctx.combo == 1 else f"{ctx.combo}コンボ! +{bonus}"
            ctx.add_popup(label, 180, 210, COLOR_YELLOW)
            if ctx.combo >= 3:
                self.unlock_record(ctx, "combo_3")

    def _update_watcher(self, ctx: GameContext, difficulty: float) -> None:
        if ctx.warning_timer > 0 and ctx.warning_timer % 18 == 0:
            self.assets.play("footstep")
        if ctx.warning_timer == max(10, int(ctx.warning_max * 0.36)) and not ctx.is_feint:
            self.assets.play("warning")

        if ctx.event_type is EventType.BLACKOUT:
            return

        if ctx.warning_timer > 0:
            ctx.warning_timer -= 1
            if ctx.warning_timer == 0:
                ctx.just_safe_claimed = False
                if ctx.is_feint:
                    ctx.is_feint = False
                    ctx.next_watcher = None
                    ctx.watch_timer = random.randint(55, 110)
                else:
                    ctx.current_watcher = ctx.next_watcher or self.none_w
                    ctx.next_watcher = None
                    ctx.caught_frames = 0.0
                    w = ctx.current_watcher
                    ctx.watch_timer = random.randint(w.min_time, w.max_time)
            return

        ctx.watch_timer -= 1
        if ctx.watch_timer > 0:
            return

        if ctx.current_watcher.kind is WatcherKind.NONE:
            chairman_prob = 0.28 + difficulty * 0.32
            next_w = self.chairman_w if random.random() < chairman_prob else self.teacher_w
            ctx.next_watcher = next_w
            ctx.is_feint = random.random() < FEINT_CHANCE
            ctx.just_safe_claimed = False
            speed_scale = max(0.65, 1.0 - difficulty * 0.28)
            w_time = max(
                24, int(WARNING_TIME * next_w.warning_scale * speed_scale))
            ctx.warning_timer = w_time
            ctx.warning_max = w_time
        else:
            return_prob = RETURN_CHANCE + difficulty * 0.14
            if random.random() < return_prob and ctx.battery >= 40.0:
                w = ctx.current_watcher
                ctx.next_watcher = w
                ctx.is_feint = False
                ctx.just_safe_claimed = False
                ctx.current_watcher = self.none_w
                w_time = max(22, int(35 * w.warning_scale))
                ctx.warning_timer = w_time
                ctx.warning_max = w_time
            else:
                ctx.current_watcher = self.none_w
                ctx.caught_frames = 0.0
                min_wait = max(45, int(self.none_w.min_time *
                               (1.0 - difficulty * 0.32)))
                max_wait = max(90, int(self.none_w.max_time *
                               (1.0 - difficulty * 0.35)))
                ctx.watch_timer = random.randint(min_wait, max_wait)

    def _update_charge_and_heat(self, ctx: GameContext, difficulty: float) -> None:
        is_heat_boost = ctx.is_charging and ctx.heat >= HEAT_BOOST_THRESHOLD
        is_turbo = ctx.event_type is EventType.TURBO

        if is_heat_boost:
            ctx.heat_boost_frames += 1
            if ctx.heat_boost_frames >= 600:
                self.unlock_record(ctx, "heat_10s")

        if ctx.is_charging:
            mult = (2.0 if is_heat_boost else 1.0) * (1.5 if is_turbo else 1.0)
            ctx.battery += CHARGE_SPEED * \
                (1.6 if is_heat_boost else 1.0) * (1.5 if is_turbo else 1.0)
            ctx.score += SCORE_PER_FRAME * mult
            ctx.heat += HEAT_RISE_RATE * (1.2 if is_turbo else 1.0)

            if ctx.heat >= 100.0:
                ctx.heat = 100.0
                ctx.overheat_timer = OVERHEAT_LOCK_TIME
                ctx.combo = 0
                self.assets.play("overheat")
                ctx.add_popup("オーバーヒート!", 110, 220, COLOR_ORANGE)
        else:
            ctx.battery -= DISCHARGE_SPEED * (1.0 + difficulty * 0.2)
            cool = HEAT_COOL_RATE * (1.2 if not ctx.is_hiding else 0.7)
            ctx.heat = max(0.0, ctx.heat - cool)

        # パーティクル生成
        if ctx.is_charging and random.random() < (0.7 if is_heat_boost else 0.45):
            ctx.particles.append(Particle(
                kind="spark",
                x=random.randint(60, 180),
                y=random.randint(270, 360),
                vx=random.uniform(-2.8, 2.8),
                vy=random.uniform(-3.5, -0.5),
                size=random.uniform(2.5, 5.0 if is_heat_boost else 4.0),
                life=14,
                max_life=14,
            ))
        if (ctx.heat > 70 or ctx.overheat_timer > 0) and random.random() < 0.35:
            ctx.particles.append(Particle(
                kind="steam",
                x=random.randint(85, 165),
                y=260,
                vx=random.uniform(-0.5, 0.5),
                vy=random.uniform(-2.0, -0.8),
                size=random.uniform(6, 12),
                life=28,
                max_life=28,
            ))

    def _update_particles_and_popups(self, ctx: GameContext) -> None:
        for p in ctx.particles:
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            if p.kind == "steam":
                p.size += 0.2
        ctx.particles = [p for p in ctx.particles if p.life > 0]

        for pop in ctx.popups:
            pop.y -= 0.9
            pop.life -= 1
        ctx.popups = [pop for pop in ctx.popups if pop.life > 0]

    def _trigger_lose(self, ctx: GameContext, reason: str) -> None:
        ctx.hitstop_timer = HITSTOP_FRAMES
        ctx.combo = 0
        self.assets.play("gameover")
        ctx.pending_lose_reason = reason

    def _check_caught_and_battery(self, ctx: GameContext) -> None:
        w = ctx.current_watcher
        clock_str = format_clock(ctx.play_frames)
        if w.out_frames > 0:
            if ctx.prev_charging != ctx.is_charging:
                ctx.caught_frames += w.out_frames * 0.6
                ctx.add_popup("ｶﾁｯ! (ヤバい!)", 180, 230, COLOR_RED)

            caught = ctx.is_charging if ctx.mode is GameMode.SIMPLE else (
                not ctx.is_hiding)
            if caught:
                ctx.caught_frames += 1
            else:
                ctx.caught_frames = max(0.0, ctx.caught_frames - 0.30)

            reason = ""
            if ctx.mode is GameMode.REAL and ctx.is_hiding:
                ctx.suspicion = min(100.0, ctx.suspicion + 0.38)
                if ctx.suspicion >= 100.0:
                    ctx.caught_frames = w.out_frames
                    reason = f"{clock_str} 同じページばっかり見て怪しまれた！"
            else:
                ctx.suspicion = max(0.0, ctx.suspicion - 0.8)

            if ctx.caught_frames >= w.out_frames:
                default_reason = (
                    f"{clock_str} 先生に見つかった！「何してるんだ！」"
                    if w.kind is WatcherKind.TEACHER
                    else f"{clock_str} 委員長に通報された！「盗電は校則違反よ！」"
                )
                self._trigger_lose(ctx, reason or default_reason)
                return
        else:
            ctx.caught_frames = 0.0
            ctx.suspicion = max(0.0, ctx.suspicion - 1.2)

        if ctx.battery <= 0 and ctx.hitstop_timer == 0:
            self._trigger_lose(ctx, f"{clock_str} バッテリー切れ...（電源OFF）")

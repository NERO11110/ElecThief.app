import sys
import pygame
from settings import WIDTH, HEIGHT, FPS, TITLE
from models import GameContext, GameMode, ScreenState, WatcherKind, create_watchers
from assets import Assets, load_save_data, save_game_data
from logic import GameLogic
from ui import BTN_SIMPLE, BTN_REAL, BTN_RETRY, BTN_BACK_TITLE, render_frame


class GameApp:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()

        self.assets = Assets.load()
        self.watchers = create_watchers(self.assets.images)
        self.logic = GameLogic(self.assets, self.watchers)

        save = load_save_data()
        initial_screen = ScreenState.TITLE if save.tutorial_done else ScreenState.TUTORIAL
        self.ctx = GameContext(
            mode=GameMode.SIMPLE,
            screen=initial_screen,
            save=save,
            current_watcher=self.watchers[WatcherKind.NONE],
        )

    def start_game(self, mode: GameMode) -> None:
        self.ctx = GameContext(
            mode=mode,
            screen=ScreenState.PLAY,
            save=self.ctx.save,
            current_watcher=self.watchers[WatcherKind.NONE],
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            save_game_data(self.ctx.save)
            pygame.quit()
            sys.exit()

        screen = self.ctx.screen
        if screen is ScreenState.TUTORIAL:
            if (
                (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
                or (event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN))
            ):
                if self.ctx.tutorial_step < 2:
                    self.ctx.tutorial_step += 1
                else:
                    self.ctx.save.tutorial_done = True
                    save_game_data(self.ctx.save)
                    self.ctx.screen = ScreenState.TITLE

        elif screen is ScreenState.RECORDS:
            if (
                (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
                or (event.type == pygame.KEYDOWN and event.key in (pygame.K_a, pygame.K_ESCAPE, pygame.K_t))
            ):
                self.ctx.screen = ScreenState.TITLE

        elif screen is ScreenState.TITLE:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if BTN_SIMPLE.collidepoint(event.pos):
                    self.start_game(GameMode.SIMPLE)
                elif BTN_REAL.collidepoint(event.pos):
                    self.start_game(GameMode.REAL)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    self.start_game(GameMode.SIMPLE)
                elif event.key == pygame.K_2:
                    self.start_game(GameMode.REAL)
                elif event.key == pygame.K_h:
                    self.ctx.tutorial_step = 0
                    self.ctx.screen = ScreenState.TUTORIAL
                elif event.key == pygame.K_a:
                    self.ctx.screen = ScreenState.RECORDS

        elif screen is ScreenState.PLAY:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                self.logic.turn_page(self.ctx)

        elif screen is ScreenState.LOSE:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_r, pygame.K_SPACE):
                    self.start_game(self.ctx.mode)
                elif event.key == pygame.K_t:
                    self.ctx.screen = ScreenState.TITLE
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if BTN_BACK_TITLE.collidepoint(event.pos):
                    self.ctx.screen = ScreenState.TITLE
                elif BTN_RETRY.collidepoint(event.pos):
                    self.start_game(self.ctx.mode)

    def run(self) -> None:
        while True:
            for event in pygame.event.get():
                self.handle_event(event)

            keys = pygame.key.get_pressed()
            mouse = pygame.mouse.get_pressed()
            wants_charge = mouse[0] or keys[pygame.K_SPACE]
            wants_hide = mouse[2] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

            self.logic.update(self.ctx, wants_charge, wants_hide)
            render_frame(self.screen, self.assets, self.ctx)

            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    GameApp().run()

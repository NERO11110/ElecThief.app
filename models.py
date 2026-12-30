from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import pygame
from settings import (
    INITIAL_BATTERY, WARNING_TIME,
    COLOR_GREEN, COLOR_YELLOW, COLOR_RED,
)


class ScreenState(Enum):
    TUTORIAL = "TUTORIAL"
    TITLE = "TITLE"
    PLAY = "PLAY"
    LOSE = "LOSE"
    RECORDS = "RECORDS"


class GameMode(Enum):
    SIMPLE = "SIMPLE"
    REAL = "REAL"

    @property
    def label(self) -> str:
        return "シンプル版" if self is GameMode.SIMPLE else "リアル版"


class EventType(Enum):
    NONE = ""
    BLACKOUT = "BLACKOUT"
    TURBO = "TURBO"
    NOISY_HALL = "NOISY_HALL"


class WatcherKind(Enum):
    NONE = "NONE"
    TEACHER = "TEACHER"
    CHAIRMAN = "CHAIRMAN"


@dataclass(frozen=True)
class Watcher:
    kind: WatcherKind
    label: str
    text_color: tuple[int, int, int]
    out_frames: int
    min_time: int
    max_time: int
    warning_scale: float = 1.0
    image: Optional[pygame.Surface] = None


def create_watchers(images: dict[str, Optional[pygame.Surface]]) -> dict[WatcherKind, Watcher]:
    return {
        WatcherKind.NONE: Watcher(
            kind=WatcherKind.NONE,
            label="充電しろ！",
            text_color=COLOR_GREEN,
            out_frames=0,
            min_time=75,
            max_time=190,
            warning_scale=1.0,
        ),
        WatcherKind.TEACHER: Watcher(
            kind=WatcherKind.TEACHER,
            label="学年主任が来た！（長居するぞ）",
            text_color=COLOR_YELLOW,
            out_frames=20,
            min_time=100,
            max_time=165,
            warning_scale=1.0,
            image=images.get("teacher"),
        ),
        WatcherKind.CHAIRMAN: Watcher(
            kind=WatcherKind.CHAIRMAN,
            label="風紀委員長！一瞬でバレるぞ！",
            text_color=COLOR_RED,
            out_frames=15,
            min_time=55,
            max_time=95,
            warning_scale=0.68,
            image=images.get("chairman"),
        ),
    }


@dataclass
class Particle:
    kind: str  # "spark" | "steam"
    x: float
    y: float
    vx: float
    vy: float
    size: float
    life: int
    max_life: int


@dataclass
class Popup:
    text: str
    x: float
    y: float
    color: tuple[int, int, int]
    life: int = 50
    max_life: int = 50


@dataclass
class SaveData:
    high_score: int = 0
    tutorial_done: bool = False
    records: list[str] = field(default_factory=list)


@dataclass
class GameContext:
    """1ゲームセッションの動的な状態をすべて保持"""
    mode: GameMode
    screen: ScreenState
    save: SaveData
    current_watcher: Watcher
    tutorial_step: int = 0

    battery: float = INITIAL_BATTERY
    heat: float = 0.0
    overheat_timer: int = 0
    caught_frames: float = 0.0
    suspicion: float = 0.0
    hitstop_timer: int = 0
    pending_lose_reason: str = ""
    lose_reason: str = ""
    score: float = 0.0

    next_watcher: Optional[Watcher] = None
    watch_timer: int = 140
    warning_timer: int = 0
    warning_max: int = WARNING_TIME
    is_feint: bool = False

    is_hiding: bool = False
    prev_hiding: bool = False
    is_charging: bool = False
    prev_charging: bool = False
    hide_anim: float = 0.0

    combo: int = 0
    just_safe_claimed: bool = False
    play_frames: int = 0
    phase_level: int = 0

    event_type: EventType = EventType.NONE
    event_timer: int = 0
    heat_boost_frames: int = 0
    page_turns: int = 0
    blackout_clean: bool = False

    particles: list[Particle] = field(default_factory=list)
    popups: list[Popup] = field(default_factory=list)

    def add_popup(self, text: str, x: float, y: float, color: tuple[int, int, int]) -> None:
        self.popups.append(Popup(text=text, x=x, y=y, color=color))

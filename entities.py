from dataclasses import dataclass
from typing import Optional
import pygame
from settings import COLOR_GREEN, COLOR_YELLOW, COLOR_RED


@dataclass
class Watcher:
    name: str
    label: str
    text_color: tuple
    out_frames: int          # 出現中に何フレームでアウトか（0なら安全）
    min_time: int            # 滞在時間の最小（フレーム）
    max_time: int            # 滞在時間の最大（フレーム）
    warning_scale: float = 1.0  # 予兆時間の倍率（小さいほど速く来る）
    image: Optional[pygame.Surface] = None


def create_watchers(assets: dict) -> dict:
    return {
        "NONE": Watcher(
            name="NONE",
            label="充電しろ！",
            text_color=COLOR_GREEN,
            out_frames=0,
            min_time=75,
            max_time=190,
            warning_scale=1.0,
        ),
        "TEACHER": Watcher(
            name="TEACHER",
            label="学年主任が来た！（長居するぞ）",
            text_color=COLOR_YELLOW,
            out_frames=20,
            min_time=100,
            max_time=165,
            warning_scale=1.0,
            image=assets["teacher"],
        ),
        "CHAIRMAN": Watcher(
            name="CHAIRMAN",
            label="風紀委員長！一瞬でバレるぞ！",
            text_color=COLOR_RED,
            out_frames=15,
            min_time=55,
            max_time=95,
            warning_scale=0.68,
            image=assets["chairman"],
        ),
    }

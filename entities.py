from dataclasses import dataclass
from typing import Optional
import pygame
from settings import COLOR_GREEN, COLOR_YELLOW, COLOR_RED

@dataclass
class Watcher:
    name: str
    label: str
    text_color: tuple
    out_frames: int          # 出現中に何フレーム充電したらアウトか（0なら安全）
    min_time: int            # 滞在時間の最小（フレーム）
    max_time: int            # 滞在時間の最大（フレーム）
    image: Optional[pygame.Surface] = None

def create_watchers(assets: dict) -> dict:
    return {
        "NONE": Watcher(
            name="NONE",
            label="充電しろ！",
            text_color=COLOR_GREEN,
            out_frames=0,
            min_time=80,
            max_time=210,
        ),
        "TEACHER": Watcher(
            name="TEACHER",
            label="学年主任が来た！",
            text_color=COLOR_YELLOW,
            out_frames=15,
            min_time=95,
            max_time=155,
            image=assets["teacher"],
        ),
        "CHAIRMAN": Watcher(
            name="CHAIRMAN",
            label="風紀委員長が見回りに来た！",
            text_color=COLOR_RED,
            out_frames=20,
            min_time=70,
            max_time=130,
            image=assets["chairman"],
        ),
    }

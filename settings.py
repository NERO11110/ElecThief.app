# 画面設定
WIDTH, HEIGHT = 700, 450
FPS = 60
TITLE = "放課後！教室でばれずに盗電ゲーム"

# ファイルパス
IMAGE_DIR = "image"
SAVE_FILE = "save.json"

# ゲームバランス
INITIAL_BATTERY = 100.0
CHARGE_SPEED = 0.45
DISCHARGE_SPEED = 0.35
SCORE_PER_FRAME = 2.0

# 高熱ブースト & 発熱（オーバーヒート）設定
HEAT_BOOST_THRESHOLD = 70.0
HEAT_RISE_RATE = 0.50
HEAT_COOL_RATE = 0.65
OVERHEAT_LOCK_TIME = 150

# 予兆・フェイント・ギリギリ回避設定
WARNING_TIME = 55
JUST_SAFE_FRAMES = 18
JUST_SAFE_BONUS = 200
FEINT_CHANCE = 0.25
RETURN_CHANCE = 0.22

# 放課後の時刻（フェーズ進行）設定
PHASE_DURATION = 1800  # 30秒(60fps*30)ごとに30分進む
PHASE_BONUS = 500
START_HOUR = 16

# 特殊イベント設定
EVENT_CHANCE = 0.28
EVENT_DURATION = 420

# ヒットストップ時間
HITSTOP_FRAMES = 22

# 色定義（ポップ＆コミック調）
COLOR_WHITE = (255, 253, 245)
COLOR_INK = (43, 45, 66)
COLOR_CREAM = (255, 248, 225)
COLOR_GREEN = (46, 213, 115)
COLOR_YELLOW = (255, 209, 102)
COLOR_ORANGE = (255, 138, 91)
COLOR_RED = (255, 71, 87)
COLOR_CYAN = (72, 219, 251)
COLOR_PURPLE = (162, 155, 254)
COLOR_GRAY = (140, 145, 165)
COLOR_DARK = (65, 68, 92)

# 称号リスト（スコアの低い順）
TITLES: list[tuple[int, str]] = [
    (0, "見習い盗電師"),
    (1500, "放課後のコンセント泥棒"),
    (4000, "校内の電力泥棒"),
    (8000, "変電所の支配者"),
    (15000, "学校の発電所"),
    (30000, "高専の伝説・発電神"),
]

# 校則違反リスト（ミニ実績）
RECORDS_DEF: list[tuple[str, str, str]] = [
    ("first_fail", "初犯", "はじめてゲームオーバーになる"),
    ("combo_3", "ギリギリ常習犯", "1プレイで3コンボを達成する"),
    ("reach_1800", "放課後の発電神", "18:00まで生き残る"),
    ("heat_10s", "熱血ダイバー", "高熱ブーストを合計10秒維持"),
    ("page_5", "完璧なカモフラージュ", "リアル版で5回ページをめくる"),
    ("blackout_hero", "停電の闇商人", "停電中に一度も止めずに乗り切る"),
]

RECORD_NAMES: dict[str, str] = {rid: name for rid, name, _ in RECORDS_DEF}


def get_title_by_score(score: int) -> str:
    current = TITLES[0][1]
    for threshold, name in TITLES:
        if score >= threshold:
            current = name
    return current


def format_clock(phase_frames: int) -> str:
    """経過フレームから放課後の時刻 (例: 16:30) を返す"""
    total_half_hours = phase_frames // PHASE_DURATION
    minutes = (total_half_hours % 2) * 30
    hour = START_HOUR + (total_half_hours // 2)
    return f"{hour}:{minutes:02d}"

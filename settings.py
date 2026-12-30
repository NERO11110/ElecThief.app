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
HEAT_BOOST_THRESHOLD = 70.0  # この温度以上で充電速度・スコア2倍
HEAT_RISE_RATE = 0.50        # 充電中の発熱スピード
HEAT_COOL_RATE = 0.65        # 待機中の冷却スピード
OVERHEAT_LOCK_TIME = 150     # オーバーヒートで充電不可になる時間（フレーム）

# 予兆・フェイント・ギリギリ回避設定
WARNING_TIME = 55            # 基本の予兆時間（フレーム）
JUST_SAFE_FRAMES = 18        # 見回り出現前の何フレーム以内にやめたらギリギリ回避か
JUST_SAFE_BONUS = 200        # ギリギリ回避の基本ボーナス
FEINT_CHANCE = 0.25          # 接近しても通り過ぎる確率 (25%)
RETURN_CHANCE = 0.22         # 帰った直後に戻ってくる（二段構え）確率 (22%)

# 放課後の時刻（フェーズ進行）設定
PHASE_DURATION = 1800        # 30秒(60fps*30)ごとに時計が30分進む
PHASE_BONUS = 500            # 時刻突破ボーナス
START_HOUR = 16              # 16:00スタート

# 特殊イベント設定
EVENT_CHANCE = 0.28          # 時刻が進むたびなどに発生する確率
EVENT_DURATION = 420         # 約7秒間

# 色定義（ポップ＆コミック調）
COLOR_WHITE = (255, 253, 245)   # 温かみのあるオフホワイト
COLOR_INK = (43, 45, 66)        # フチ線・影用の濃いネイビー
COLOR_CREAM = (255, 248, 225)   # UIカード背景
COLOR_GREEN = (46, 213, 115)    # ポップなグリーン
COLOR_YELLOW = (255, 209, 102)  # マスタード寄りのイエロー
COLOR_ORANGE = (255, 138, 91)   # 明るいオレンジ
COLOR_RED = (255, 71, 87)       # ポップなコーラルレッド
COLOR_CYAN = (72, 219, 251)     # 称号・隠し表示用のシアン
COLOR_PURPLE = (162, 155, 254)  # イベント・フィーバー用
COLOR_GRAY = (140, 145, 165)
COLOR_DARK = (65, 68, 92)       # ゲージの空背景

# 称号リスト（スコアの低い順）
TITLES = [
    (0, "見習い盗電師"),
    (1500, "放課後のコンセント泥棒"),
    (4000, "校内の電力泥棒"),
    (8000, "変電所の支配者"),
    (15000, "学校の発電所"),
    (30000, "高専の伝説・発電神"),
]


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

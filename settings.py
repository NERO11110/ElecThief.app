# 画面設定
WIDTH, HEIGHT = 700, 450
FPS = 60
TITLE = "放課後！教室でばれずに盗電ゲーム"

# ファイルパス
IMAGE_DIR = "image"
SAVE_FILE = "save.json"

# ゲームバランス
INITIAL_BATTERY = 70.0
CHARGE_SPEED = 0.35
DISCHARGE_SPEED = 0.40
SCORE_PER_FRAME = 2.0

# 発熱（オーバーヒート）設定
HEAT_RISE_RATE = 0.50       # 充電中の発熱スピード
HEAT_COOL_RATE = 0.65       # 待機中の冷却スピード
OVERHEAT_LOCK_TIME = 150    # オーバーヒートで充電不可になる時間（フレーム）

# 予兆・フェイント設定
WARNING_TIME = 55           # 予兆時間（フレーム）
FEINT_CHANCE = 0.25         # 接近しても通り過ぎる確率 (25%)
RETURN_CHANCE = 0.22        # 帰った直後に戻ってくる（二段構え）確率 (22%)

# 色定義（ポップ＆コミック調）
COLOR_WHITE = (255, 253, 245)   # 温かみのあるオフホワイト
COLOR_INK = (43, 45, 66)        # フチ線・影用の濃いネイビー
COLOR_CREAM = (255, 248, 225)   # UIカード背景
COLOR_GREEN = (46, 213, 115)    # ポップなグリーン
COLOR_YELLOW = (255, 209, 102)  # マスタード寄りのイエロー
COLOR_ORANGE = (255, 138, 91)   # 明るいオレンジ
COLOR_RED = (255, 71, 87)       # ポップなコーラルレッド
COLOR_CYAN = (72, 219, 251)     # 称号・隠し表示用のシアン
COLOR_GRAY = (140, 145, 165)
COLOR_DARK = (65, 68, 92)       # ゲージの空背景

# 称号リスト（スコアの低い順）
TITLES = [
    (0, "見習い盗電師"),
    (1500, "放課後のコンセント泥棒"),
    (4000, "校内の電力泥棒"),
    (8000, "変電所の支配者"),
    (15000, "学校の発電所"),
]

def get_title_by_score(score: int) -> str:
    current = TITLES[0][1]
    for threshold, name in TITLES:
        if score >= threshold:
            current = name
    return current

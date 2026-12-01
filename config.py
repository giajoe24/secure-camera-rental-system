# 設定

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "camera_rental.sqlite3"
LOG_PATH = BASE_DIR / "logs" / "camera_rental.log"
EXPORT_DIR = BASE_DIR / "exports"   # Excel の保存先

# ---- 動かし方 ----
USE_HARDWARE = True     # False にすると PC で試せる(社員証とロックはテスト用ウィンドウのボタンで代わりにする)

CAMERA_NAME = "セキュアカメラ"
ITEM_NAME = "鍵"        # 貸し出すもの(カメラが入った棚の鍵)。画面の「○○を借りる」「○○を取り出して」に使う

# 貸出時間の選択肢(分)
RENTAL_MINUTES = [15, 30, 60, 120, 240, 480]

# 電磁ロック
LOCK_GPIO_PIN = 18        # BCM 番号
LOCK_ACTIVE_HIGH = True   # Low で動くリレーなら False

# 解錠パルス(実機では 2ms で外れたので 5ms にしている)
UNLOCK_PULSE_COUNT = 1
UNLOCK_PULSE_ON_SECONDS = 0.005
UNLOCK_PULSE_OFF_SECONDS = 0.2    # 2回以上出すときの間隔

# LE-53 のマイクロスイッチ(COM → GND、NO → この GPIO、外付け 10kΩ でプルアップ)
LOCK_SWITCH_GPIO_PIN = 23

# カードリーダー
CARD_READER_PATH = "usb"
CARD_TARGETS = ["212F", "106A", "106B"]  # FeliCa / Type A / Type B

# 待ち時間(秒)。MTG では 10〜30 秒で、実機で確かめてから決めることになった
CARD_WAIT_SECONDS = 30        # 社員証をかざすのを待つ
IDLE_SECONDS = 30             # 操作がないとホームに戻る
UNLOCK_WAIT_SECONDS = 30   # 解錠してからロックが開けられるのを待つ(過ぎたら取り消し)
UNLOCKED_WARN_SECONDS = 60  # ロックが開いたままこれだけたったら警告を出す
DONE_SCREEN_SECONDS = 5       # 完了画面を出しておく

# 画面(7インチ 800×480 のタッチモニター)
FULLSCREEN = True         # PC で試すときは False(Esc でも解除できる)

# ログファイル(容量がいっぱいにならないよう、1MB ごとに分けて 5 つまで残す)
LOG_FILE_BYTES = 1_000_000
LOG_FILE_COUNT = 5

# ---- 追加機能の設定 ----
# ブザー・暗証番号・エラーを試す は、使わないとき False にできる

# 日をまたぐ貸出(出張など)(long_rental.py)
LONG_RENTAL_MAX_DAYS = 31    # 何日先まで借りられるか
LONG_RENTAL_DEFAULT_HOUR = 17  # はじめに出しておく返却時刻(明日の○時)

# 返却予定の延長(extend.py)
EXTEND_MINUTES = [15, 30, 60, 120]

# DB を1日1回バックアップ(backup.py)
BACKUP_DIR = BASE_DIR / "backups"
BACKUP_KEEP_DAYS = 31        # 記録は最低1か月残す決まりなので、それより長く

# 管理画面(admin_screen.py)
ADMIN_IDLE_SECONDS = 120     # 管理画面は入力に時間がかかるので、ホームに戻るまでを長くする
USE_ADMIN_PIN = True         # 管理画面に入るとき、社員証のあとに暗証番号も入れる(admin_pin.py)
ADMIN_PIN_DIGITS = 4
# 容量と DB の見張り(storage_check.py)
LOW_SPACE_MB = 500           # SD カードの空きがこれより少なくなったら警告
EXPORT_KEEP_DAYS = 31        # exports/ の日時入りファイルを何日残すか

USE_BUZZER = True            # ブザー(buzzer.py)。他励式の圧電ブザー
BUZZER_GPIO_PIN = 17         # GPIO17 → 1kΩ → ブザー → GND
BUZZER_HZ = 4000             # 鳴らす高さ。ブザーの共振周波数にすると一番大きい(check_buzzer.py で聞き比べる)
BUZZER_ON_CARD = True        # 社員証を読んだら ピッ
BUZZER_OVERDUE_EVERY_SECONDS = 60   # 期限切れのとき、何秒ごとに ピッピッ と鳴らすか

USE_ERROR_TEST = True        # 「エラーを試す」(error_test.py)。本番で使わないなら False

# PC で試すときの待ち時間(30 秒・60 秒待たなくても、取り消しと警告を試せるように)
PC_UNLOCK_WAIT_SECONDS = 5
PC_UNLOCKED_WARN_SECONDS = 10

if not USE_HARDWARE:
    FULLSCREEN = False   # PC ではウィンドウで出す
    UNLOCK_WAIT_SECONDS = PC_UNLOCK_WAIT_SECONDS
    UNLOCKED_WARN_SECONDS = PC_UNLOCKED_WARN_SECONDS

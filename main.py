# 起動(本番)
#   python main.py
# 本物のカードリーダー・ロック・ブザーを使う。PC で試すとき・エラーを試すときは tools/dev.py:
#   python -m tools.dev            PC で試す(機器の代わりのウィンドウが出る)
#   python -m tools.dev --hardware 実機で、「エラーを試す」ウィンドウを出して動かす

import logging
from logging.handlers import RotatingFileHandler

import config
from core import export
from core.card_reader import NfcCardReader
from core.db import Database
from core.lock import GpioLock
from features import admin_log
from features import admin_pin
from features import admin_screen
from features import backup
from features import buzzer
from features import buzzer_volume
from features import events
from features import registration_request
from features import storage_check
from features import user_info
from ui.gui import App


def setup_log():
    # ログファイルは決まった大きさで分けて、古いものから消す(容量不足で止まらないように)
    config.LOG_PATH.parent.mkdir(exist_ok=True)
    file_handler = RotatingFileHandler(config.LOG_PATH, maxBytes=config.LOG_FILE_BYTES,
                                       backupCount=config.LOG_FILE_COUNT, encoding="utf-8")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(), file_handler],
    )


def prepare_database():
    # DB を開いて、テーブルと列をそろえる(ないものだけ作る)
    database = Database(config.DB_PATH)
    database.create_tables()
    admin_screen.create_admin_table(database)
    admin_pin.add_column(database)
    admin_log.create_table(database)
    registration_request.create_table(database)
    events.create_events_table(database)
    user_info.add_columns(database)
    buzzer_volume.create_table(database)
    buzzer_volume.load(database)   # 管理画面で選んだブザーの音量

    # 前回、解錠したまま止まっていたら取り消しにしておく
    unfinished = database.close_unfinished()
    if unfinished is not None:
        logging.warning("途中で止まっていた%sを取り消しました", unfinished["action"])
    export.update_excel(database)
    return database


def run_app(database, card_reader, lock, buzzer_device, before_start=None):
    # 画面を作って動かす。本番(下の main)と tools/dev.py の両方から呼ぶ
    # before_start: 画面を作ったあと、動かす前にすること(dev.py がテスト用ウィンドウを出すのに使う)
    app = App(database, card_reader, lock)

    # 追加機能: ブザー(期限切れのときに鳴らす)
    app.buzzer = buzzer_device
    if buzzer_device is not None:
        buzzer.start_overdue_beep(app)

    # 追加機能: DB のバックアップ(1 日 1 回)
    backup.start_daily_backup(app)

    # 追加機能: 期限切れをできごとに記録(1 分ごと)
    events.start_overdue_check(app)

    # 追加機能: 容量と DB の見張り(1 時間ごと)
    storage_check.start_watch(app)

    if before_start is not None:
        before_start(app)

    try:
        app.mainloop()
    finally:
        lock.close()  # 終わるときは必ず GPIO を OFF にする
        if app.buzzer is not None:
            app.buzzer.close()


def main():
    setup_log()
    logging.info("起動")
    database = prepare_database()

    card_reader = NfcCardReader(config.CARD_READER_PATH, config.CARD_TARGETS)
    lock = GpioLock(config.LOCK_GPIO_PIN, config.LOCK_ACTIVE_HIGH, config.LOCK_SWITCH_GPIO_PIN)
    buzzer_device = None
    if config.USE_BUZZER:
        buzzer_device = buzzer.GpioBuzzer(config.BUZZER_GPIO_PIN, config.BUZZER_HZ)

    run_app(database, card_reader, lock, buzzer_device)


if __name__ == "__main__":
    main()

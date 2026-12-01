# 起動
#   python main.py

import logging
from logging.handlers import RotatingFileHandler

import admin_log
import admin_pin
import admin_screen
import backup
import buzzer
import config
import error_test
import events
import export
import pc_test
import registration_request
import storage_check
import user_info
from card_reader import NfcCardReader
from db import Database
from gui import App
from lock import GpioLock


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


def main():
    setup_log()
    logging.info("起動")

    database = Database(config.DB_PATH)
    database.create_tables()
    admin_screen.create_admin_table(database)
    admin_pin.add_column(database)
    admin_log.create_table(database)
    registration_request.create_table(database)
    events.create_events_table(database)
    user_info.add_columns(database)

    # 前回、解錠したまま止まっていたら取り消しにしておく
    unfinished = database.close_unfinished()
    if unfinished is not None:
        logging.warning("途中で止まっていた%sを取り消しました", unfinished["action"])
    export.update_excel(database)

    if config.USE_HARDWARE:
        card_reader = NfcCardReader(config.CARD_READER_PATH, config.CARD_TARGETS)
        lock = GpioLock(config.LOCK_GPIO_PIN, config.LOCK_ACTIVE_HIGH, config.LOCK_SWITCH_GPIO_PIN)
    else:
        # PC で試すとき:機器の代わりを使い、操作用のテストウィンドウを出す
        card_reader = pc_test.PcCardReader()
        lock = pc_test.PcLock()

    # 追加機能: エラーを試す(本物の手前に、試す用の入口をはさむ)
    app_card_reader = card_reader
    app_lock = lock
    if config.USE_ERROR_TEST:
        app_card_reader, app_lock = error_test.install(database, card_reader, lock)

    app = App(database, app_card_reader, app_lock)

    # 追加機能: ブザー
    if config.USE_BUZZER:
        if config.USE_HARDWARE:
            app.buzzer = buzzer.GpioBuzzer(config.BUZZER_GPIO_PIN, config.BUZZER_HZ)
        else:
            app.buzzer = pc_test.PcBuzzer()
        buzzer.start_overdue_beep(app)

    if not config.USE_HARDWARE:
        pc_test.TestWindow(app, card_reader, lock)

    # 追加機能: エラーを試すウィンドウ(PC ではテスト用ウィンドウの下、実機では右上)
    if config.USE_ERROR_TEST:
        if config.USE_HARDWARE:
            error_test.ErrorTestWindow(app, "280x420-0+0")
        else:
            error_test.ErrorTestWindow(app, "280x420+1170+0")

    # 追加機能: DB のバックアップ
    backup.start_daily_backup(app)

    # 追加機能: 期限切れをできごとに記録(1 分ごと)
    events.start_overdue_check(app)

    # 追加機能: 容量と DB の見張り(1 時間ごと)
    storage_check.start_watch(app)

    try:
        app.mainloop()
    finally:
        lock.close()  # 終わるときは必ず GPIO を OFF にする
        if app.buzzer is not None:
            app.buzzer.close()


if __name__ == "__main__":
    main()

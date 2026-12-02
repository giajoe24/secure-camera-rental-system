# 試すときの起動(本番版には入れない)
#   python -m tools.dev             PC で試す。機器の代わり(pc_test.py)と、操作用のテストウィンドウを出す
#   python -m tools.dev --hardware  実機で試す。本物の機器を使い、「エラーを試す」ウィンドウを出す
# どちらも「エラーを試す」ウィンドウ(error_test.py)が出る。中身は本番と同じ main.py の run_app で動かす。

import logging
import sys

import config
import main
from core.card_reader import NfcCardReader
from core.lock import GpioLock
from features import buzzer
from tools import error_test
from tools import pc_test

# PC で試すときの待ち時間(30 秒・60 秒待たなくても、取り消しと警告を試せるように)
PC_UNLOCK_WAIT_SECONDS = 5
PC_UNLOCKED_WARN_SECONDS = 10


def start():
    on_hardware = "--hardware" in sys.argv

    main.setup_log()
    if on_hardware:
        logging.info("起動(実機で試す)")
    else:
        logging.info("起動(PC で試す)")
        config.FULLSCREEN = False   # PC ではウィンドウで出す
        config.UNLOCK_WAIT_SECONDS = PC_UNLOCK_WAIT_SECONDS
        config.UNLOCKED_WARN_SECONDS = PC_UNLOCKED_WARN_SECONDS

    database = main.prepare_database()

    if on_hardware:
        card_reader = NfcCardReader(config.CARD_READER_PATH, config.CARD_TARGETS)
        lock = GpioLock(config.LOCK_GPIO_PIN, config.LOCK_ACTIVE_HIGH, config.LOCK_SWITCH_GPIO_PIN)
        buzzer_device = None
        if config.USE_BUZZER:
            buzzer_device = buzzer.GpioBuzzer(config.BUZZER_GPIO_PIN, config.BUZZER_HZ)
    else:
        card_reader = pc_test.PcCardReader()
        lock = pc_test.PcLock()
        buzzer_device = pc_test.PcBuzzer()

    # エラーを試す:本物との間に、試す用の部品をはさむ
    app_card_reader, app_lock = error_test.install(database, card_reader, lock)

    def before_start(app):
        if on_hardware:
            error_test.ErrorTestWindow(app, "280x420-0+0")       # 実機:画面の右上
        else:
            pc_test.TestWindow(app, card_reader, lock)            # テスト用ウィンドウは本物(はさむ前)を操作する
            error_test.ErrorTestWindow(app, "280x420+1170+0")    # テスト用ウィンドウの右

    main.run_app(database, app_card_reader, app_lock, buzzer_device, before_start)


if __name__ == "__main__":
    start()

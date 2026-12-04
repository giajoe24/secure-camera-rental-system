# 追加機能: ブザー(config.USE_BUZZER)
# 他励式の圧電ブザー。配線は GPIO17 → 1kΩ → ブザー → GND。
# 他励式は電圧をかけるだけでは鳴らない。PWM(1 秒に BUZZER_HZ 回 ON/OFF する)で鳴らす。
# 鳴らすとき
#   社員証を読んだ   ピッ(1 回)                    BUZZER_ON_CARD
#   閉め忘れの警告   ピッピッ(2 回)
#   期限切れ         BUZZER_OVERDUE_EVERY_SECONDS 秒ごとに ピッピッ
#   不正な開放       ロックが閉まるまで ピー・ピー と鳴り続ける
# ピッ・ピッピッ は別のスレッドで鳴らす(画面の処理と関係なく、決めた長さで鳴る)。
#   前は app.after で予約していたが、社員証を読んだすぐあとに重い画面(暗証番号など)を作ると、
#   その間「ON」が後回しになり、「OFF」の時刻だけは来てしまうので、ほとんど鳴らなかった。
# 鳴り続ける(不正な開放)は app.after で ON/OFF をくり返す。

import logging
import threading
import time
from datetime import datetime

import config
from core.db import parse_time

log = logging.getLogger(__name__)

BEEP_MS = 500          # ピッ 1 回の長さ(0.25 秒では短くて気づきにくかったので 0.5 秒)
BEEP_GAP_MS = 700      # ピッピッ の間隔(鳴り始めから次の鳴り始めまで)

# 音量。圧電ブザーは PWM の ON の割合(デューティー比)が 50% のとき一番大きく、減らすと小さくなる。
# 50% より大きくしても大きくはならない(ON と OFF の差が一番大きいのが 50%)
VOLUME_DUTY = {"大": 0.5, "中": 0.15, "小": 0.03}
ALARM_ON_MS = 500      # 鳴り続けるときの ピー の長さ
ALARM_OFF_MS = 500     # 鳴り続けるときの 休み


class GpioBuzzer:
    def __init__(self, pin, hz):
        self.device = None
        try:
            from gpiozero import PWMOutputDevice
            self.device = PWMOutputDevice(pin, frequency=hz, initial_value=0)
        except Exception:
            # ブザーがなくても貸出・返却はできるので続ける
            log.exception("ブザー(GPIO%s)が使えません", pin)

    def on(self):
        if self.device is not None:
            self.device.value = VOLUME_DUTY.get(config.BUZZER_VOLUME, 0.5)

    def off(self):
        if self.device is not None:
            self.device.value = 0

    def close(self):
        if self.device is not None:
            self.device.off()
            self.device.close()


def beep(app, times=1):
    # ピッ を times 回。別のスレッドで鳴らすので、すぐ戻る(画面は止まらない)
    if app.buzzer is None:
        return
    threading.Thread(target=play_beeps, args=(app.buzzer, times), daemon=True).start()


def play_beeps(buzzer_device, times):
    for i in range(times):
        if i > 0:
            time.sleep((BEEP_GAP_MS - BEEP_MS) / 1000)
        buzzer_device.on()
        time.sleep(BEEP_MS / 1000)
        buzzer_device.off()


def card_read(app):
    # 社員証が読めたとき(screens.py の ScanScreen から呼ぶ)
    if config.BUZZER_ON_CARD:
        beep(app, 1)


# ---- 鳴り続ける(不正な開放) ----

alarm_job = None   # 次の ON/OFF の予約。None なら鳴っていない


def start_alarm(app):
    if app.buzzer is None or alarm_job is not None:
        return
    log.info("ブザーを鳴らし続けます")
    alarm_step(app, True)


def alarm_step(app, sound):
    global alarm_job
    if sound:
        app.buzzer.on()
        alarm_job = app.after(ALARM_ON_MS, lambda: alarm_step(app, False))
    else:
        app.buzzer.off()
        alarm_job = app.after(ALARM_OFF_MS, lambda: alarm_step(app, True))


def stop_alarm(app):
    global alarm_job
    if alarm_job is None:
        return
    app.after_cancel(alarm_job)
    alarm_job = None
    app.buzzer.off()
    log.info("ブザーを止めました")


# ---- 期限切れ ----

def is_overdue(database, now):
    rental = database.current_rental()
    return rental is not None and parse_time(rental["due_at"]) < now


def start_overdue_beep(app):
    # main.py から呼ぶ。貸出中で返却予定を過ぎていたら ピッピッ。決まった間隔で確かめる
    try:
        if is_overdue(app.database, datetime.now()):
            beep(app, 2)
    except Exception:
        log.exception("期限切れのブザーでエラー")
    app.after(config.BUZZER_OVERDUE_EVERY_SECONDS * 1000, lambda: start_overdue_beep(app))

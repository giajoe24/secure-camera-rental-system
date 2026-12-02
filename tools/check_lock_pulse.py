# 電磁ロックをパルスで外せるか試す(パルスは config.py の UNLOCK_PULSE_...)
#   python -m tools.check_lock_pulse(フォルダ secure-camera-rental-system の中で)

import time

import config

print(f"GPIO{config.LOCK_GPIO_PIN} に ON {config.UNLOCK_PULSE_ON_SECONDS * 1000}ms のパルスを 1 回出します。")
if input("よければ y を入力: ").strip() != "y":
    raise SystemExit

try:
    from gpiozero import DigitalOutputDevice
    output = DigitalOutputDevice(config.LOCK_GPIO_PIN, active_high=config.LOCK_ACTIVE_HIGH, initial_value=False)
except Exception as e:
    print("GPIO が使えません:", e)
    raise SystemExit(1)

try:
    output.on()
    time.sleep(config.UNLOCK_PULSE_ON_SECONDS)
    output.off()
finally:
    output.off()
    output.close()

print("終わり。ラッチが外れたか確認してください。")

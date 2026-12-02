# ブザーが鳴るか、どの高さが一番大きいかを試す(main.py は止めてから使う)
#   python -m tools.check_buzzer(フォルダ secure-camera-rental-system の中で)
# 2000Hz から 4500Hz まで、順に 1 秒ずつ鳴らす。一番大きく聞こえた高さを config.py の BUZZER_HZ に入れる。

import time

import config

FREQUENCIES = [2000, 2500, 3000, 3500, 4000, 4500]

print(f"GPIO{config.BUZZER_GPIO_PIN} のブザーを、{FREQUENCIES} Hz の順に 1 秒ずつ鳴らします。")
if input("よければ y を入力: ").strip() != "y":
    raise SystemExit

try:
    from gpiozero import PWMOutputDevice
    output = PWMOutputDevice(config.BUZZER_GPIO_PIN, initial_value=0)
except Exception as e:
    print("GPIO が使えません:", e)
    raise SystemExit(1)

try:
    for hz in FREQUENCIES:
        print(f"{hz} Hz")
        output.frequency = hz
        output.value = 0.5
        time.sleep(1)
        output.value = 0
        time.sleep(0.5)
finally:
    output.off()
    output.close()

print(f"終わり。今の設定は BUZZER_HZ = {config.BUZZER_HZ} です。")

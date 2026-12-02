# 追加機能: 管理者の暗証番号(config.USE_ADMIN_PIN)
# 管理画面に入るには、管理者の社員証 + 暗証番号(4 桁)の両方が要る。
# 社員証を拾った人だけでは入れないようにするため。
#   ・暗証番号は admins テーブルの pin_hash に入れる(番号そのままではなく、ハッシュにして入れる)
#   ・まだ決めていない管理者は、最初に入ったときに決める(2 回入れる)
#   ・3 回まちがえたらホームに戻して、できごとに記録する。続けて 5 分は、その社員証では入れない
#     (社員証をかざし直せば何回でも試せる、ということにならないように)
#   ・「0000」「1234」のような、かんたんすぎる番号は決められない

import hashlib
import hmac
import logging
import os
import time

import customtkinter

import config
from features import events
from core.db import RentalError
from ui.gui_parts import ERROR_TEXT_COLOR, SUB_TEXT_COLOR, TEXT_COLOR, Screen, make_font, make_label
from ui.keyboard import DELETE_ALL, DELETE_ONE, NumberPad

log = logging.getLogger(__name__)

MAX_MISTAKES = 3
LOCK_SECONDS = 5 * 60     # 3 回まちがえたら、この秒数は入れない
HASH_ROUNDS = 100_000     # ハッシュを何回くり返すか(多いほど、総当たりで調べるのに時間がかかる)

# まちがえた回数と、入れなくなった時刻(user の id ごと)。アプリを再起動すると消える
mistake_counts = {}
locked_until = {}


# ---- DB ----

def add_column(database):
    # admins テーブルに pin_hash の列がなければ足す(main.py から呼ぶ)
    columns = [row["name"] for row in database.select_all("PRAGMA table_info(admins)")]
    if "pin_hash" not in columns:
        database.execute("ALTER TABLE admins ADD COLUMN pin_hash TEXT NOT NULL DEFAULT ''")
        log.info("admins に pin_hash(暗証番号)の列を足しました")


def make_hash(pin, salt):
    # pbkdf2_hmac: パスワードを保存するための標準のやり方(Python の標準ライブラリ)
    #   salt   : 人ごとにちがう、ランダムな値。同じ番号でも保存される値がちがうようにする
    #   ROUNDS : ハッシュを 10 万回くり返す。DB を盗まれても、0000〜9999 を全部試すのに時間がかかるようにする
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, HASH_ROUNDS).hex()


def has_pin(database, user):
    row = database.select_one("SELECT pin_hash FROM admins WHERE user_id = ?", (user["id"],))
    return row is not None and row["pin_hash"] != ""


def check_pin(database, user, pin):
    row = database.select_one("SELECT pin_hash FROM admins WHERE user_id = ?", (user["id"],))
    if row is None or row["pin_hash"] == "":
        return False
    saved = row["pin_hash"]
    if "$" not in saved:
        # 前のやり方(sha256 を 1 回だけ)で保存されている。合っていたら新しいやり方で保存し直す
        old = hashlib.sha256(f"{user['id']}:{pin}".encode()).hexdigest()
        if hmac.compare_digest(saved, old):
            set_pin(database, user, pin)
            return True
        return False
    salt_hex, hash_hex = saved.split("$")
    # compare_digest: 文字を 1 つずつ比べる時間で、どこまで合っているかが分からないようにする比べ方
    return hmac.compare_digest(hash_hex, make_hash(pin, bytes.fromhex(salt_hex)))


def set_pin(database, user, pin):
    salt = os.urandom(16)   # ランダムな 16 バイト
    saved = salt.hex() + "$" + make_hash(pin, salt)   # 「salt$ハッシュ」の形で保存する
    database.execute("UPDATE admins SET pin_hash = ? WHERE user_id = ?", (saved, user["id"]))


def is_easy_pin(pin):
    # 全部同じ数字(0000)や、1 ずつ増える・減る並び(1234、9876)はかんたんすぎるので使わせない
    if len(set(pin)) == 1:
        return True
    steps = [int(pin[i + 1]) - int(pin[i]) for i in range(len(pin) - 1)]
    return all(step == 1 for step in steps) or all(step == -1 for step in steps)


def check_locked(user, now=None):
    # 3 回まちがえて入れない間なら RentalError(管理者の社員証を読んだときに呼ぶ)
    if now is None:
        now = time.monotonic()
    until = locked_until.get(user["id"], 0)
    if now < until:
        minutes = int((until - now) // 60) + 1
        raise RentalError("しばらく入れません",
                          f"暗証番号を {MAX_MISTAKES} 回まちがえたので、あと {minutes} 分ほど待ってください。")


def count_mistake(user, now=None):
    # まちがえた回数を数える。MAX_MISTAKES 回になったら入れなくして True
    if now is None:
        now = time.monotonic()
    mistake_counts[user["id"]] = mistake_counts.get(user["id"], 0) + 1
    if mistake_counts[user["id"]] >= MAX_MISTAKES:
        mistake_counts[user["id"]] = 0
        locked_until[user["id"]] = now + LOCK_SECONDS
        return True
    return False


def forget_mistakes(user):
    mistake_counts.pop(user["id"], None)


def clear_pin(database, user):
    # 忘れたとき用。次に入るときに決め直す
    database.execute("UPDATE admins SET pin_hash = '' WHERE user_id = ?", (user["id"],))


# ---- 画面 ----

class PinScreen(Screen):
    # 左に説明と ●●○○、右に数字のボタン。4 桁押すと自動で確かめる
    # on_ok: 合っていたら(決め終わったら)呼ぶ
    def __init__(self, app, user, on_ok, steps, step_index):
        super().__init__(app)
        self.user = user
        self.on_ok = on_ok
        self.pin = ""
        self.first_pin = None   # 決めるときの 1 回目

        if has_pin(app.database, user):
            self.mode = "入れる"
            title = "暗証番号を入れてください"
            note = f"{user['name']} さん"
        else:
            self.mode = "決める"
            title = f"暗証番号({config.ADMIN_PIN_DIGITS} 桁)を決めてください"
            note = "次から、管理画面に入るときに使います。"

        self.show_steps(steps, step_index)
        self.add_left_button("◀ ホーム", app.go_home)

        row = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        row.pack(fill="both", expand=True)
        left = customtkinter.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True)

        self.title_label = make_label(left, title, 22, True)
        self.title_label.configure(wraplength=410)
        self.title_label.pack(anchor="w")
        self.note_label = make_label(left, note, color=SUB_TEXT_COLOR)
        self.note_label.configure(wraplength=410)
        self.note_label.pack(anchor="w", pady=(6, 0))
        self.dots_label = make_label(left, "", 40, True, TEXT_COLOR)
        self.dots_label.pack(anchor="w", pady=(16, 0))

        NumberPad(row, self.press, key_width=100).pack(side="right", anchor="n")
        self.show_dots()

    def show_dots(self):
        # 入れた数だけ ●、残りは ○(番号そのものは出さない)
        rest = config.ADMIN_PIN_DIGITS - len(self.pin)
        self.dots_label.configure(text="● " * len(self.pin) + "○ " * rest)

    def show_note(self, text, error=False):
        if error:
            self.note_label.configure(text=text, text_color=ERROR_TEXT_COLOR, font=make_font(17, True))
        else:
            self.note_label.configure(text=text, text_color=SUB_TEXT_COLOR, font=make_font(17))

    def press(self, key):
        if key == DELETE_ONE:
            self.pin = self.pin[:-1]
        elif key == DELETE_ALL:
            self.pin = ""
        elif len(self.pin) < config.ADMIN_PIN_DIGITS:
            self.pin += key
        self.show_dots()
        if len(self.pin) == config.ADMIN_PIN_DIGITS:
            # ●が全部そろったのを見せてから確かめる
            self.run_later(200, self.pin_entered)

    def pin_entered(self):
        pin = self.pin
        self.pin = ""
        self.show_dots()
        if self.mode == "入れる":
            self.check(pin)
        else:
            self.decide(pin)

    def check(self, pin):
        if check_pin(self.app.database, self.user, pin):
            log.info("暗証番号 OK: %s", self.user["employee_number"])
            forget_mistakes(self.user)
            self.on_ok(self.app)
            return
        log.info("暗証番号ちがい: %s", self.user["employee_number"])
        if count_mistake(self.user):
            events.add_event(self.app.database, events.ERROR,
                             f"管理者の暗証番号を {MAX_MISTAKES} 回まちがえた({self.user['name']} さんの社員証)")
            self.app.go_home()
            return
        rest = MAX_MISTAKES - mistake_counts[self.user["id"]]
        self.show_note(f"暗証番号がちがいます。あと {rest} 回まちがえると、しばらく入れなくなります。", error=True)

    def decide(self, pin):
        if self.first_pin is None:
            if is_easy_pin(pin):
                self.show_note("かんたんすぎる番号(0000、1234 など)は使えません。別の番号にしてください。", error=True)
                return
            self.first_pin = pin
            self.title_label.configure(text="確認のため、もう一度入れてください")
            self.show_note("")
            return
        if pin != self.first_pin:
            self.first_pin = None
            self.title_label.configure(text=f"暗証番号({config.ADMIN_PIN_DIGITS} 桁)を決めてください")
            self.show_note("1 回目とちがいました。最初から入れてください。", error=True)
            return
        set_pin(self.app.database, self.user, pin)
        log.info("暗証番号を決めた: %s", self.user["employee_number"])
        self.on_ok(self.app)

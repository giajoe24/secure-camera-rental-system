# エラーを試す(python -m tools.dev のとき使う。本番版には入れない)
# 本体とは別の小さいウィンドウ(ErrorTestWindow)で選ぶと、次の操作で 1 回だけ、わざとエラーを起こす。
# 実機でも PC でも使える。エラーの画面の確認や、お客さんへの説明に使う。
#
#   カードリーダーの故障  次に社員証を読むとき        → 「社員証を読み取れませんでした」
#   記録の失敗            次の「借りる」「返す」      → 「記録できませんでした」(ロックは開かない)
#   解錠の失敗            次の「借りる」「返す」      → 「ロックが開きませんでした」(記録は取り消し)
#   ロックが外れない      次の「借りる」「返す」      → パルスを出さない。待ち時間のあと取り消し
#   容量不足              すぐ                        → ホームに警告、できごとに記録
#   ブザー                すぐ                        → ピッピッ
#
# しくみ: 本物のカードリーダー・ロック・DB との間に「試す用」の部品をはさむ(dev.py が install を呼ぶ)。
# waiting に入っているエラーがあれば、本物を呼ぶ代わりにエラーを起こす。

import logging
import sqlite3

import customtkinter

from features import buzzer
from features import events
from features import storage_check
from core.card_reader import CardReaderError
from ui.gui_parts import BLUE, SUB_TEXT_COLOR, make_label, make_sub_button
from core.lock import LockError

log = logging.getLogger(__name__)

CARD = "カードリーダーの故障"
DB = "記録の失敗"
LOCK_ERROR = "解錠の失敗"
LOCK_STUCK = "ロックが外れない"

waiting = set()   # 起こす予定のエラー(1 回起こしたら消える)


def take(name):
    # name のエラーを起こす予定なら True(予定からは消す)
    if name in waiting:
        waiting.discard(name)
        log.info("(試す)%sを起こします", name)
        return True
    return False


class TestCardReader:
    def __init__(self, real):
        self.real = real

    def read_card(self, timeout, cancel_event):
        if take(CARD):
            raise CardReaderError("(試す)カードリーダーの故障")
        return self.real.read_card(timeout, cancel_event)


class TestLock:
    def __init__(self, real):
        self.real = real

    @property
    def ready(self):
        return self.real.ready

    def is_locked(self):
        return self.real.is_locked()

    def open(self):
        if take(LOCK_ERROR):
            raise LockError("(試す)解錠の失敗")
        if take(LOCK_STUCK):
            log.info("(試す)解錠パルスを出しません")
            return
        self.real.open()

    def close(self):
        self.real.close()


def install(database, card_reader, lock):
    # dev.py から呼ぶ。試す用の部品をはさんだカードリーダーとロックを返す
    real_start = database.start

    def start(*args, **kwargs):
        if take(DB):
            raise sqlite3.OperationalError("(試す)記録の失敗")
        return real_start(*args, **kwargs)

    database.start = start
    return TestCardReader(card_reader), TestLock(lock)


class ErrorTestWindow(customtkinter.CTkToplevel):
    # 本体の画面とは別の、小さいウィンドウ(管理画面には入れない)
    # 本体の上にいつも出しておき、「たたむ」で小さくできる
    def __init__(self, app, place):
        super().__init__(app)
        self.app = app
        self.title("エラーを試す")
        self.geometry(place)
        self.attributes("-topmost", True)   # 全画面の本体より上に出す

        top = customtkinter.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(8, 4))
        make_label(top, "エラーを試す", 16, True).pack(side="left")
        self.fold_button = make_sub_button(top, "たたむ", self.fold, width=80, height=36)
        self.fold_button.pack(side="right")

        self.body = customtkinter.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=10)
        make_label(self.body, "押すと、次の操作で 1 回だけ起きます", 13, color=SUB_TEXT_COLOR).pack(anchor="w")
        items = [
            (CARD, lambda: self.arm(CARD)),
            (DB, lambda: self.arm(DB)),
            (LOCK_ERROR, lambda: self.arm(LOCK_ERROR)),
            (LOCK_STUCK, lambda: self.arm(LOCK_STUCK)),
            ("容量不足にする", self.pretend_low_space),
            ("ブザーを鳴らす", lambda: buzzer.beep(app, 2)),
            ("全部取り消す", self.clear),
        ]
        for text, command in items:
            make_sub_button(self.body, text, command, width=250, height=40).pack(pady=3)
        self.state_label = make_label(self.body, "", 13, True, BLUE)
        self.state_label.configure(wraplength=250, justify="left")
        self.state_label.pack(anchor="w", pady=(8, 0))
        self.show_state()

    def fold(self):
        if self.body.winfo_manager() == "":
            self.body.pack(fill="both", expand=True, padx=10)
            self.fold_button.configure(text="たたむ")
        else:
            self.body.pack_forget()
            self.fold_button.configure(text="ひらく")

    def show_state(self):
        lines = []
        if waiting:
            lines.append("起こす予定: " + "、".join(sorted(waiting)))
        if storage_check.low_space:
            lines.append("容量不足の表示中")
        if not lines:
            lines.append("予定なし")
        self.state_label.configure(text="\n".join(lines))
        self.after(500, self.show_state)   # 起きたら予定から消えるので、0.5 秒ごとに出し直す

    def arm(self, name):
        waiting.add(name)
        log.info("(試す)%sを予定しました", name)

    def pretend_low_space(self):
        if not storage_check.low_space:
            storage_check.low_space = True
            events.add_event(self.app.database, events.LOW_SPACE, "(試す)容量不足にしました")
            self.app.go_home()   # ホームの警告を出し直す

    def clear(self):
        waiting.clear()
        if storage_check.low_space:
            storage_check.low_space = False
            self.app.go_home()

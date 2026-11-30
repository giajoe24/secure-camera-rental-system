# 追加機能: エラーを試す(config.USE_ERROR_TEST)
# 管理メニューの「エラーを試す」で選ぶと、次の操作で 1 回だけ、わざとエラーを起こす。
# 実機でも PC でも使える。エラーの画面の確認や、お客さんへの説明に使う。
# (本番で使わないときは config.USE_ERROR_TEST = False にする)
#
#   カードリーダーの故障  次に社員証を読むとき        → 「社員証を読み取れませんでした」
#   記録の失敗            次の「借りる」「返す」      → 「記録できませんでした」(ロックは開かない)
#   解錠の失敗            次の「借りる」「返す」      → 「ロックが開きませんでした」(記録は取り消し)
#   ロックが外れない      次の「借りる」「返す」      → パルスを出さない。待ち時間のあと取り消し
#   容量不足              すぐ                        → ホームに警告、できごとに記録
#   ブザー                すぐ                        → ピッピッ
#
# しくみ: 本物のカードリーダー・ロック・DB の手前に「試す用」の入口をはさむ(main.py の install)。
# waiting に入っているエラーがあれば、本物を呼ぶ代わりにエラーを起こす。

import logging
import sqlite3

import customtkinter

import buzzer
import config
import events
import storage_check
from card_reader import CardReaderError
from gui_parts import BLUE, ERROR_TEXT_COLOR, Screen, make_font, make_label, make_sub_button
from lock import LockError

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
    # main.py から呼ぶ。試す用の入口をはさんだカードリーダーとロックを返す
    real_start = database.start

    def start(*args, **kwargs):
        if take(DB):
            raise sqlite3.OperationalError("(試す)記録の失敗")
        return real_start(*args, **kwargs)

    database.start = start
    return TestCardReader(card_reader), TestLock(lock)


class ErrorTestScreen(Screen):
    idle_seconds = config.ADMIN_IDLE_SECONDS

    def __init__(self, app, back, message=None):
        super().__init__(app)
        self.back = back
        self.show_title("エラーを試す", message or "選ぶと、次の操作で 1 回だけエラーが起きます。")
        self.add_left_button("◀ メニュー", lambda: back(app))
        self.add_right_button("ホームで試す", app.go_home)

        buttons = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        buttons.pack(fill="x")
        buttons.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        items = [
            (CARD, lambda: self.arm(CARD, "次に社員証をかざしたときに起きます。")),
            (DB, lambda: self.arm(DB, "次に「借りる」「返す」を押したときに起きます。")),
            (LOCK_ERROR, lambda: self.arm(LOCK_ERROR, "次に「借りる」「返す」を押したときに起きます。")),
            (LOCK_STUCK, lambda: self.arm(LOCK_STUCK, "次に「借りる」「返す」を押すと、ロックが外れず取り消しになります。")),
            ("容量不足", self.pretend_low_space),
            ("ブザーを鳴らす", lambda: buzzer.beep(app, 2)),
        ]
        for i, (text, command) in enumerate(items):
            button = make_sub_button(buttons, text, command, height=60)
            button.configure(font=make_font(18, True))
            button.grid(row=i // 3, column=i % 3, sticky="ew", padx=6, pady=6)

        if waiting:
            text = "起こす予定: " + "、".join(sorted(waiting))
            make_label(self.content_area, text, 17, True, BLUE).pack(anchor="w", pady=(10, 0))
            make_sub_button(self.content_area, "予定を全部取り消す", self.clear, width=240,
                            height=56).pack(anchor="w", pady=(6, 0))
        if storage_check.low_space:
            make_label(self.content_area, "いまは「容量不足」の表示中です(1 時間ごとの確認で元に戻ります)。", 16,
                       color=ERROR_TEXT_COLOR).pack(anchor="w", pady=(6, 0))

    def again(self, message):
        self.app.show(ErrorTestScreen, back=self.back, message=message)

    def arm(self, name, when):
        waiting.add(name)
        log.info("(試す)%sを予定しました", name)
        self.again(f"「{name}」を予定しました。{when}")

    def pretend_low_space(self):
        if not storage_check.low_space:
            storage_check.low_space = True
            events.add_event(self.app.database, events.LOW_SPACE, "(試す)容量不足にしました")
        self.again("「容量不足」にしました。ホームに警告が出ます。")

    def clear(self):
        waiting.clear()
        storage_check.low_space = False
        self.again("予定を全部取り消しました。")

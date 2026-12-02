# 追加機能: 利用登録の申請
# 登録されていない社員証をかざすと、エラー画面に「利用登録を申請する」が出る。
# 本人が社員番号・氏名・部署を入れて申請し、管理者が管理メニューの「登録の申請」で承認すると使えるようになる。
# 管理者がいなくても申請だけはできるので、管理者は空いたときにまとめて承認できる。
# 本人かどうかは、承認するときに管理者が本人と会って、顔と社員証を見比べて確かめる(運用で決める)。
#
# requests テーブル
#   status: 待ち / 承認 / 却下(行は消さず、決めたら status を変える)

import logging
from datetime import datetime

import customtkinter

from features import admin_log
import config
from features import user_info
from core.db import EMPLOYEE_NUMBER_DIGITS, TIME_FORMAT, RentalError, check_employee_number, normalize_card_id
from ui.gui_parts import (ERROR_TEXT_COLOR, GREEN_TAG, SUB_TEXT_COLOR, Screen, enable_drag_scroll, make_font, make_label,
                       make_main_button, make_sub_button, make_tag)
from ui.keyboard import TextField

log = logging.getLogger(__name__)

WAITING = "待ち"
APPROVED = "承認"
REJECTED = "却下"


# ---- DB ----

def create_table(database):
    database.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT NOT NULL,
            card_id TEXT NOT NULL,
            employee_number TEXT NOT NULL,
            name TEXT NOT NULL,
            department TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT '待ち',
            decided_at TEXT,
            admin_id INTEGER REFERENCES users (id)
        )
    """)


def add_request(database, card_id, employee_number, name, department="", now=None):
    # まちがいがあれば RentalError。社員番号は check_employee_number で 7 桁の数字にそろえる
    if now is None:
        now = datetime.now()
    card_id = normalize_card_id(card_id)
    employee_number = check_employee_number(employee_number)
    name = name.strip()
    if name == "":
        raise RentalError("申請できません", "氏名を入れてください。")
    if database.find_user_by_card(card_id) is not None:
        raise RentalError("申請できません", "この社員証はもう登録されています。")
    if database.select_one("SELECT 1 FROM users WHERE employee_number = ?", (employee_number,)) is not None:
        raise RentalError("申請できません", "この社員番号はもう登録されています。管理者に連絡してください。")
    if database.select_one("SELECT 1 FROM requests WHERE card_id = ? AND status = ?", (card_id, WAITING)) is not None:
        raise RentalError("申請できません", "この社員証はもう申請中です。管理者の承認を待ってください。")
    database.execute(
        "INSERT INTO requests (time, card_id, employee_number, name, department) VALUES (?, ?, ?, ?, ?)",
        (now.strftime(TIME_FORMAT), card_id, employee_number, name, department.strip()),
    )


def count_waiting(database):
    return database.select_one("SELECT COUNT(*) FROM requests WHERE status = ?", (WAITING,))[0]


def list_waiting(database):
    return database.select_all("SELECT * FROM requests WHERE status = ? ORDER BY id", (WAITING,))


def approve(database, request, admin, now=None):
    # 利用者として登録して、申請を「承認」にする
    if now is None:
        now = datetime.now()
    database.add_user(request["employee_number"], request["name"], request["card_id"])
    if request["department"] != "":
        user_info.set_department(database, database.find_user_by_card(request["card_id"]), request["department"])
    decide(database, request, APPROVED, admin, now)


def reject(database, request, admin, now=None):
    if now is None:
        now = datetime.now()
    decide(database, request, REJECTED, admin, now)


def decide(database, request, status, admin, now):
    database.execute("UPDATE requests SET status = ?, decided_at = ?, admin_id = ? WHERE id = ?",
                     (status, now.strftime(TIME_FORMAT), admin["id"], request["id"]))


# ---- 画面 ----

class RequestScreen(Screen):
    # 申請する人が入れる画面(管理者でなくても使う)
    idle_seconds = config.ADMIN_IDLE_SECONDS   # 入力に時間がかかるので、ホームに戻るまでを長くする

    def __init__(self, app, card_id):
        super().__init__(app)
        self.card_id = card_id
        self.show_steps(["社員証", "社員番号・氏名", "申請"], 1)
        self.show_title("利用登録の申請")
        self.note_label = make_label(self.top_area, "入れて「申請する」を押すと、管理者が確かめてから使えるようになります。",
                                     color=SUB_TEXT_COLOR)
        self.note_label.configure(wraplength=740, justify="left")
        self.note_label.pack(anchor="w", pady=(4, 0))
        self.add_left_button("やめる", app.go_home)
        self.add_right_button("申請する", self.send)

        form = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        form.pack(fill="x")
        form.grid_columnconfigure((1, 3), weight=1)
        make_label(form, "社員番号", 17, True).grid(row=0, column=0, sticky="w", padx=(0, 10), pady=6)
        self.number_field = TextField(form, self, "社員番号(7 桁)", "7 桁の数字", mode="number",
                                      max_length=EMPLOYEE_NUMBER_DIGITS)
        self.number_field.grid(row=0, column=1, sticky="ew", pady=6)
        make_label(form, "部署", 17, True).grid(row=0, column=2, sticky="w", padx=(16, 10), pady=6)
        self.department_field = TextField(form, self, "部署", "なくてもよい")
        self.department_field.grid(row=0, column=3, sticky="ew", pady=6)
        make_label(form, "氏名", 17, True).grid(row=1, column=0, sticky="w", padx=(0, 10), pady=6)
        self.name_field = TextField(form, self, "氏名(ローマ字)", "例: YAMADA TARO")
        self.name_field.grid(row=1, column=1, columnspan=3, sticky="ew", pady=6)

    def send(self):
        try:
            add_request(self.app.database, self.card_id, self.number_field.get(), self.name_field.get(),
                        self.department_field.get())
        except RentalError as e:
            self.note_label.configure(text=e.message, text_color=ERROR_TEXT_COLOR, font=make_font(17, True))
            return
        log.info("利用登録の申請: %s", self.number_field.get())
        self.app.show(RequestDoneScreen)


class RequestDoneScreen(Screen):
    # 申請できたことを知らせて、少ししたらホームに戻る
    def __init__(self, app):
        super().__init__(app)
        self.show_steps(["社員証", "社員番号・氏名", "申請"], 2)
        make_tag(self.top_area, "  申請しました  ", GREEN_TAG).pack(anchor="w", pady=(0, 10))
        make_label(self.top_area, "利用登録を申請しました", 28, True).pack(anchor="w")
        make_label(self.top_area, "管理者が承認すると、この社員証で使えるようになります。", 20).pack(anchor="w", pady=(8, 0))
        make_label(self.content_area, "まもなくホームに戻ります。", color=SUB_TEXT_COLOR).pack(anchor="w")
        self.add_right_button("ホームに戻る", app.go_home)
        self.run_later(8000, app.go_home)


class RequestListScreen(Screen):
    # 管理者が申請を見て、承認・却下する
    # back: 管理メニューに戻る関数(admin_screen.back_to_menu)
    idle_seconds = config.ADMIN_IDLE_SECONDS

    def __init__(self, app, back, message=None):
        super().__init__(app)
        self.back = back
        # 本人かどうかは、管理者が会って確かめる(画面では確かめられないので、運用で決めている)
        self.show_title("登録の申請", message or "本人と会って、顔と社員証を確かめてから承認してください。")
        self.add_left_button("◀ メニュー", lambda: back(app))

        requests = list_waiting(app.database)
        area = customtkinter.CTkScrollableFrame(self.content_area, fg_color="transparent")
        area.pack(fill="both", expand=True)
        area._scrollbar.configure(width=20)
        if not requests:
            make_label(area, "待っている申請はありません。", color=SUB_TEXT_COLOR).pack(anchor="w")
        for request in requests:
            row = customtkinter.CTkFrame(area, fg_color="transparent")
            row.pack(fill="x", pady=4)
            text = f"{request['employee_number']}  {request['name']}"
            if request["department"]:
                text += f"({request['department']})"
            make_label(row, text, 18, True).pack(side="left")
            make_label(row, f"  {request['time'][5:16]}", 15, color=SUB_TEXT_COLOR).pack(side="left")
            make_main_button(row, "承認", lambda r=request: self.press_approve(r), width=110).pack(side="right")
            make_sub_button(row, "却下", lambda r=request: self.press_reject(r), width=110).pack(side="right", padx=8)
        enable_drag_scroll(area)

    def again(self, message):
        self.app.show(RequestListScreen, back=self.back, message=message)

    def press_approve(self, request):
        try:
            approve(self.app.database, request, self.app.admin_user)
        except RentalError as e:
            self.again(e.message)
            return
        log.info("申請を承認: %s", request["employee_number"])
        admin_log.record(self.app, "申請を承認した", f"{request['employee_number']} {request['name']}")
        self.again(f"{request['name']} さんを登録しました。")

    def press_reject(self, request):
        reject(self.app.database, request, self.app.admin_user)
        log.info("申請を却下: %s", request["employee_number"])
        admin_log.record(self.app, "申請を却下した", f"{request['employee_number']} {request['name']}")
        self.again(f"{request['name']} さんの申請を却下しました。")


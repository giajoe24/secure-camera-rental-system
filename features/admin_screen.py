# 管理画面
# ホームの「管理者」→ 管理者の社員証 → 暗証番号(admin_pin.py)→ メニュー(利用者の登録 / 利用者の一覧 / 貸出の履歴)
#   利用者の一覧: 管理者にする・やめる、登録を消す
#   貸出の履歴  : 最近の記録を見る・絞り込む、CSV と Excel に保存する
# 入力は画面のキーボード(keyboard.py)。USB キーボードはいらない。
# 管理画面は入力に時間がかかるので、ホームに戻るまでの時間を長くしている(ADMIN_IDLE_SECONDS)
# 記録を見られるのは管理者だけ。管理者は admins テーブルに入れる。
# 管理者がまだ1人もいないときは、「管理者」から最初の管理者を登録する(初期設定)

import logging
from datetime import datetime, timedelta

import customtkinter

from features import admin_fix
from features import admin_log
from features import admin_pin
from features import buzzer_volume
from features import lan_share
from features import registration_request
import config
from features import events
from core import export
from features import overdue_record
from features import user_info
from core.db import EMPLOYEE_NUMBER_DIGITS, RentalError, check_employee_number, normalize_card_id, parse_time
from ui.gui_parts import (BLUE, BLUE_TAG, ERROR_TEXT_COLOR, GREEN_TAG, RED_TAG, SUB_TEXT_COLOR, TEXT_COLOR, WHITE, YELLOW_TAG,
                       Screen, disable_button, enable_drag_scroll, format_date_time, make_font, make_label, make_line, make_main_button,
                       make_sub_button, make_tag, show_as_selected)
from ui.keyboard import TextField

log = logging.getLogger(__name__)

if config.USE_ADMIN_PIN:
    ADMIN_STEPS = ["管理者の社員証", "暗証番号", "管理メニュー"]
    FIRST_ADMIN_STEPS = ["管理者の社員証", "社員番号・氏名", "暗証番号", "完了"]
else:
    ADMIN_STEPS = ["管理者の社員証", "管理メニュー"]
    FIRST_ADMIN_STEPS = ["管理者の社員証", "社員番号・氏名", "完了"]
MENU_STEP = len(ADMIN_STEPS) - 1   # 管理画面の中では、手順の最後(管理メニュー)を光らせる
REGISTER_STEPS = ["新しい社員証", "社員番号・氏名", "完了"]


# ---- DB ----

def create_admin_table(database):
    database.execute("CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY REFERENCES users (id))")


def count_admins(database):
    return database.select_one("SELECT COUNT(*) FROM admins")[0]


def is_admin(database, user):
    return database.select_one("SELECT 1 FROM admins WHERE user_id = ?", (user["id"],)) is not None


def set_admin(database, user, admin):
    if admin:
        database.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (user["id"],))
    else:
        database.execute("DELETE FROM admins WHERE user_id = ?", (user["id"],))


def delete_user(database, user):
    # 記録(logs)は消さない。記録がある人は、名前が残るように行は残してカードだけ使えなくする
    if is_admin(database, user):
        raise RentalError("消せません", "管理者は消せません。先に「管理者をやめる」を押してください。")

    rental = database.current_rental()
    if rental is not None and rental["user_id"] == user["id"]:
        raise RentalError("消せません", f"この人はいま{config.ITEM_NAME}を借りています。返却してから消してください。")

    if database.select_one("SELECT 1 FROM logs WHERE user_id = ?", (user["id"],)) is None:
        database.execute("DELETE FROM users WHERE id = ?", (user["id"],))
    else:
        database.execute("UPDATE users SET card_id = ? WHERE id = ?", (f"DELETED-{user['id']}", user["id"]))


# ---- ホームから入る ----

def add_button_on_home(home):
    home.show_footer()
    home.add_left_button("管理者", lambda: start_admin(home.app))


def start_admin(app):
    if count_admins(app.database) == 0:
        app.scan_card(FIRST_ADMIN_STEPS, first_admin_card_read)   # 初期設定
    else:
        app.scan_card(ADMIN_STEPS, admin_card_read)


def admin_card_read(app, card_id):
    user = app.database.find_user_by_card(card_id)
    if user is None or not is_admin(app.database, user):
        log.info("管理者ではない社員証: %s", card_id)
        raise RentalError("管理者の社員証ではありません", "管理画面は管理者だけが使えます。")
    log.info("管理者の社員証: %s", user["employee_number"])
    go_to_menu_after_pin(app, user, ADMIN_STEPS, 1)


def open_menu(app, user):
    log.info("管理画面を開いた: %s", user["employee_number"])
    app.admin_user = user   # 管理者の操作の記録に使う
    admin_log.record(app, "管理画面に入った")
    app.show(AdminMenuScreen)


def go_to_menu_after_pin(app, user, steps, step_index):
    # 追加機能: 暗証番号を入れて(まだなら決めて)からメニューへ
    if config.USE_ADMIN_PIN:
        admin_pin.check_locked(user)   # 3 回まちがえたあとしばらくは入れない
        app.show(admin_pin.PinScreen, user=user, on_ok=lambda a: open_menu(a, user), steps=steps,
                 step_index=step_index)
    else:
        open_menu(app, user)


def first_admin_card_read(app, card_id):
    # 最初の管理者の社員証が読めたら呼ばれる
    if count_admins(app.database) > 0:
        raise RentalError("管理者はもう登録されています", "管理者の社員証で入ってください。")

    user = app.database.find_user_by_card(card_id)
    if user is not None:
        # もう利用者として登録されている人なら、そのまま管理者にする
        set_admin(app.database, user, True)
        log.info("最初の管理者を登録: %s", user["employee_number"])
        go_to_menu_after_pin(app, user, FIRST_ADMIN_STEPS, 2)
    else:
        app.show(RegisterScreen, card_id=normalize_card_id(card_id), first_admin=True)


def new_card_read(app, card_id):
    # 登録する社員証が読めたら呼ばれる
    if app.database.find_user_by_card(card_id) is not None:
        raise RentalError("登録済みの社員証です", "この社員証はもう登録されています。")
    app.show(RegisterScreen, card_id=normalize_card_id(card_id))


class AdminScreen(Screen):
    # 管理画面の土台。入力に時間がかかるので、ホームに戻るまでを長くする
    idle_seconds = config.ADMIN_IDLE_SECONDS


def back_to_menu(app):
    app.show(AdminMenuScreen)


def scan_new_card(app):
    # 利用者の登録:「戻る」・時間切れ・エラーでも、管理メニューに戻る(ホームまで戻らない)
    app.scan_card(REGISTER_STEPS, new_card_read, back=lambda: back_to_menu(app), back_name="メニュー")


# ---- 画面 ----

class AdminMenuScreen(AdminScreen):
    def __init__(self, app):
        super().__init__(app)
        self.show_steps(ADMIN_STEPS, MENU_STEP)
        self.show_title("管理メニュー", "使い終わったら「管理を終わる」を押してください。")
        self.add_left_button("管理を終わる", app.go_home)

        # アプリの終了(保守用)。指が当たっただけで終わらないよう 2 回押し。右下だが青にはしない
        self.quit_button = make_sub_button(self.footer, "アプリを終了", self.press_quit, width=200)
        self.quit_button.pack(side="right", padx=24)

        buttons = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        buttons.pack(fill="both", expand=True)
        buttons.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        buttons.grid_rowconfigure((0, 1, 2), weight=1, uniform="b")

        # 申請が待っていたら、ボタンに件数を出す
        waiting = registration_request.count_waiting(app.database)
        request_text = "登録の申請"
        if waiting > 0:
            request_text = f"登録の申請\n({waiting} 件待ち)"

        # 上の段:利用者のこと、まん中:貸出と記録、下の段:記録の持ち出しと設定
        menu = [
            ("利用者の登録", lambda: scan_new_card(app)),
            ("利用者の一覧", lambda: app.show(UserListScreen)),
            (request_text, lambda: app.show(registration_request.RequestListScreen, back=back_to_menu)),
            ("貸出の状態", lambda: app.show(RentalStateScreen)),
            ("貸出の履歴", lambda: app.show(HistoryScreen)),
            ("できごとの記録", lambda: app.show(EventsScreen)),
            ("管理の記録", lambda: app.show(AdminLogScreen)),
            ("PC に渡す", lambda: app.show(lan_share.LanShareScreen, back=back_to_menu)),
            ("ブザーの音量", lambda: app.show(buzzer_volume.VolumeScreen, back=back_to_menu)),
        ]
        for i, (text, command) in enumerate(menu):
            button = make_sub_button(buttons, text, command)
            button.configure(font=make_font(19, True))
            button.grid(row=i // 3, column=i % 3, sticky="nsew", padx=5, pady=5)


    def press_quit(self):
        if self.quit_button.cget("text") == "アプリを終了":
            self.quit_button.configure(text="本当に終了", text_color=ERROR_TEXT_COLOR, border_color=ERROR_TEXT_COLOR)
            return
        log.info("管理画面からアプリを終了します")
        admin_log.record(self.app, "アプリを終了")
        self.app.close()


class RegisterScreen(AdminScreen):
    # first_admin=True: 初期設定(最初の管理者を登録する)
    # 社員番号・氏名・部署は画面のキーボードで入れる(氏名はローマ字。keyboard.py)
    # 社員番号は 7 桁の数字だけ(db.py の check_employee_number)
    def __init__(self, app, card_id, first_admin=False):
        super().__init__(app)
        self.card_id = card_id
        self.first_admin = first_admin

        if first_admin:
            self.show_steps(FIRST_ADMIN_STEPS, 1)
            title = "最初の管理者を登録します"
            self.note = f"社員番号と氏名を入れてください。(カードID {card_id})"
            self.add_left_button("◀ ホーム", app.go_home)
        else:
            self.show_steps(REGISTER_STEPS, 1)
            title = "社員番号と氏名を入れてください"
            self.note = f"カードID {card_id}"
            self.add_left_button("◀ メニュー", lambda: back_to_menu(app))
        self.add_right_button("登録する", self.register)

        # 見出しの下の文は、入力にまちがいがあったらエラーの文に変える(画面の高さを変えないため)
        make_label(self.top_area, title, 24, True).pack(anchor="w")
        self.note_label = make_label(self.top_area, self.note, color=SUB_TEXT_COLOR)
        self.note_label.pack(anchor="w", pady=(4, 0))

        form = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        form.pack(fill="x")
        form.grid_columnconfigure(0, minsize=100)
        form.grid_columnconfigure((1, 3), weight=1, uniform="entry")

        make_label(form, "社員番号", color=SUB_TEXT_COLOR).grid(row=0, column=0, sticky="w", pady=6)
        self.number_entry = TextField(form, self, "社員番号(7 桁)", "7 桁の数字(例: 1234567)", mode="number",
                                      max_length=EMPLOYEE_NUMBER_DIGITS)
        self.number_entry.grid(row=0, column=1, sticky="ew", pady=6)

        # 追加機能: 部署(社員番号の右に置いて、画面の高さを増やさない)
        self.department_entry = None
        make_label(form, "部署", color=SUB_TEXT_COLOR).grid(row=0, column=2, sticky="w", padx=(16, 8), pady=6)
        self.department_entry = TextField(form, self, "部署", "例: SOUMU(なくてもよい)")
        self.department_entry.grid(row=0, column=3, sticky="ew", pady=6)

        make_label(form, "氏名", color=SUB_TEXT_COLOR).grid(row=1, column=0, sticky="w", pady=6)
        self.name_entry = TextField(form, self, "氏名(ローマ字)", "例: YAMADA TARO")
        self.name_entry.grid(row=1, column=1, columnspan=3, sticky="ew", pady=6)

        # 管理者にするか(初期設定のときは必ず管理者なので出さない)
        self.admin_checkbox = customtkinter.CTkCheckBox(form, text="管理者にする", font=make_font(18),
                                                        text_color=TEXT_COLOR, fg_color=BLUE, hover=False,
                                                        checkbox_width=32, checkbox_height=32)
        if not first_admin:
            self.admin_checkbox.grid(row=2, column=1, columnspan=3, sticky="w", pady=6)

    def show_error_text(self, text):
        self.note_label.configure(text=text, text_color=ERROR_TEXT_COLOR, font=make_font(17, True))

    def register(self):
        number = self.number_entry.get().strip()
        name = self.name_entry.get().strip()
        if number == "" or name == "":
            self.show_error_text("社員番号と氏名の両方を入れてください。")
            return

        try:
            self.app.database.add_user(number, name, self.card_id)
        except RentalError as e:
            self.show_error_text(e.message)
            return
        log.info("利用者を登録: %s", number)
        new_user = self.app.database.find_user_by_card(self.card_id)
        admin_log.record(self.app, "利用者を登録", f"{number} {name}")

        if self.department_entry is not None:
            department = self.department_entry.get().strip()
            if department != "":
                user_info.set_department(self.app.database, new_user, department)

        if self.first_admin or self.admin_checkbox.get() == 1:
            set_admin(self.app.database, new_user, True)
            log.info("管理者にした: %s", number)
            if not self.first_admin:
                admin_log.record(self.app, "管理者にした", f"{number} {name}")

        if self.first_admin:
            go_to_menu_after_pin(self.app, new_user, FIRST_ADMIN_STEPS, 2)
        else:
            self.app.show(RegisterDoneScreen, name=name)


class RegisterDoneScreen(AdminScreen):
    def __init__(self, app, name):
        super().__init__(app)
        self.show_steps(REGISTER_STEPS, 2)
        make_tag(self.top_area, "  登録しました  ", GREEN_TAG).pack(anchor="w", pady=(0, 10))
        make_label(self.top_area, f"{name} さんを登録しました。", 26, True).pack(anchor="w")
        make_label(self.top_area, f"この社員証で{config.ITEM_NAME}を借りられます。", 20).pack(anchor="w", pady=(6, 0))
        self.add_left_button("◀ メニュー", lambda: back_to_menu(app))
        self.add_right_button("続けて登録", lambda: scan_new_card(app))


# ---- 一覧の表 ----

def make_table(parent, headers, widths, padding=0):
    # 見出しつきの表(スクロールできる)。widths が 0 の列は残りの幅いっぱい
    # 動かし方は 3 つ:指でなぞる(enable_drag_scroll)/ 右の ▲▼ で 1 ページずつ / スクロールバー
    box = customtkinter.CTkFrame(parent, fg_color="transparent")
    box.pack(fill="both", expand=True, padx=padding, pady=(0, padding))

    pager = customtkinter.CTkFrame(box, fg_color="transparent")
    pager.pack(side="right", fill="y", padx=(8, 0))
    table = customtkinter.CTkScrollableFrame(box, fg_color="transparent")
    table.pack(side="left", fill="both", expand=True)
    table._scrollbar.configure(width=20)

    canvas = table._parent_canvas
    up = make_sub_button(pager, "▲", lambda: canvas.yview_scroll(-1, "pages"), width=60)
    up.pack(side="top", fill="y", expand=True, pady=(0, 4))
    down = make_sub_button(pager, "▼", lambda: canvas.yview_scroll(1, "pages"), width=60)
    down.pack(side="bottom", fill="y", expand=True, pady=(4, 0))
    for i, width in enumerate(widths):
        if width == 0:
            table.grid_columnconfigure(i, weight=1)
        else:
            table.grid_columnconfigure(i, minsize=width)

    if headers:
        for i, header in enumerate(headers):
            make_label(table, header, 16, color=SUB_TEXT_COLOR).grid(row=0, column=i, sticky="w", padx=6, pady=(0, 4))
        make_line(table).grid(row=1, column=0, columnspan=len(headers), sticky="ew")
    return table


def add_table_row(table, row_number, values):
    # row_number は 0 から。値が文字ならラベルにして、部品ならそのまま置く
    grid_row = row_number * 2 + 2   # 見出しと線の下から、行と線を交互に置く
    for i, value in enumerate(values):
        if isinstance(value, str):
            value = make_label(table, value, 17)
        value.grid(row=grid_row, column=i, sticky="w", padx=6, pady=6)
    make_line(table).grid(row=grid_row + 1, column=0, columnspan=len(values), sticky="ew")


def show_empty(table, text, columns):
    make_label(table, text, color=SUB_TEXT_COLOR).grid(row=2, column=0, columnspan=columns, sticky="w", padx=6, pady=16)


class UserListScreen(AdminScreen):
    # 利用者の一覧。直したいときは「編集」から(管理者・停止・削除も編集画面でする)
    def __init__(self, app):
        super().__init__(app)
        self.show_steps(ADMIN_STEPS, MENU_STEP)

        users = []
        for user in app.database.list_users():
            if not user["card_id"].startswith("DELETED-"):
                users.append(user)

        self.show_title(f"利用者の一覧({len(users)} 人)")
        self.add_left_button("◀ メニュー", lambda: back_to_menu(app))

        table = make_table(self.content_area, ["社員番号", "氏名", "", ""], [110, 0, 130, 120])
        for i, user in enumerate(users):
            name_text = user["name"]
            state = ""
            if is_admin(app.database, user):
                state = make_tag(table, "  管理者  ", BLUE_TAG)
            if user_info.department_of(user) != "":
                name_text += "\n" + user_info.department_of(user)   # 部署は名前の下に
            if not user_info.is_active(user):
                state = make_tag(table, "  停止中  ", YELLOW_TAG)

            edit_button = make_sub_button(table, "編集", lambda u=user: app.show(EditUserScreen, user_id=u["id"]),
                                          width=110, height=48)
            add_table_row(table, i, [user["employee_number"], name_text, state, edit_button])

        if not users:
            show_empty(table, "まだ誰も登録されていません。", 4)
        enable_drag_scroll(table)


def update_user(database, user, employee_number, name):
    # 社員番号と氏名を直す(入力ミスの修正など)。記録(logs)は user_id でつながっているので、そのまま
    employee_number = check_employee_number(employee_number)
    if name == "":
        raise RentalError("直せません", "氏名を入れてください。")
    other = database.select_one("SELECT id FROM users WHERE employee_number = ? AND id != ?",
                                (employee_number, user["id"]))
    if other is not None:
        raise RentalError("直せません", "その社員番号はほかの人が使っています。")
    database.execute("UPDATE users SET employee_number = ?, name = ? WHERE id = ?", (employee_number, name, user["id"]))


def change_card(database, user, card_id):
    # 社員証を取り替える(なくした・新しくなったとき)。前の社員証は使えなくなる
    card_id = normalize_card_id(card_id)
    if database.find_user_by_card(card_id) is not None:
        raise RentalError("変えられません", "この社員証はもうほかの人に登録されています。")
    database.execute("UPDATE users SET card_id = ? WHERE id = ?", (card_id, user["id"]))


class EditUserScreen(AdminScreen):
    # 1 人分の情報を直す画面
    #   上:社員番号・部署・氏名 →「保存する」
    #   下:社員証を変える / 管理者にする・やめる / 停止・再開 / 消す
    def __init__(self, app, user_id, message=None):
        super().__init__(app)
        self.user = app.database.select_one("SELECT * FROM users WHERE id = ?", (user_id,))
        self.admin = is_admin(app.database, self.user)
        self.show_steps(ADMIN_STEPS, MENU_STEP)

        make_label(self.top_area, f"{self.user['name']} さんの情報", 24, True).pack(anchor="w")
        if message is None:
            message = f"カードID {self.user['card_id']}"
        self.note_label = make_label(self.top_area, message, color=SUB_TEXT_COLOR)
        self.note_label.pack(anchor="w", pady=(4, 0))

        self.add_left_button("◀ 一覧", lambda: app.show(UserListScreen))
        self.add_right_button("保存する", self.save)

        # ---- 入力欄(今の値を入れておく) ----
        form = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        form.pack(fill="x")
        form.grid_columnconfigure(0, minsize=100)
        form.grid_columnconfigure((1, 3), weight=1, uniform="entry")

        make_label(form, "社員番号", color=SUB_TEXT_COLOR).grid(row=0, column=0, sticky="w", pady=6)
        self.number_entry = TextField(form, self, "社員番号(7 桁)", "7 桁の数字", self.user["employee_number"],
                                      mode="number", max_length=EMPLOYEE_NUMBER_DIGITS)
        self.number_entry.grid(row=0, column=1, sticky="ew", pady=6)

        self.department_entry = None
        make_label(form, "部署", color=SUB_TEXT_COLOR).grid(row=0, column=2, sticky="w", padx=(16, 8), pady=6)
        self.department_entry = TextField(form, self, "部署", "なくてもよい", user_info.department_of(self.user))
        self.department_entry.grid(row=0, column=3, sticky="ew", pady=6)

        make_label(form, "氏名", color=SUB_TEXT_COLOR).grid(row=1, column=0, sticky="w", pady=6)
        self.name_entry = TextField(form, self, "氏名(ローマ字)", "例: YAMADA TARO", self.user["name"])
        self.name_entry.grid(row=1, column=1, columnspan=3, sticky="ew", pady=6)

        # ---- そのほかの操作 ----
        actions = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        actions.pack(fill="x", pady=(10, 0))

        self.add_action(actions, "社員証を変える", self.start_change_card)
        if self.admin:
            self.add_action(actions, "管理者をやめる", self.press_admin)
        else:
            self.add_action(actions, "管理者にする", self.press_admin)
        if not self.admin:
            if user_info.is_active(self.user):
                self.add_action(actions, "利用停止", self.press_active)
            else:
                self.add_action(actions, "利用再開", self.press_active)
        if not self.admin:   # 管理者は消せない
            self.delete_button = self.add_action(actions, "消す", self.press_delete)
        if self.admin and config.USE_ADMIN_PIN:
            self.add_action(actions, "暗証番号を消す", self.press_clear_pin)

    def add_action(self, parent, text, command):
        button = make_sub_button(parent, text, command, width=160, height=52)
        button.configure(font=make_font(17))
        button.pack(side="left", padx=(0, 10))
        return button

    def show_error_text(self, text):
        self.note_label.configure(text=text, text_color=ERROR_TEXT_COLOR, font=make_font(17, True))

    def again(self, message):
        # 同じ画面を最新の内容で出し直す
        self.app.show(EditUserScreen, user_id=self.user["id"], message=message)

    def save(self):
        number = self.number_entry.get().strip()
        name = self.name_entry.get().strip()
        before = f"{self.user['employee_number']} {self.user['name']} {user_info.department_of(self.user)}".strip()
        try:
            update_user(self.app.database, self.user, number, name)
            if self.department_entry is not None:
                user_info.set_department(self.app.database, self.user, self.department_entry.get().strip())
        except RentalError as e:
            self.show_error_text(e.message)
            return
        log.info("利用者の情報を直した: %s", number)
        after_user = self.app.database.select_one("SELECT * FROM users WHERE id = ?", (self.user["id"],))
        after = f"{after_user['employee_number']} {after_user['name']} {user_info.department_of(after_user)}".strip()
        if after != before:
            admin_log.record(self.app, "利用者の情報を直した", f"{before} → {after}")
        self.again("保存しました。")

    def start_change_card(self):
        user_id = self.user["id"]
        self_user_text = f"{self.user['employee_number']} {self.user['name']}"

        def card_read(app, card_id):
            change_card(app.database, app.database.select_one("SELECT * FROM users WHERE id = ?", (user_id,)), card_id)
            log.info("社員証を変えた: user_id=%s", user_id)
            admin_log.record(app, "社員証を変えた", f"{self_user_text}")
            app.show(EditUserScreen, user_id=user_id, message="社員証を変えました。前の社員証は使えません。")

        self.app.scan_card(["新しい社員証", "完了"], card_read,
                           back=lambda: self.app.show(EditUserScreen, user_id=user_id), back_name="編集")

    def press_admin(self):
        try:
            if self.admin:
                if count_admins(self.app.database) == 1:
                    raise RentalError("やめられません", "管理者がいなくなります。先にほかの人を管理者にしてください。")
                set_admin(self.app.database, self.user, False)
                message = "管理者をやめました。"
            else:
                if not user_info.is_active(self.user):
                    raise RentalError("管理者にできません", "利用停止中の人は管理者にできません。先に「利用再開」を押してください。")
                set_admin(self.app.database, self.user, True)
                message = "管理者にしました。"
        except RentalError as e:
            self.show_error_text(e.message)
            return
        log.info("%s: %s", message, self.user["employee_number"])
        admin_log.record(self.app, message.rstrip("。"), f"{self.user['employee_number']} {self.user['name']}")
        self.again(message)

    def press_active(self):
        # 利用停止 ⇔ 再開 を切り替える(記録は消えない)
        active = not user_info.is_active(self.user)
        try:
            user_info.set_active(self.app.database, self.user, active, user_is_admin=self.admin)
        except RentalError as e:
            self.show_error_text(e.message)
            return
        log.info("利用停止・再開を切り替えた: %s", self.user["employee_number"])
        if active:
            admin_log.record(self.app, "利用を再開した", f"{self.user['employee_number']} {self.user['name']}")
        else:
            admin_log.record(self.app, "利用停止にした", f"{self.user['employee_number']} {self.user['name']}")
        if active:
            self.again("利用を再開しました。")
        else:
            self.again("利用停止にしました。この社員証では借りる・返す・延長ができません。")

    def press_clear_pin(self):
        # 暗証番号を忘れたとき。次にこの人が管理画面に入るときに、決め直してもらう
        admin_pin.clear_pin(self.app.database, self.user)
        log.info("暗証番号を消した: %s", self.user["employee_number"])
        admin_log.record(self.app, "暗証番号を消した", f"{self.user['employee_number']} {self.user['name']}")
        self.again("暗証番号を消しました。次に管理画面に入るときに決め直します。")

    def press_delete(self):
        # 1回目は「本当に消す」に変えるだけ。2回目で消す(指が当たっただけで消えないように)
        if self.delete_button.cget("text") == "消す":
            self.delete_button.configure(text="本当に消す", text_color=ERROR_TEXT_COLOR, border_color=ERROR_TEXT_COLOR)
            return
        try:
            delete_user(self.app.database, self.user)
        except RentalError as e:
            self.show_error_text(e.message)
            return
        log.info("利用者を消した: %s", self.user["employee_number"])
        admin_log.record(self.app, "利用者を消した", f"{self.user['employee_number']} {self.user['name']}")
        self.app.show(UserListScreen)


PERIODS = [("今日", 1), ("7日", 7), ("30日", 30), ("全部", None)]   # (ボタンの文字, 何日前から)


def search_rentals(rentals, word, days, now, numbers=None):
    # word: 名前か社員番号の一部(借りた人・返した人のどちらかに入っていればよい)。空なら絞らない
    #       大文字・小文字はちがっても見つける(ローマ字の氏名のため)
    # days: 貸出日時が今から何日以内か。None なら絞らない
    # numbers: 選んだ人たちの社員番号のリスト。借りた人か返した人がこの中にいればよい。空か None なら絞らない
    word = word.lower()
    found = []
    for rental in rentals:
        if days is not None:
            start_of_period = (now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
            if parse_time(rental["rented_at"]) < start_of_period:
                continue
        if word != "":
            names = [rental["borrower_name"], rental["borrower_number"],
                     rental["returner_name"] or "", rental["returner_number"] or ""]
            if not any(word in name.lower() for name in names):
                continue
        if numbers:
            if rental["borrower_number"] not in numbers and rental["returner_number"] not in numbers:
                continue
        found.append(rental)
    return found


def describe_people(names):
    # 選んだ人たちの名前を短い文にする。4 人以上は「A さん・B さん ほか 2 人」
    texts = [f"{name} さん" for name in names]
    if len(texts) <= 3:
        return "・".join(texts)
    return "・".join(texts[:2]) + f" ほか {len(texts) - 2} 人"


def describe_condition(person_names, days):
    # 今の絞り込みを文にする。絞っていなければ None
    # person_names: 選んだ人の名前のリスト(全員なら空)。1 人だけなら文字でもよい
    if isinstance(person_names, str):
        person_names = [person_names] if person_names != "" else []
    parts = []
    if person_names:
        parts.append(describe_people(person_names))
    for text, d in PERIODS:
        if d is not None and d == days:
            if d == 1:
                parts.append("今日の貸出")
            else:
                parts.append(f"{text}以内の貸出")
    if not parts:
        return None
    return "・".join(parts)


class PersonPicker(customtkinter.CTkFrame):
    # 「誰の記録を見るか」を、登録されている人のボタンから選ぶ(名前を打たなくてよい)
    # 押すたびに 選ぶ/外す が切りかわるので、何人でも選べる。「決定」で on_choose(選んだ人のリスト) を呼ぶ
    # 「全員」を押すと、選んだ人を全部外す(= 全員を見る)
    # 画面の上に重ねて出す(keyboard.py の KeyboardPanel と同じやり方)
    def __init__(self, screen, chosen, on_choose):
        super().__init__(screen, fg_color=WHITE, corner_radius=0)
        self.on_choose = on_choose
        self.chosen_ids = [user["id"] for user in chosen]   # 今選んでいる人(開いたときは前に選んだ人)
        self.place(x=0, y=0, relwidth=1, relheight=1)
        self.lift()

        top = customtkinter.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(10, 8))
        make_label(top, "誰の記録を見ますか(何人でも)", 20, True).pack(side="left")
        make_main_button(top, "決定", self.done, width=110).pack(side="right")
        make_sub_button(top, "キャンセル", self.destroy, width=140).pack(side="right", padx=8)

        grid = make_table(self, [], [], padding=12)
        grid.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        self.everyone_button = make_sub_button(grid, "全員", self.choose_everyone, height=56)
        self.everyone_button.configure(font=make_font(19, True))
        self.everyone_button.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        self.users = [u for u in screen.app.database.list_users() if not u["card_id"].startswith("DELETED-")]
        self.user_buttons = {}
        for i, user in enumerate(self.users, start=1):
            button = make_sub_button(grid, f"{user['name']}\n{user['employee_number']}",
                                     lambda u=user: self.toggle(u), height=64)
            button.configure(font=make_font(16))
            button.grid(row=i // 3, column=i % 3, sticky="ew", padx=4, pady=4)
            self.user_buttons[user["id"]] = button
        enable_drag_scroll(grid)
        self.show_chosen()

    def show_chosen(self):
        # 選んでいる人のボタンを青枠に。だれも選んでいなければ「全員」を青枠に
        for user_id, button in self.user_buttons.items():
            show_as_selected(button, user_id in self.chosen_ids)
        show_as_selected(self.everyone_button, not self.chosen_ids)

    def toggle(self, user):
        if user["id"] in self.chosen_ids:
            self.chosen_ids.remove(user["id"])
        else:
            self.chosen_ids.append(user["id"])
        self.show_chosen()

    def choose_everyone(self):
        self.chosen_ids = []
        self.show_chosen()

    def done(self):
        chosen = [user for user in self.users if user["id"] in self.chosen_ids]
        self.destroy()
        self.on_choose(chosen)


class HistoryScreen(AdminScreen):
    # 上:見出しと件数
    # その下:人(押すと一覧から選ぶ)と期間のボタン、「条件を消す」
    # 下:表(新しい順)。「保存」は、絞り込んでいるときは絞り込んだ分だけ保存する
    # 表を広く見せるため、この画面だけ手順の帯は出さない
    def __init__(self, app):
        super().__init__(app)
        self.add_left_button("◀ メニュー", lambda: back_to_menu(app))
        self.save_button = self.add_right_button("保存", self.save_files)
        self.save_button.configure(width=240)
        self.found = []
        self.people = []     # 選んでいる人のリスト(空 = 全員)
        self.days = None     # 選んでいる期間(None = 全部)

        title_row = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        title_row.pack(fill="x")
        make_label(title_row, "貸出の履歴", 22, True).pack(side="left")
        self.count_label = make_label(title_row, "", 17, True)
        self.count_label.pack(side="right")

        filter_row = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        filter_row.pack(fill="x", pady=(8, 8))
        self.person_button = make_sub_button(filter_row, "", self.open_picker, width=230)
        self.person_button.configure(font=make_font(17))
        self.person_button.pack(side="left")

        make_label(filter_row, "期間", 16, color=SUB_TEXT_COLOR).pack(side="left", padx=(14, 4))
        self.period_buttons = {}
        for text, days in PERIODS:
            button = make_sub_button(filter_row, text, lambda d=days: self.choose_period(d), width=66)
            button.configure(font=make_font(17))
            button.pack(side="left", padx=3)
            self.period_buttons[days] = button

        make_sub_button(filter_row, "条件を消す", self.clear_condition, width=120).pack(side="right")

        self.table_area = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        self.table_area.pack(fill="both", expand=True)
        self.choose_period(None)

    def person_names(self):
        return [user["name"] for user in self.people]

    def open_picker(self):
        PersonPicker(self, self.people, self.choose_people)

    def choose_people(self, users):
        self.people = users
        self.show_rentals()

    def choose_period(self, days):
        self.days = days
        for d, button in self.period_buttons.items():
            show_as_selected(button, d == days)
            button.configure(font=make_font(17, d == days))
        self.show_rentals()

    def clear_condition(self):
        self.people = []
        self.choose_period(None)

    def show_rentals(self):
        # 表を作り直す(画面全体は作り直さない)
        for widget in self.table_area.winfo_children():
            widget.destroy()

        # 人のボタン:選んでいる人を出す(選んでいたら青枠)
        if not self.people:
            self.person_button.configure(text="人:全員 ▼")
        elif len(self.people) == 1:
            self.person_button.configure(text=f"人:{self.people[0]['name']} ▼")
        else:
            self.person_button.configure(text=f"人:{self.people[0]['name']} ほか{len(self.people) - 1}人 ▼")
        show_as_selected(self.person_button, bool(self.people))

        # 社員番号は 7 桁で人ごとにちがうので、これで探す
        numbers = [user["employee_number"] for user in self.people]
        self.found = search_rentals(self.app.database.list_rentals(), "", self.days, datetime.now(), numbers)

        condition = describe_condition(self.person_names(), self.days)
        if condition is None:
            self.count_label.configure(text=f"全部で {len(self.found)} 件", text_color=TEXT_COLOR)
            self.save_button.configure(text="全部を保存")
        else:
            self.count_label.configure(text=f"絞り込み中 {len(self.found)} 件", text_color=BLUE)
            self.save_button.configure(text=f"この {len(self.found)} 件を保存")
        if self.found:
            self.save_button.configure(state="normal", fg_color=BLUE)
        else:
            disable_button(self.save_button)

        headers = ["貸出日時", "借りた人", "返した人", "返却日時", "延滞"]
        widths = [130, 0, 0, 130, 70]
        table = make_table(self.table_area, headers, widths)

        # list_rentals は新しい順なので、そのまま上から出す
        for i, rental in enumerate(self.found[:100]):
            if rental["returned_at"] is None:
                returner = "—"
                returned = make_tag(table, "  貸出中  ", BLUE_TAG)
            else:
                returner = rental["returner_name"]
                returned = format_date_time(parse_time(rental["returned_at"]))

            late = overdue_record.late_minutes_of(rental)
            if late:
                late_tag = make_tag(table, f" {late}分 ", YELLOW_TAG)
            else:
                late_tag = ""
            add_table_row(table, i, [format_date_time(parse_time(rental["rented_at"])), rental["borrower_name"],
                                     returner, returned, late_tag])

        if not self.found:
            show_empty(table, "当てはまる記録はありません。", len(headers))
        elif len(self.found) > 100:
            show_more = make_label(table, f"ほかに {len(self.found) - 100} 件あります(全部見るときは保存してください)",
                                   16, color=SUB_TEXT_COLOR)
            show_more.grid(row=100 * 2 + 2, column=0, columnspan=len(headers), sticky="w", padx=6, pady=8)
        enable_drag_scroll(table)

    def save_files(self):
        # 絞り込んでいなければ全部、絞り込んでいれば当てはまる分だけを、Excel と CSV で exports/ に保存する
        condition = describe_condition(self.person_names(), self.days)
        try:
            if condition is None:
                excel_path = export.export_to_excel(self.app.database, config.EXPORT_DIR)
                csv_path = export.export_to_csv(self.app.database, config.EXPORT_DIR)
            else:
                excel_path = export.export_found(self.app.database, config.EXPORT_DIR, self.found, condition)
                csv_path = export.export_to_csv(self.app.database, config.EXPORT_DIR, self.found, "_絞り込み")
        except Exception as e:
            self.app.show_error(e, back=lambda: self.app.show(HistoryScreen), back_text="履歴に戻る")
            return
        log.info("履歴を保存: %s / %s", excel_path.name, csv_path.name)
        admin_log.record(self.app, "履歴を保存", excel_path.name)
        disable_button(self.save_button)
        self.save_button.configure(text="保存しました")
        self.count_label.configure(text=f"exports/ に保存: {excel_path.name}", text_color=TEXT_COLOR)


class EventsScreen(AdminScreen):
    # できごと(未登録カード、不正な開放、閉め忘れ、エラー)の新しい 30 件
    def __init__(self, app):
        super().__init__(app)
        self.show_steps(ADMIN_STEPS, MENU_STEP)
        self.show_title("できごとの記録(新しい 30 件)")
        self.add_left_button("◀ メニュー", lambda: back_to_menu(app))

        table = make_table(self.content_area, ["日時", "種類", "内容"], [140, 130, 0])
        rows = events.list_events(app.database)[:30]
        for i, event in enumerate(rows):
            if event["kind"] in (events.FORCED_OPEN, events.ERROR):
                kind = make_tag(table, f" {event['kind']} ", RED_TAG)
            else:
                kind = make_tag(table, f" {event['kind']} ", YELLOW_TAG)
            detail = make_label(table, event["detail"], 16)
            detail.configure(wraplength=380)   # 長い内容は列の中で折り返す
            add_table_row(table, i, [format_date_time(parse_time(event["time"])), kind, detail])

        if not rows:
            show_empty(table, "まだ何も起きていません。", 3)
        enable_drag_scroll(table)


class RentalStateScreen(AdminScreen):
    # 今の貸出の状態と、「返却済みにする」(admin_fix.py)
    # 鍵は戻っているのに、記録が貸出中のままのときに使う
    def __init__(self, app, message=None):
        super().__init__(app)
        self.show_steps(ADMIN_STEPS, MENU_STEP)
        self.show_title("貸出の状態")
        self.add_left_button("◀ メニュー", lambda: back_to_menu(app))
        if message:
            make_label(self.top_area, message, 17, True, BLUE).pack(anchor="w", pady=(4, 0))

        rental = app.database.current_rental()
        if rental is None:
            make_label(self.content_area, "いまは貸し出されていません。", 20, True).pack(anchor="w")
            make_label(self.content_area, "直すことはありません。", color=SUB_TEXT_COLOR).pack(anchor="w", pady=(6, 0))
            return

        make_label(self.content_area, f"{rental['name']} さんが借りています", 20, True).pack(anchor="w")
        make_label(self.content_area, f"貸出 {format_date_time(parse_time(rental['time']))}   "
                                      f"返却予定 {format_date_time(parse_time(rental['due_at']))}",
                   color=SUB_TEXT_COLOR).pack(anchor="w", pady=(6, 12))
        make_label(self.content_area, "カメラが棚に戻っているのに貸出中のままのとき、「返却済みにする」を押します。\n"
                                      "ロックは開けません。記録には、管理者が直したことが残ります。", 17).pack(anchor="w")
        self.fix_button = self.add_right_button("返却済みにする", self.press_fix)
        self.fix_button.configure(width=240)

    def press_fix(self):
        # 2 回押し(指が当たっただけで直らないように)
        if self.fix_button.cget("text") == "返却済みにする":
            self.fix_button.configure(text="本当に返却済みにする")
            return
        try:
            rental = admin_fix.fix_return(self.app.database, self.app.admin_user)
        except RentalError as e:
            self.app.show(RentalStateScreen, message=e.message)
            return
        log.info("管理者が返却済みにした: %s さんの貸出", rental["name"])
        rented = format_date_time(parse_time(rental["time"]))
        admin_log.record(self.app, "返却済みにした", f"{rental['name']} さん({rented} の貸出)")
        export.update_excel(self.app.database)
        self.app.show(RentalStateScreen, message="返却済みにしました。")


class AdminLogScreen(AdminScreen):
    # 管理者の操作の記録(admin_log.py)。新しい順
    def __init__(self, app):
        super().__init__(app)
        self.show_steps(ADMIN_STEPS, MENU_STEP)
        self.show_title("管理の記録(誰が・いつ・何をしたか)")
        self.add_left_button("◀ メニュー", lambda: back_to_menu(app))

        table = make_table(self.content_area, ["日時", "管理者", "したこと", "内容"], [130, 140, 170, 0])
        rows = admin_log.list_recent(app.database, 100)
        for i, row in enumerate(rows):
            detail = make_label(table, row["detail"], 16)
            detail.configure(wraplength=190, justify="left")   # 長い内容は折り返す
            add_table_row(table, i, [format_date_time(parse_time(row["time"])), row["admin_name"] or "—",
                                     row["action"], detail])
        if not rows:
            show_empty(table, "まだ記録はありません。", 4)
        enable_drag_scroll(table)


# 追加機能: ブザーの音量を管理画面から変える
# 管理メニュー「ブザーの音量」で 大・中・小 を選ぶ。選んだらすぐ ピッ と鳴らして確かめられる。
# 選んだ音量は DB の settings テーブルに残すので、アプリを起動し直しても同じ音量になる。
# config.py の BUZZER_VOLUME は「はじめの音量」(まだ一度も選んでいないとき)として使う。

import logging

import customtkinter

import config
from features import admin_log, buzzer
from ui.gui_parts import SUB_TEXT_COLOR, Screen, make_font, make_label, make_sub_button, show_as_selected

log = logging.getLogger(__name__)

VOLUMES = ["大", "中", "小"]
SETTING_NAME = "buzzer_volume"


def create_table(database):
    # 設定を 1 つずつ「名前 → 値」で入れておく表(ほかの設定にも使える)
    database.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            name  TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)


def load(database):
    # 起動のときに呼ぶ。DB に残っている音量があれば、それを使う
    rows = database.select_all("SELECT value FROM settings WHERE name = ?", (SETTING_NAME,))
    if rows and rows[0]["value"] in VOLUMES:
        config.BUZZER_VOLUME = rows[0]["value"]


def save(database, volume):
    database.execute("INSERT OR REPLACE INTO settings (name, value) VALUES (?, ?)", (SETTING_NAME, volume))
    config.BUZZER_VOLUME = volume


class VolumeScreen(Screen):
    def __init__(self, app, back):
        super().__init__(app)
        self.show_title("ブザーの音量", "押すと、その音量で ピッ と鳴ります。")
        self.add_left_button("戻る", lambda: back(app))

        if app.buzzer is None:
            make_label(self.content_area, "ブザーを使わない設定です(config.py の USE_BUZZER)。", 17,
                       color=SUB_TEXT_COLOR).pack(anchor="w")
            return

        row = customtkinter.CTkFrame(self.content_area, fg_color="transparent")
        row.pack(fill="x", pady=(10, 0))
        row.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        self.buttons = {}
        for i, volume in enumerate(VOLUMES):
            button = make_sub_button(row, volume, lambda v=volume: self.choose(v), height=90)
            button.configure(font=make_font(26, True))
            button.grid(row=0, column=i, sticky="ew", padx=6)
            self.buttons[volume] = button
        self.show_selected()

        make_label(self.content_area, "社員証を読んだとき・閉め忘れ・期限切れ・こじ開けのすべてに使います。", 16,
                   color=SUB_TEXT_COLOR).pack(anchor="w", pady=(16, 0))

    def show_selected(self):
        for volume, button in self.buttons.items():
            show_as_selected(button, volume == config.BUZZER_VOLUME)

    def choose(self, volume):
        if volume != config.BUZZER_VOLUME:
            try:
                save(self.app.database, volume)
            except Exception:
                # 残せなくても、今回は選んだ音量で鳴らす(起動し直すと元に戻る)
                log.exception("ブザーの音量を保存できませんでした")
                config.BUZZER_VOLUME = volume
            log.info("ブザーの音量を %s にしました", volume)
            admin_log.record(self.app, "ブザーの音量を変えた", volume)
        self.show_selected()
        buzzer.beep(self.app, 1)

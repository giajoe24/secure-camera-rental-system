# 画面のキーボード(USB キーボードなしで、タッチだけで入力する)
#   TextField     : 入力欄。押すと画面いっぱいにキーボードを出し、「決定」で中身を入れる
#   KeyboardPanel : そのキーボード。mode="text" は英字(ローマ字)と数字、mode="number" は数字だけ
#   NumberPad     : 数字のボタン(暗証番号の画面でも使う)
# 氏名はローマ字で入れる(お客さんと確認済み。日本語入力は使わない)

import customtkinter

from ui.gui_parts import (BORDER_COLOR, SUB_TEXT_COLOR, TEXT_COLOR, WHITE, make_font, make_label, make_main_button,
                       make_sub_button)

TEXT_ROWS = ["1234567890", "QWERTYUIOP", "ASDFGHJKL-", "ZXCVBNM.,"]
KEY_HEIGHT = 56
KEY_GAP = 6
DELETE_ONE = "← 1字消す"
DELETE_ALL = "全部消す"


def make_key(parent, text, command, width):
    button = make_sub_button(parent, text, command, width=width, height=KEY_HEIGHT)
    button.configure(font=make_font(22, True))
    return button


class NumberPad(customtkinter.CTkFrame):
    # 1〜9、全部消す、0、1字消す の 3 列 × 4 行。押されたら on_key(文字) を呼ぶ
    def __init__(self, parent, on_key, key_width=120):
        super().__init__(parent, fg_color="transparent")
        keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", DELETE_ALL, "0", DELETE_ONE]
        for i, key in enumerate(keys):
            button = make_key(self, key, lambda k=key: on_key(k), key_width)
            if key in (DELETE_ALL, DELETE_ONE):
                button.configure(font=make_font(17))
            button.grid(row=i // 3, column=i % 3, padx=KEY_GAP // 2, pady=KEY_GAP // 2)


class TextKeys(customtkinter.CTkFrame):
    # 英字・数字のキー。いちばん下の行は 大文字/小文字・空白・1字消す・全部消す
    def __init__(self, parent, on_key):
        super().__init__(parent, fg_color="transparent")
        self.on_key = on_key
        self.capital = True   # 最初は大文字(ローマ字の氏名は大文字でもよい)
        self.letter_buttons = []

        for row_number, row in enumerate(TEXT_ROWS):
            line = customtkinter.CTkFrame(self, fg_color="transparent")
            line.pack(pady=KEY_GAP // 2)
            for key in row:
                button = make_key(line, key, lambda k=key: self.press(k), 70)
                button.pack(side="left", padx=KEY_GAP // 2)
                if key.isalpha():
                    self.letter_buttons.append(button)

        line = customtkinter.CTkFrame(self, fg_color="transparent")
        line.pack(pady=KEY_GAP // 2)
        self.case_button = make_sub_button(line, "", self.change_case, width=150, height=KEY_HEIGHT)
        self.case_button.pack(side="left", padx=KEY_GAP // 2)
        make_sub_button(line, "空白", lambda: on_key(" "), width=210, height=KEY_HEIGHT).pack(side="left", padx=KEY_GAP // 2)
        make_sub_button(line, DELETE_ONE, lambda: on_key(DELETE_ONE), width=170,
                        height=KEY_HEIGHT).pack(side="left", padx=KEY_GAP // 2)
        make_sub_button(line, DELETE_ALL, lambda: on_key(DELETE_ALL), width=150,
                        height=KEY_HEIGHT).pack(side="left", padx=KEY_GAP // 2)
        self.show_case()

    def press(self, key):
        if key.isalpha() and not self.capital:
            key = key.lower()
        self.on_key(key)

    def change_case(self):
        self.capital = not self.capital
        self.show_case()

    def show_case(self):
        # ボタンの文字を、今の大文字・小文字にそろえる
        for button in self.letter_buttons:
            letter = button.cget("text")
            if self.capital:
                button.configure(text=letter.upper())
            else:
                button.configure(text=letter.lower())
        if self.capital:
            self.case_button.configure(text="小文字にする")
        else:
            self.case_button.configure(text="大文字にする")


class KeyboardPanel(customtkinter.CTkFrame):
    # 今の画面の上に、画面いっぱいに重ねて出す(画面の子どもなので、画面が変わると一緒に消える)
    #   上の行: 何を入れるか / 入れた文字 / キャンセル / 決定
    #   下    : キー
    # キーはボタンが 40 個以上あり、作るのに時間がかかる(ラズパイだと 1 秒近く)。
    # なので 1 つの画面で 1 回だけ作って、使い回す(get_panel)。閉じるときは消さずに隠すだけ
    def __init__(self, screen, mode):
        super().__init__(screen, fg_color=WHITE, corner_radius=0)
        self.value = ""
        self.on_done = None
        self.max_length = None

        top = customtkinter.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(8, 6))
        self.title_label = make_label(top, "", 17, True)
        self.title_label.pack(side="left", padx=(0, 10))
        make_main_button(top, "決定", self.done, width=110).pack(side="right")
        make_sub_button(top, "キャンセル", self.close, width=130).pack(side="right", padx=8)

        self.value_label = customtkinter.CTkLabel(top, text="", height=KEY_HEIGHT, corner_radius=8, fg_color=WHITE,
                                                  text_color=TEXT_COLOR, font=make_font(22, True), anchor="w")
        self.value_label.pack(side="left", fill="x", expand=True)

        if mode == "number":
            NumberPad(self, self.press).pack(pady=(16, 0))
        else:
            TextKeys(self, self.press).pack()

    def open(self, title, value, on_done, max_length=None):
        self.title_label.configure(text=title)
        self.value = value
        self.on_done = on_done
        self.max_length = max_length
        self.show_value()
        self.place(x=0, y=0, relwidth=1, relheight=1)
        self.lift()

    def close(self):
        self.place_forget()

    def press(self, key):
        if key == DELETE_ONE:
            self.value = self.value[:-1]
        elif key == DELETE_ALL:
            self.value = ""
        elif self.max_length is None or len(self.value) < self.max_length:
            self.value += key
        self.show_value()

    def show_value(self):
        # 最後に「|」を付けて、どこに入るか分かるようにする
        self.value_label.configure(text=f" {self.value}|")

    def done(self):
        value = self.value.strip()
        self.close()
        self.on_done(value)


def get_panel(screen, mode):
    # この画面のキーボードを返す。まだなければ作る(画面ごと・種類ごとに 1 つ)
    if not hasattr(screen, "keyboard_panels"):
        screen.keyboard_panels = {}
    if mode not in screen.keyboard_panels:
        screen.keyboard_panels[mode] = KeyboardPanel(screen, mode)
    return screen.keyboard_panels[mode]


class TextField(customtkinter.CTkButton):
    # 入力欄(見た目は入力欄、中身はボタン)。押すとキーボードを出す
    #   get() で中身を取る。空のときは例(placeholder)を灰色で出す
    #   on_done: 決定したあとに呼ぶ(検索欄で、決定したらすぐ探すときなど)
    def __init__(self, parent, screen, title, placeholder="", value="", mode="text", max_length=None,
                 on_done=None, width=200, height=52):
        super().__init__(parent, text="", command=self.open_keyboard, width=width, height=height, corner_radius=8,
                         hover=False, fg_color=WHITE, border_width=2, border_color=BORDER_COLOR,
                         font=make_font(20), anchor="w")
        self.screen = screen
        self.title = title
        self.placeholder = placeholder
        self.mode = mode
        self.max_length = max_length
        self.on_done = on_done
        self.set(value)
        # 画面が出たあと、手が空いたときにキーボードを先に作っておく(押したときにすぐ出るように)
        screen.after(300, lambda: self.prepare_keyboard())

    def prepare_keyboard(self):
        if self.screen.winfo_exists():
            get_panel(self.screen, self.mode)

    def get(self):
        return self.value

    def set(self, value):
        self.value = value
        if value == "":
            self.configure(text=f" {self.placeholder}", text_color=SUB_TEXT_COLOR)
        else:
            self.configure(text=f" {value}", text_color=TEXT_COLOR)

    def open_keyboard(self):
        get_panel(self.screen, self.mode).open(self.title, self.value, self.keyboard_done, self.max_length)

    def keyboard_done(self, value):
        self.set(value)
        if self.on_done is not None:
            self.on_done()

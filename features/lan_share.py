# 追加機能: PC に記録を渡す(有線 LAN)
# 社内の決まりで無線のアクセスポイントにはできないので、LAN ケーブルでラズパイと PC を直接つなぐ。
# 管理画面の「PC に渡す」を押している間(SHARE_MINUTES 分)だけ、ラズパイが小さな Web ページを出す。
# PC のブラウザで http://<ラズパイのアドレス>:<ポート> を開き、画面に出た 4 桁の番号を入れると、
# exports/ の Excel・CSV をダウンロードできる。
#
# Flask などは使わず、Python の標準ライブラリ(http.server)だけで作っている。
# ページは別のスレッドで動かす(画面が固まらないように)。

import html
import logging
import random
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config
from core import export
from features import admin_log
from ui.gui_parts import BLUE, SUB_TEXT_COLOR, Screen, make_label

log = logging.getLogger(__name__)

SHARE_MINUTES = 5          # ページを出しておく時間
FILE_TYPES = (".xlsx", ".csv")


# ---- Web ページ ----

def list_files(folder):
    # 渡してよいファイルだけ(Excel と CSV)。新しい順
    if not folder.exists():
        return []
    files = [path for path in folder.iterdir() if path.is_file() and path.suffix in FILE_TYPES]
    files.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return files


def make_page(title, body):
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font-family:sans-serif;max-width:640px;margin:40px auto;font-size:18px}}
input,button{{font-size:24px;padding:6px 12px}} li{{margin:10px 0}}</style></head>
<body><h1>{html.escape(title)}</h1>{body}</body></html>"""


class ShareHandler(BaseHTTPRequestHandler):
    # 1 回のアクセスごとに作られる。server.code(4 桁の番号)と server.folder を使う

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(url.query)
        code = query.get("code", [""])[0]

        if url.path == "/":
            self.send_page(200, make_page("セキュアカメラ貸出 記録の受け取り", """
<p>ラズパイの画面に出ている 4 桁の番号を入れてください。</p>
<form action="/files"><input name="code" inputmode="numeric" maxlength="4" autofocus> <button>開く</button></form>"""))
            return

        if code != self.server.code:
            self.send_page(403, make_page("番号がちがいます", '<p><a href="/">戻る</a></p>'))
            return

        if url.path == "/files":
            items = []
            for path in list_files(self.server.folder):
                link = f"/download/{urllib.parse.quote(path.name)}?code={code}"
                items.append(f'<li><a href="{link}">{html.escape(path.name)}</a></li>')
            if not items:
                items.append("<li>ファイルがありません</li>")
            self.send_page(200, make_page("ダウンロードできるファイル",
                                          "<p>rental_log.xlsx が、いちばん新しい全部の記録です。</p><ul>"
                                          + "".join(items) + "</ul>"))
            return

        if url.path.startswith("/download/"):
            name = urllib.parse.unquote(url.path[len("/download/"):])
            # 一覧にある名前だけ渡す(「../」などで、ほかのファイルを取られないように)
            files = {path.name: path for path in list_files(self.server.folder)}
            if name not in files:
                self.send_page(404, make_page("ファイルがありません", '<p><a href="/">戻る</a></p>'))
                return
            data = files[name].read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(name))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            log.info("PC に渡した: %s", name)
            return

        self.send_page(404, make_page("ページがありません", '<p><a href="/">戻る</a></p>'))

    def send_page(self, status, page):
        data = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        pass   # アクセスのたびに画面へ出さない


def start_server(folder, port, code):
    # ページを別のスレッドで動かし始める。止めるときは server.shutdown()
    server = ThreadingHTTPServer(("0.0.0.0", port), ShareHandler)
    server.code = code
    server.folder = folder
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def stop_server(server):
    server.shutdown()
    server.server_close()


# ---- 画面 ----

class LanShareScreen(Screen):
    # 開いている間だけページを出す。画面を離れたら(時間切れも)止める
    idle_seconds = SHARE_MINUTES * 60

    def __init__(self, app, back):
        super().__init__(app)
        self.server = None
        self.show_title("PC に記録を渡す")
        self.add_left_button("止めて戻る", lambda: back(app))

        export.update_excel(app.database)   # いちばん新しい記録にしておく
        code = f"{random.randint(0, 9999):04d}"
        try:
            self.server = start_server(config.EXPORT_DIR, config.LAN_SHARE_PORT, code)
        except OSError as e:
            log.exception("PC に渡すページを出せませんでした")
            make_label(self.content_area, f"ページを出せませんでした({e})。少し待ってからやり直してください。",
                       17).pack(anchor="w")
            return
        log.info("PC に渡すページを出しました")
        admin_log.record(app, "PC に渡すページを出した")

        address = f"http://{config.LAN_ADDRESS}:{config.LAN_SHARE_PORT}"
        make_label(self.content_area, "LAN ケーブルでつないだ PC のブラウザで、次を開いてください", 17).pack(anchor="w")
        make_label(self.content_area, address, 26, True, BLUE).pack(anchor="w", pady=(6, 14))
        make_label(self.content_area, "番号を聞かれたら、次の 4 桁を入れてください", 17).pack(anchor="w")
        make_label(self.content_area, " ".join(code), 40, True).pack(anchor="w", pady=(4, 10))
        self.time_label = make_label(self.content_area, "", color=SUB_TEXT_COLOR)
        self.time_label.pack(anchor="w")
        self.seconds_left = SHARE_MINUTES * 60
        self.count_down()

    def count_down(self):
        minutes, seconds = divmod(self.seconds_left, 60)
        self.time_label.configure(text=f"あと {minutes} 分 {seconds:02d} 秒で止まります(この画面を離れても止まります)")
        if self.seconds_left <= 0:
            self.app.go_home()
            return
        self.seconds_left -= 1
        self.run_later(1000, self.count_down)

    def leave(self):
        if self.server is not None:
            stop_server(self.server)
            self.server = None
            log.info("PC に渡すページを止めました")
        super().leave()


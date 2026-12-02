# 追加機能: 管理者の操作の記録
# 管理画面で「誰が・いつ・何をしたか」を残す(登録、編集、削除、状態の直し、保存、アプリ終了など)。
# 貸出・返却の記録(logs)と同じく、追加するだけで書き換え・削除はしない。
# 今入っている管理者は app.admin_user(admin_screen.py の open_menu で入れる)。

import logging
from datetime import datetime

from core.db import TIME_FORMAT

log = logging.getLogger(__name__)


def create_table(database):
    database.execute("""
        CREATE TABLE IF NOT EXISTS admin_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT NOT NULL,
            admin_id INTEGER REFERENCES users (id),
            action TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT ''
        )
    """)


def add(database, admin, action, detail="", now=None):
    # 記録に失敗しても、管理の操作そのものは止めない(ログファイルには残す)
    if now is None:
        now = datetime.now()
    admin_id = None
    if admin is not None:
        admin_id = admin["id"]
    try:
        database.execute("INSERT INTO admin_logs (time, admin_id, action, detail) VALUES (?, ?, ?, ?)",
                         (now.strftime(TIME_FORMAT), admin_id, action, detail))
    except Exception:
        log.exception("管理者の操作を記録できませんでした: %s %s", action, detail)


def record(app, action, detail=""):
    # 画面から呼ぶ短い形
    add(app.database, app.admin_user, action, detail)


def list_recent(database, limit=None):
    # 新しい順。管理者の名前もつける(消した人でも名前は残っている)
    sql = """
        SELECT admin_logs.*, users.name AS admin_name, users.employee_number AS admin_number
        FROM admin_logs LEFT JOIN users ON users.id = admin_logs.admin_id
        ORDER BY admin_logs.id DESC
    """
    if limit is not None:
        sql += f" LIMIT {int(limit)}"
    return database.select_all(sql)

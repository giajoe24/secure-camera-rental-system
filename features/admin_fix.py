# 追加機能: 管理者による貸出状態の直し
# 鍵は戻っているのに、記録が「貸出中」のままになったとき(停電、スイッチの故障など)に、
# 管理者が「返却済み」にする。ロックは開けない。
# 記録は書き換えない。返却の「完了」の行を 1 行足し、返した人を管理者、メモに「管理者が直した」と残す。

from datetime import datetime

from core.db import DONE, RETURN, RentalError

FIX_NOTE = "管理者が返却済みにした(ロックは開けていない)"


def fix_return(database, admin, now=None):
    if now is None:
        now = datetime.now()
    conn = database.open()
    try:
        with conn:
            rental = database.find_current_rental(conn)
            if rental is None:
                raise RentalError("直すものがありません", "いまは貸し出されていません。")
            database.add_log(conn, RETURN, DONE, admin, note=FIX_NOTE, now=now)
    finally:
        conn.close()
    return rental

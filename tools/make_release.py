# 本番版を作る
#   python -m tools.make_release
# 本番で要るファイルだけを release/ にコピーする。PC で試す部品(pc_test.py)、エラーを試す部品(error_test.py)、
# 試すときの起動(dev.py)、テスト、資料は入れない。
# できた release/ をラズパイに置いて python main.py で起動する。元のファイルは変えない。

import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RELEASE_DIR = BASE_DIR / "release"

# まるごとコピーするフォルダ
FOLDERS = ["core", "ui", "features"]
# 1 つずつコピーするファイル
FILES = [
    "main.py",
    "config.py",
    "requirements-pi.txt",
    "tools/__init__.py",
    "tools/check_card_reader.py",   # 機器の確認用は、保守で使うので入れる
    "tools/check_switch.py",
    "tools/check_lock_pulse.py",
    "tools/check_buzzer.py",
]
# 本番版に入れてはいけないもの(入っていたら止める)
NOT_IN_RELEASE = ["pc_test", "error_test", "tools.dev", "tools import dev"]


def make_release():
    if RELEASE_DIR.exists():
        shutil.rmtree(RELEASE_DIR)   # 前に作ったものは消して作り直す
    RELEASE_DIR.mkdir()

    for folder in FOLDERS:
        shutil.copytree(BASE_DIR / folder, RELEASE_DIR / folder, ignore=shutil.ignore_patterns("__pycache__"))
    for file in FILES:
        target = RELEASE_DIR / file
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(BASE_DIR / file, target)

    # 念のため、試す用の部品を読み込んでいるファイルがないか確かめる
    for path in RELEASE_DIR.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for name in NOT_IN_RELEASE:
            if f"import {name}" in text or f"from {name}" in text:
                raise SystemExit(f"本番版に試す用の部品が入っています: {path.relative_to(RELEASE_DIR)} ({name})")

    count = len(list(RELEASE_DIR.rglob("*.py")))
    print(f"release/ に本番版を作りました({count} 個の .py)")
    print("ラズパイでは release/ の中で python main.py を実行します")


if __name__ == "__main__":
    make_release()

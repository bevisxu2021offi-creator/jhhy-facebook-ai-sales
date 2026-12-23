"""Standalone local snapshot. A restore never overwrites existing workspace data."""

from pathlib import Path
import argparse, json, os, sqlite3, time, sys

os.umask(0o077)
parser = argparse.ArgumentParser()
parser.add_argument("action", choices=["backup", "restore"])
parser.add_argument("file", nargs="?")
args = parser.parse_args()
dsn = os.getenv("DATABASE_URL")
if dsn:
    import psycopg

    conn = psycopg.connect(dsn)
else:
    conn = sqlite3.connect(os.getenv("DB", "data/local.db"))
try:
    with conn:
        conn.execute(Path("database/migrations/001.sql").read_text())
        row = conn.execute("SELECT payload FROM workspace WHERE id=1").fetchone()
        if args.action == "backup":
            if not row:
                sys.exit("没有数据")
            filename = Path(
                args.file or time.strftime("data/snapshot-%Y%m%d-%H%M%S.json")
            )
            with filename.open("x") as file:
                file.write(row[0])
            print(filename)
        else:
            if row:
                sys.exit("目标已初始化，拒绝覆盖")
            if not args.file:
                sys.exit("缺少快照路径")
            payload = Path(args.file).read_text()
            d = json.loads(payload)
            if not {"settings", "kb", "chats", "reports", "events", "costs"}.issubset(
                d
            ):
                sys.exit("快照结构错误")
            conn.execute(
                "INSERT INTO workspace VALUES(1," + ("%s" if dsn else "?") + ")",
                (payload,),
            )
            print("已恢复", len(d["chats"]), "个会话")
finally:
    conn.close()

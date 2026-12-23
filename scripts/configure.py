"""Initialize a private local .env. Never overwrite an existing file."""

import secrets, os
from pathlib import Path

os.umask(0o077)
values = Path(".env.example").read_text().splitlines()
with open(".env", "x") as f:
    for line in values:
        if line in (
            "ADMIN_KEY=",
            "STAFF_KEY=",
            "EXT_KEY=",
            "POSTGRES_PASSWORD=",
            "APP_PASSWORD=",
        ):
            line += secrets.token_hex(24)
        print(line, file=f)
print("已生成 .env，请从本机文件读取密钥。未开启外部连接。")

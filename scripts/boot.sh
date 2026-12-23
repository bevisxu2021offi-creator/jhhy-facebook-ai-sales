#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
for p in python3.12 python3.13 python3.14 python3 /Library/Frameworks/Python.framework/Versions/{3.12,3.13,3.14}/bin/python3; do
 if command -v "$p" >/dev/null && "$p" -c 'import sys;sys.exit(not ( (3,12)<=sys.version_info[:2]<=(3,14)))';then exec "$p" scripts/local.py "$1";fi
done
if command -v uv >/dev/null;then exec uv run --no-project --python 3.12 scripts/local.py "$1";fi
if [ "$(uname -s)" != Darwin ]; then echo "Python 3.12–3.14 or uv required.";exit 1;fi
case "$(uname -m)" in
 arm64) arch=aarch64; sha=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1;;
 x86_64) arch=x86_64; sha=07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45;;
 *) exit 1;;
esac
umask 077
tools="$HOME/Library/Application Support/JHHY Sales Assistant/tools"
mkdir -p "$tools"
if [ ! -x "$tools/uv-0.14.0" ];then
 tmp=$(mktemp -d)
 curl -fLsS --proto '=https' --retry 2 "https://github.com/astral-sh/uv/releases/download/0.14.0/uv-$arch-apple-darwin.tar.gz" -o "$tmp/uv.tar.gz"
 [ "$(shasum -a 256 "$tmp/uv.tar.gz" | cut -d' ' -f1)" = "$sha" ] || { echo 'Checksum mismatch';exit 1; }
 tar xzf "$tmp/uv.tar.gz" -C "$tmp" "uv-$arch-apple-darwin/uv"
 mv "$tmp/uv-$arch-apple-darwin/uv" "$tools/uv-0.14.0"
fi
exec "$tools/uv-0.14.0" run --no-project --python 3.12 scripts/local.py "$1"

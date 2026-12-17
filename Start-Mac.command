#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
here="$PWD"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ -d "$here/Quota Pals.app" ]]; then
    open "$here/Quota Pals.app"
    exit 0
fi
if [[ "$(uname -s)" != Darwin ]]; then
    echo "請在 macOS 使用這個啟動檔。"
    exit 1
fi
if [[ "$(sw_vers -productVersion | cut -d. -f1)" -lt 12 ]]; then
    echo "需要 macOS 12 或更新版本。"
    exit 1
fi
tmp="$(mktemp -d -t quotapals)"
trap 'rm -rf -- "$tmp"' EXIT
trap 'echo "建立失敗。請確認網路與資料夾的寫入權限，並查看上方訊息。"' ERR
echo "首次執行將使用 uv 下載 Python 3.12、Qt 與 PyInstaller，建立 Quota Pals.app。"
echo "這需要幾分鐘，完成後即可直接開啟 app。"
case "$(uname -m)" in
    arm64)
        cpu=aarch64
        sha=fd5de59c5e2bb987ee79ecfc4176973a0ad0befa8a8833e2dbf09a17678a6c21 ;;
    x86_64)
        cpu=x86_64
        sha=75e3ab5a3697d6dcc63c1a164d22e1737b7f3d14f81ee0a139eae6727f95def5 ;;
    *) echo "不支援這個處理器。"; exit 1 ;;
esac
cd "$tmp"
archive="uv-$cpu-apple-darwin"
curl -fLSs --retry 3 --proto '=https' "https://github.com/astral-sh/uv/releases/download/0.13.15/$archive.tar.gz" -o uv.tar.gz
printf '%s  uv.tar.gz\n' "$sha" | shasum -a 256 -c -
tar -xzf uv.tar.gz "$archive/uv"
uv="$tmp/$archive/uv"
export UV_PYTHON_INSTALL_DIR="$tmp/runtime" UV_CACHE_DIR="$tmp/cache" UV_HTTP_TIMEOUT=180
"$uv" venv --managed-python --python 3.12 "$tmp/venv"
py="$tmp/venv/bin/python"
"$uv" pip install --python "$py" "PySide6-Essentials==6.9.3" "pyinstaller==6.22.3"
"$py" -m PyInstaller --windowed --onedir --noconfirm --name "Quota Pals" \
    --osx-bundle-identifier "app.quotapals.desktop" --icon "$here/src/QuotaPals.icns" \
    --add-data "$here/src/atelier:atelier" \
    --exclude-module tkinter --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick \
    --distpath "$tmp/release" --workpath "$tmp/build" "$here/src/main.py"
built="$tmp/release/Quota Pals.app"
test -x "$built/Contents/MacOS/Quota Pals"
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$built/Contents/Info.plist" || /usr/libexec/PlistBuddy -c "Set :LSUIElement true" "$built/Contents/Info.plist"
/usr/bin/codesign --force --sign - "$built"
/usr/bin/codesign --verify "$built"
ditto "$built" "$here/Quota Pals.app"
open "$here/Quota Pals.app"
echo "完成！以後直接打開 Quota Pals.app 即可。"


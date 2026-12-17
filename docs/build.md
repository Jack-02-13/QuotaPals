# 從原始碼執行 Quota Pals

一般使用者可以直接[下載發行版](https://github.com/Jack-02-13/QuotaPals/releases/latest)。以下指令都從專案根目錄執行，使用 Python 3.12 和獨立的虛擬環境。

## Windows x64

在 PowerShell 執行以下指令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PySide6-Essentials==6.12.1 PyInstaller==6.22.3
.\.venv\Scripts\python.exe src\main.py
```

結束桌寵後，可以執行測試並建立 `dist\QuotaPals.exe`。

```powershell
.\.venv\Scripts\python.exe src\test_pals.py -v
.\.venv\Scripts\python.exe -m PyInstaller --windowed --onefile --name QuotaPals --icon src/QuotaPals.ico --add-data "src/atelier/*.png:atelier" --exclude-module PIL --exclude-module tkinter --exclude-module PySide6.QtNetwork --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick src/main.py
```

## macOS 12 以上

在終端機執行 `bash Start-Mac.command` 可建置和開啟 `Quota Pals.app`。請使用可寫入的資料夾。若已有同名 App，啟動檔會直接開啟它。首次建置會下載 uv、Python、Qt 和 PyInstaller。Apple Silicon 的離線建置版另附安裝元件及專用啟動檔。

若已安裝 Python 3.12，也可以直接執行原始碼。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install PySide6-Essentials==6.9.3
.venv/bin/python src/test_pals.py -v
.venv/bin/python src/main.py
```

## 測試與設定

- 開發時可在執行測試前設定 `QT_QPA_PLATFORM=offscreen`，讓測試在背景繪製介面。實際啟動桌寵時請使用正常的桌面環境。
- 直接執行 `main.py` 會沿用本機的偏好設定。請先關閉正在執行的桌寵。「登入時自動啟動」僅在打包版提供。
- `src/quota.py` 透過官方 CLI 查詢額度。Windows 背景查詢僅對 `agy usage --json` 子程序設定 [AGY_CLI_DISABLE_AUTO_UPDATE=true](https://antigravity.google/docs/cli/troubleshooting/)，避免更新程序開啟新視窗。
- `src/main.py` 處理桌面互動，`src/wardrobe.py` 管理試穿與收藏。`src/atelier/` 包含插畫，`src/sprites.py` 和 `src/dye.py` 定義各套造型的眼睛位置及染色區域。

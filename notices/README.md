# 第三方元件

Quota Pals 的 Windows 執行檔使用 Python 3.12、PyInstaller 6.22.3、PySide6 Essentials 6.12.1、shiboken6 及 Qt。Mac 版建置時使用 PySide6 Essentials 6.9.3。下列文件是隨附元件的授權說明，適用範圍以各元件的原始聲明為準。

| 元件 | 授權文字 | 專案與原始碼 |
| --- | --- | --- |
| Python | [Python 授權](Python.txt) | [CPython](https://github.com/python/cpython) |
| PyInstaller | [PyInstaller 授權與例外條款](PyInstaller.txt) | [PyInstaller](https://github.com/pyinstaller/pyinstaller) |
| Qt、PySide6、shiboken6 | [LGPL v3](LGPL-3.0.txt) 和 [GPL v3](GPL-3.0.txt) | [Qt](https://download.qt.io/official_releases/qt/) 和 [Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/) |

若要替換 Qt 或 PySide6，可以在獨立環境中安裝相容版本，再依[建置說明](../docs/build.md)重新打包。Mac 離線包另附 [python-build-standalone](https://github.com/astral-sh/python-build-standalone) 與建置用的 Python 套件，相關授權隨各套件提供。

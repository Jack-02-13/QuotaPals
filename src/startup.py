"""Per-user login item for the packaged desktop application.

The location belongs to the current user. Reading the menu creates nothing.
"""
from __future__ import annotations
import os
import plistlib
import sys
from dataclasses import dataclass
from pathlib import Path
from PySide6.QtCore import QFile, QFileInfo

LABEL="app.quotapals.desktop"

@dataclass(frozen=True)
class LoginItem:
    entry: Path
    target: Path

    @classmethod
    def current(cls):
        if not getattr(sys,"frozen",False):
            return None
        exe=Path(sys.executable).resolve()
        if sys.platform=="win32":
            import ctypes
            folder=ctypes.create_unicode_buffer(260)
            # CSIDL_STARTUP, including redirected user profiles.
            if ctypes.windll.shell32.SHGetFolderPathW(None,7,None,0,folder)!=0 or not folder.value:
                return None
            return cls(Path(folder.value)/"Quota Pals.lnk",exe)
        if sys.platform=="darwin":
            app=next((p for p in exe.parents if p.suffix==".app"),None)
            if app:
                return cls(Path.home()/"Library"/"LaunchAgents"/(LABEL+".plist"),app)
        return None

    def registered_target(self):
        if self.entry.suffix==".lnk":
            dest=QFileInfo(str(self.entry)).symLinkTarget()
            return Path(dest) if dest else None
        try:
            info=plistlib.loads(self.entry.read_bytes())
            if isinstance(info,dict) and info.get("Label")==LABEL and info.get("RunAtLoad") is True:
                args=info.get("ProgramArguments")
                if (isinstance(args,list) and len(args)==3 and args[:2]==["/usr/bin/open","-g"]
                        and isinstance(args[2],str)):
                    return Path(args[2])
        except (OSError,ValueError,plistlib.InvalidFileException):
            pass
        return None

    def enabled(self):
        return self.registered_target()==self.target

    def set_enabled(self,active):
        old=self.registered_target()
        if not active:
            if old==self.target:
                self.entry.unlink(missing_ok=True)
            return
        if old==self.target:
            return
        if not self.target.exists():
            raise OSError("找不到程式，請確認檔案位置。")
        if os.path.lexists(self.entry):
            # Repair an obsolete path after moving this application. Never
            # overwrite an unrelated shortcut or another installed copy.
            if not old or old.name!=self.target.name or old.exists() or self.entry.is_symlink():
                raise OSError("已有同名的啟動項目，請先檢查 "+str(self.entry))
            self.entry.unlink()
        self.entry.parent.mkdir(parents=True,exist_ok=True)
        if self.entry.suffix==".lnk":
            if not QFile.link(str(self.target),str(self.entry)):
                raise OSError("無法建立 Windows 啟動捷徑。")
        else:
            data={"Label":LABEL,"ProgramArguments":["/usr/bin/open","-g",str(self.target)],
                  "RunAtLoad":True}
            with self.entry.open("xb") as f:
                plistlib.dump(data,f)
        if not self.enabled():
            raise OSError("無法確認這個登入項目，請檢查 "+str(self.entry))

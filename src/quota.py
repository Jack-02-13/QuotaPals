"""Read-only adapters. Each CLI handles its own account and sign-in."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import json, math, os, re, subprocess, sys, threading
from pathlib import Path

WIN = sys.platform == "win32"
HOME = Path.home()
AGY_URL = "https://antigravity.google/docs/cli/getting-started/"
CODEX_URL = "https://developers.openai.com/codex/cli/"
@dataclass(frozen=True)
class Meter:
    group: str
    window: str
    percent: float
    reset: float | None = None

    @property
    def key(self):
        return f"{self.group} · {self.window}"

    @property
    def value(self):
        if 0 < self.percent < 1:
            return "<1%"
        return f"{math.floor(self.percent + .000001)}%"

    def when(self):
        if self.reset is None:
            return "未提供時間"
        return datetime.fromtimestamp(self.reset).strftime("%m/%d %H:%M")

class Unavailable(Exception):
    pass

def stamp(v):
    try:
        if isinstance(v, str) and not v.isdigit():
            t = datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
        else:
            t = float(v)
            if t > 1e12:
                t /= 1000
        if 0 < t < 253370764800:
            datetime.fromtimestamp(t)
            return t
    except (TypeError, ValueError, OSError, OverflowError):
        pass
    return None

def percent(v, factor=1):
    if v is None or isinstance(v, bool):
        return None
    try:
        n = float(v) * factor
        if 0 <= n <= 100:
            return n
    except (ValueError, TypeError):
        pass
    return None

def codex_rows(result):
    bucket = (result.get("rateLimitsByLimitId") or {}).get("codex") or result.get("rateLimits") or {}
    out = []
    for slot, label in (("primary", "主要"), ("secondary", "次要")):
        data = bucket.get(slot) or {}
        n = percent(data.get("usedPercent"))
        if n is None:
            continue
        mins = data.get("windowDurationMins")
        label = {300:"5 小時", 10080:"每週", 1440:"每日"}.get(mins, f"{mins} 分鐘" if mins else label)
        out.append(Meter("Codex", label, 100-n, stamp(data.get("resetsAt"))))
    return out

def period(name):
    key = name.lower().replace("_", " ").replace("-", " ")
    if "week" in key or "週" in key:
        return "每週"
    if re.search(r"(5|five)\s*h", key) or "5 小時" in key:
        return "5 小時"
    if "day" in key or "daily" in key:
        return "每日"
    return re.sub(r"(?i)\s*(limit|remaining)\b", "", name).strip() or "額度"

def agy_rows(result):
    # Official agy usage emits a tab-separated response alongside command.data.
    out = []
    for line in (result.get("response") or "").splitlines():
        cols = [c.strip() for c in line.split("\t")]
        if len(cols) < 3:
            cols = re.split(r" {2,}", line.strip())
        if len(cols) >= 3 and cols[2].endswith("%") and "used" not in cols[1].lower():
            n = percent(cols[2][:-1])
            if n is not None and cols[0]:
                out.append(Meter(cols[0], period(cols[1]), n, stamp(cols[3]) if len(cols)>3 else None))
    if out:
        return out
    groups = ((result.get("command") or {}).get("data") or result).get("groups") or []
    for g in groups:
        name = g.get("name") or g.get("display_name") or g.get("id") or "Antigravity"
        for b in g.get("buckets") or g.get("limits") or []:
            n = percent(b.get("remaining_fraction", b.get("remainingFraction")), 100)
            if n is None:
                n = percent(b.get("remaining_percent", b.get("remainingPercent")))
            if n is not None:
                out.append(Meter(name, period(b.get("window") or b.get("name") or b.get("id") or ""),
                                 n, stamp(b.get("reset_time") or b.get("resetTime"))))
    return out

def pick(rows, key=""):
    if key:
        return next((x for x in rows if x.key == key), None)
    preferred = [x for x in rows if "gemini" in x.group.lower()]
    return min(preferred or rows, key=lambda x:x.percent, default=None)

def find_cli(name):
    exe = name + (".exe" if WIN else "")
    dirs = [HOME/".local/bin", HOME/".agy/bin", HOME/".codex/bin"]
    if WIN:
        local = Path(os.getenv("LOCALAPPDATA", HOME/"AppData/Local"))
        dirs += [local/"agy/bin", local/"Programs/Codex/resources"]
    else:
        dirs += [Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/Applications/Codex.app/Contents/Resources"),
                 HOME/"Applications/Codex.app/Contents/Resources", HOME/".volta/bin",
                 HOME/".bun/bin", HOME/".npm-global/bin"]
        dirs += sorted((HOME/".nvm/versions/node").glob("*/bin"), reverse=True)
    paths = [Path(d) for d in os.get_exec_path() if d and Path(d).is_absolute()]
    for folder in paths + dirs:
        file = folder / exe
        if file.is_file() and os.access(file, os.X_OK):
            return str(file)
    if WIN and name == "codex":
        npm = Path(os.getenv("APPDATA", HOME/"AppData/Roaming"))/"npm"
        for path in [npm]+paths:
            root = path/"node_modules/@openai/codex"
            if root.is_dir():
                for p in root.glob("**/vendor/*/bin/codex.exe"):
                    return str(p)
        for p in sorted(Path(os.getenv("ProgramFiles", "C:/Program Files")).glob("WindowsApps/OpenAI.Codex_*/app/resources/codex.exe"), reverse=True):
            if p.is_file():
                return str(p)
    return None


def _launch(argv):
    env = os.environ.copy()
    if not WIN:
        env["PATH"] = os.pathsep.join([env.get("PATH", ""), str(Path(argv[0]).parent),
                                 "/usr/local/bin", "/opt/homebrew/bin", str(HOME/".local/bin")])
    return subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            cwd=HOME, env=env, creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0)

def _error(s, name):
    msg = s.lower()
    if any(w in msg for w in ("sign in", "login", "log in", "unauthorized", "not authenticated", "401", "please authenticate", "authentication required")):
        return Unavailable("請登入")
    if "api key" in msg:
        return Unavailable("需帳號登入")
    if "unknown command" in msg or "unknown flag" in msg:
        return Unavailable("請更新 CLI")
    return Unavailable("查詢失敗")

def read_codex(path):
    messages = [
        dict(id=1, method="initialize", params=dict(clientInfo=dict(name="quota_pals", title="Quota Pals", version="1.0.0"))),
        dict(method="initialized"),
        dict(id=2, method="account/rateLimits/read", params={})]
    with _launch([path, "app-server", "--listen", "stdio://"]) as p:
        timer = threading.Timer(25, p.kill)
        timer.daemon = True
        timer.start()
        try:
            p.stdin.write(b"".join((json.dumps(m)+"\n").encode() for m in messages))
            p.stdin.flush()
            for line in p.stdout:
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if obj.get("error") and obj.get("id") in (1, 2):
                    raise _error(str(obj["error"]), "codex")
                if obj.get("id") == 2:
                    return codex_rows(obj.get("result") or {})
            raise Unavailable("連線失敗")
        finally:
            timer.cancel()
            try:
                p.stdin.close()
                p.wait(timeout=1.5)
            except (subprocess.TimeoutExpired, OSError):
                p.kill()

def read_agy(path):
    # On Windows agy's updater can open its own terminal even with CREATE_NO_WINDOW.
    # Limit the opt-out to this background usage check, leaving login and manual runs alone.
    env = dict(os.environ, AGY_CLI_DISABLE_AUTO_UPDATE="true") if WIN else None
    result = subprocess.run([path,"usage","--json"], cwd=HOME, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                            creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0, timeout=28)
    if result.returncode:
        raise _error((result.stderr+result.stdout).decode(errors="replace"), "agy")
    s = result.stdout.decode("utf-8-sig",errors="replace")
    try:
        obj = json.loads(s)
    except ValueError:
        obj = next((json.loads(line) for line in reversed(s.splitlines()) if line.startswith("{") and line.endswith("}")), {})
    if obj.get("error"):
        raise _error(str(obj["error"]), "agy")
    return agy_rows(obj)

def query(name):
    try:
        path = find_cli(name)
        if not path:
            return [], "缺少 CLI"
        rows = (read_codex if name=="codex" else read_agy)(path)
        return rows, "" if rows else "無百分比"
    except Unavailable as e:
        return [], str(e)
    except subprocess.TimeoutExpired:
        return [], "連線逾時"
    except OSError:
        return [], "無法啟動"
    except (ValueError, KeyError, TypeError, AttributeError):
        return [], "格式不符"



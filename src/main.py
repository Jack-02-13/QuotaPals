"""Quota Pals — two independently draggable, transparent desktop widgets."""
from __future__ import annotations
from datetime import datetime
import os, sys, time, threading, subprocess, tempfile, shlex, math
from pathlib import Path
from PySide6.QtCore import (Qt, QTimer, Signal, QObject, QPoint, QRect, QUrl,
                             QLockFile, QStandardPaths, QSettings, QEvent)
from PySide6.QtGui import (QPainter, QPixmap, QIcon, QCursor, QDesktopServices,
                            QColor, QFont, QActionGroup, QFontDatabase)
from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QSystemTrayIcon, QMessageBox, QInputDialog, QLineEdit)
from quota import query, pick, find_cli, CODEX_URL, AGY_URL, WIN
from looks import Look
from startup import LoginItem
from wardrobe import Wardrobe
from art import draw, Ink, badge, mini_badge, draw_zoom, face_center, dual_badge, fit

APP = "Quota Pals"
SCALES = tuple(n / 100 for n in (30,35,40,45,50,55,60,65,70,85,100,125,150))
HOLD_DELAY = .21
TAP_WINDOW = .36
DEFLATE = .27

def magnification(steps):
    # Slow at first, then accelerating. No ceiling on the logical size.
    return 1.+steps*(.32+.012*steps)

class Balloon:
    """One pressure curve per pal. Absolute timestamps keep the timing independent of FPS."""
    def __init__(self):
        self.value=self.start=self.target=0.
        self.pressed=None
        self.changed=self.expire=-100.

    def press(self,now):
        self.advance(now)
        if now>=self.expire:self.target=self.start=self.value
        self.pressed=now
        self.expire=float('inf')

    def holding(self,now):
        return self.pressed is not None and now-self.pressed>=HOLD_DELAY

    def advance(self,now):
        if self.holding(now):
            self.value=self.target+max(0.,now-self.pressed-HOLD_DELAY)*4.5
        elif now>=self.expire:
            t=min(1.,(now-self.expire)/DEFLATE)
            self.value=(1.+self.target)**(1-t*t*(3-2*t))-1.
            if t>=1:self.target=self.start=0.
        else:
            t=min(1.,max(0.,(now-self.changed)/.105))
            self.value=self.start+(self.target-self.start)*(1-(1-t)**3)
        return self.value

    def release(self,now,drag=False):
        held=self.holding(now)
        if not drag:self.advance(now)
        self.pressed=None
        self.changed=now
        self.start=self.value
        if held or drag:
            self.target=self.value
            self.expire=now
        else:
            self.target+=1.
            self.expire=now+TAP_WINDOW
        return not (held or drag)
W = Qt.WindowType
A = Qt.WidgetAttribute
LEFT = Qt.MouseButton.LeftButton
RIGHT = Qt.MouseButton.RightButton
NAMES={"codex":"Codex", "agy":"Antigravity"}
TITLES={"codex":"小雲", "agy":"星芒"}
NOTES = {"請登入":"請按右鍵登入官方 CLI", "需帳號登入":"請用訂閱帳號登入 CLI",
         "缺少 CLI":"右鍵開啟官方安裝說明", "請更新 CLI":"右鍵開啟官方安裝說明",
         "連線失敗":"請檢查網路後重試", "查詢失敗":"檢查網路或登入狀態後再試",
         "無百分比":"帳號沒有提供百分比額度", "格式不符":"請確認官方 CLI 版本",
         "連線逾時":"請檢查網路後重試", "無法啟動":"請檢查 CLI 是否可以執行",
         "請重選":"右鍵選擇目前可用的額度"}
MENU_STYLE = """
QMenu {background:#172441; color:#e6f3ff; padding:6px; border:1px solid #516582; border-radius:10px;}
QMenu::item {padding:7px 24px; border-radius:5px;}
QMenu::item:selected {background:#335681; color:white;}
QMenu::item:disabled {color:#93d5ed;}
QMenu::separator {height:1px; background:#394c6c; margin:5px 9px;}
"""
def ui_font(size):
    names=QFontDatabase.families()
    font=QFont(next((f for f in ("Microsoft JhengHei UI","PingFang TC","Noto Sans CJK TC") if f in names),"Sans Serif"))
    font.setPixelSize(size)
    return font

def screen_for(pos):
    return (QApplication.screenAt(pos) or QApplication.primaryScreen()).availableGeometry()

def bound(pos,w,h,area):
    return QPoint(max(area.x(),min(pos.x(),area.right()+1-w)),
                  max(area.y(),min(pos.y(),area.bottom()+1-h)))

def make_icon(cat=True):
    pm=QPixmap(256,256);pm.fill(Qt.GlobalColor.transparent)
    with QPainter(pm) as p:
        p.scale(1.25,1.25);p.translate(-19,-10)
        draw(p,cat,1.3,show_badge=False)
    return QIcon(pm)

def menu():
    m=QMenu()
    m.setFont(ui_font(14))
    if sys.platform!="darwin":
        m.setStyleSheet(MENU_STYLE)
    return m

class Details(QWidget):
    def __init__(self,pet):
        super().__init__(None,W.ToolTip|W.FramelessWindowHint|W.WindowStaysOnTopHint|W.WindowTransparentForInput)
        self.setAttribute(A.WA_TranslucentBackground)
        self.setAttribute(A.WA_ShowWithoutActivating)
        self.setAttribute(A.WA_TransparentForMouseEvents)
        self.pet=pet
    def present(self):
        pet=self.pet
        area=screen_for(pet.geometry().center())
        self.resize(min(348,area.width()),98+max(len(pet.rows),1)*31+(24 if pet.error and pet.rows else 0))
        g=pet.geometry()
        x=g.center().x()-self.width()//2
        y=g.y()-self.height()+8
        if y<area.top():
            x=g.left()-self.width() if g.center().x()>area.center().x() else g.right()
            y=g.center().y()-self.height()//2
        self.move(bound(QPoint(x,y),self.width(),self.height(),area))
        self.update();self.show()
    def paintEvent(self,event):
        with QPainter(self) as p:
            d=Ink(p); pet=self.pet; w=self.width()
            accent="#ded0ff" if pet.cat else "#b1e6ff"
            d.box(1,1,w-2,self.height()-2,16,"#fb19191c" if pet.cat else "#fb101b34","#9c9fbedc",1.3)
            title=fit(NAMES[pet.name]+"  /  "+pet.nickname,w-141,16,700)
            d.text(15,7,w-141,26,title,16,"#ffffff",700,Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
            stamp=pet.updated.strftime("%H:%M") if pet.updated else ""
            d.text(w-135,8,119,24,"更新中…" if pet.busy else ("更新於 "+stamp if stamp else "尚未同步"),12,"#a9bfdf",500,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            d.text(16,36,156,20,"額度群組與週期",12,"#a9bfdf",500,Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
            d.text(w-168,36,55,20,"剩餘",12,"#a9bfdf",500)
            d.text(w-111,36,96,20,"重置時間",12,"#a9bfdf",500)
            y=59
            for item in pet.rows:
                active=item in pet.display_rows
                if active:
                    d.box(9,y,w-18,28,7,"#414144" if pet.cat else "#284268")
                title=item.key.replace("Gemini Models","Gemini").replace("Claude and GPT models","Claude + GPT").replace("Claude and GPT Models","Claude + GPT")
                p.setFont(ui_font(12))
                title=p.fontMetrics().elidedText(title,Qt.TextElideMode.ElideRight,w-187)
                d.text(16,y,w-184,27,title,12,"#ffffff",600,Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
                d.text(w-168,y,55,27,item.value,14,accent if active else "#e0edfc",700)
                d.text(w-111,y,96,27,item.when(),13,"#e0edfc",500)
                y+=31
            if pet.error or not pet.rows:
                hint=NOTES.get(pet.error,"正在讀取官方額度…")
                d.text(10,y,w-20,24,hint,13,"#ffcf94" if pet.error else "#9fd5ff",600)
            d.text(10,self.height()-33,w-20,25,"~ 上次成功讀值，請重新整理" if pet.stale else "右鍵切換額度或重新整理  ·  本機時間",12,"#abc3e4",500)

class Feed(QObject):
    done=Signal(str,object,str)
    def __init__(self):
        super().__init__()
        self.lock=threading.Lock()
        self.active=set()
    def fetch(self,name):
        with self.lock:
            if name in self.active:
                return
            self.active.add(name)
        def work():
            try:
                rows,err=query(name)
            except Exception:
                rows,err=[],"查詢失敗"
            finally:
                with self.lock:
                    self.active.discard(name)
            try:
                self.done.emit(name,rows,err)
            except RuntimeError:
                pass
        threading.Thread(target=work,daemon=True,name="usage-"+name).start()

class Pet(QWidget):
    def __init__(self,host,name):
        super().__init__(None,W.Tool|W.FramelessWindowHint|W.WindowStaysOnTopHint|W.WindowDoesNotAcceptFocus)
        self.setWindowTitle(APP+" • "+NAMES[name])
        self.setAttribute(A.WA_TranslucentBackground)
        self.setAttribute(A.WA_ShowWithoutActivating)
        self.setAttribute(A.WA_MacAlwaysShowToolWindow)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.host=host; self.name=name; self.cat=name=="codex"
        self.look=Look.load(host.cfg.value(name+"/look","",str),self.cat)
        self.rows=[]; self.error=""; self.updated=None; self.busy=False
        self.selection=host.cfg.value(name+"/selection","",str)
        self.dual=host.cfg.value(name+"/dual",False,bool)
        self.custom=host.cfg.value(name+"/nickname","",str).strip()
        self.down=None; self.drag=False; self.hover=False; self.badge_hover=False
        self.balloon=Balloon()
        self.rest=None
        self.puff=0.
        self.tap_point=None
        self.gaze=(0.,0.);self.last=-100.;self.combo=0
        self.info=Details(self)
        self.info_timer=QTimer(self);self.info_timer.setSingleShot(True)
        self.info_timer.timeout.connect(self.details)
        self.clock=QTimer(self);self.clock.timeout.connect(self.tick)
        self.clock.setInterval(50)
        self.set_scale(host.stored_scale(name))
        pos=host.cfg.value(name+"/pos")
        if isinstance(pos,QPoint):
            self.move(bound(pos,self.width(),self.height(),screen_for(pos+self.rect().center())))
        else:
            self.home()
    @property
    def selected(self):
        return pick(self.rows,self.selection)
    @property
    def nickname(self):
        return self.custom or TITLES[self.name]
    @property
    def display_rows(self):
        item=self.selected
        if not item:return []
        if not self.dual:return [item]
        others=[r for r in self.rows if r.group==item.group and r.window!=item.window]
        order=lambda r:{"5 小時":0,"每日":1,"每週":2}.get(r.window,3)
        return sorted([item]+sorted(others,key=order)[:1],key=order)
    def set_dual(self,enabled):
        self.dual=enabled
        self.host.cfg.setValue(self.name+"/dual",enabled)
        self.update_badge()
    def set_name(self,value):
        self.custom=" ".join(value.split())[:16].strip()
        self.host.cfg.setValue(self.name+"/nickname",self.custom)
        self.update_badge()
    def update_badge(self):
        self.host.cfg.sync()
        self.host.update_tip()
        self.layout_badge()
        self.update()
    def badge_height(self):
        return (96 if self.custom else 70) if len(self.display_rows)>1 else (76 if self.custom and self.scale<.7 else 50)
    def layout_badge(self):
        if self.puff or self.down is not None:return
        h=round((194+self.badge_height())*self.scale)
        if h==self.height():return
        self.resize(self.width(),h)
        self.move(bound(self.pos(),self.width(),h,screen_for(self.geometry().center())))
        self.save_pos()
    @property
    def stale(self):
        return bool(self.error and self.selected)
    def home(self):
        self.settle()
        area=QApplication.primaryScreen().availableGeometry()
        neighbor=round(240*self.host.stored_scale("agy")) if self.cat else 0
        gap=neighbor-round(.09*min(neighbor,self.width()))
        left=area.right()-self.width()-gap-10
        self.move(bound(QPoint(left,area.bottom()-self.height()-5),self.width(),self.height(),area))
        self.save_pos()
    def save_pos(self):
        self.host.cfg.setValue(self.name+"/pos",self.rest.topLeft() if self.rest else self.pos())
    def set_scale(self,scale):
        self.settle()
        prev=self.geometry()
        initialized=hasattr(self,"scale")
        self.scale=self.body_scale=scale
        self.resize(round(240*scale),round((194+self.badge_height())*scale))
        if initialized:
            pos=prev.center()-self.rect().center()
            self.move(bound(pos,self.width(),self.height(),screen_for(prev.center())))
            self.save_pos()
    def showEvent(self,e):
        self.clock.start()
    def hideEvent(self,e):
        self.clock.stop()
        self.settle()
        self.dismiss()
    def closeEvent(self,e):
        if not self.host.closing:
            e.ignore();self.host.quit()
    def refresh(self):
        if self.busy: return
        self.busy=True
        self.host.feed.fetch(self.name)
        self.update()
    def received(self,rows,err):
        self.busy=False
        if rows:
            self.rows=rows;self.updated=datetime.now()
            if not self.selected: err="請重選"
        elif err in ("請登入","需帳號登入","缺少 CLI","無百分比"):
            self.rows=[];self.updated=None
        self.error=err
        self.layout_badge()
        if self.info.isVisible():self.info.present()
        self.update()
    def choose(self,key):
        self.selection=key
        self.host.cfg.setValue(self.name+"/selection",key)
        if self.error=="請重選":self.error=""
        self.update_badge()
    def details(self):
        if self.isVisible() and not self.drag and self.badge_hover:
            self.info.present()
    def dismiss(self):
        self.info_timer.stop(); self.info.hide(); self.badge_hover=False
    def settle(self):
        self.down=None;self.drag=False
        self.balloon=Balloon()
        self.set_pressure(0.)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    def set_pressure(self,amount):
        self.puff=amount
        if amount<=0:
            if self.rest is not None:
                frame=self.rest
                self.rest=None
                self.body_scale=self.scale
                self.setGeometry(frame)
                self.layout_badge()
            return
        if self.rest is None:
            self.rest=self.geometry()
        base=self.rest
        area=screen_for(base.center())
        # Only intersect the paint surface with the screen. Never clamp the pivot.
        self.body_scale=self.scale*magnification(amount)
        focus=face_center(self.cat)
        cx=base.x()+120*self.scale
        cy=base.y()+focus*self.scale
        x=max(area.x(),math.floor(cx-120*self.body_scale))
        y=max(area.y(),math.floor(cy-focus*self.body_scale))
        right=min(area.right()+1,math.ceil(cx+120*self.body_scale))
        bottom=min(area.bottom()+1,math.ceil(cy+(194-focus)*self.body_scale+self.badge_height()*self.scale))
        frame=QRect(x,y,right-x,bottom-y)
        if self.geometry()!=frame:
            self.setGeometry(frame)
    def local_center(self):
        offset=self.rest.topLeft()-self.pos() if self.rest is not None else QPoint()
        return offset.x()+120*self.scale,offset.y()+face_center(self.cat)*self.scale
    def badge_top(self):
        cx,cy=self.local_center()
        return cx,cy+(194-face_center(self.cat))*self.body_scale
    def on_badge(self,point):
        cx,y=self.badge_top()
        return point.y()>=y and abs(point.x()-cx)<=110*self.scale
    def tick(self):
        now=time.monotonic()
        if not self.drag:
            self.set_pressure(self.balloon.advance(now))
        active=self.puff>0 or self.balloon.pressed is not None
        speed=(32 if self.width()*self.height()>500000 else 16) if active else 20 if now-self.last<.85 or self.drag else 50 if self.hover or now-self.last<1.75 else 80
        if self.clock.interval()!=speed:self.clock.setInterval(speed)
        pt=self.mapFromGlobal(QCursor.pos())
        cx,cy=self.local_center()
        for_gaze=((pt.x()-cx)/(240*self.body_scale),(pt.y()-cy)/(194*self.body_scale))
        self.gaze=tuple(.72*old+.28*max(-1.,min(1.,new)) for old,new in zip(self.gaze,for_gaze))
        self.update()
    def paintEvent(self,event):
        now=time.monotonic(); row=self.selected
        label=row.value if row else self.error or "同步中"
        with QPainter(self) as p:
            draw_zoom(p,self.cat,now-self.host.start,self.width(),self.height(),self.scale,self.body_scale,
                      row.percent/100 if row else None,now-self.last,self.combo,self.gaze,
                      self.hover and not self.badge_hover,self.drag,self.balloon.holding(now) and not self.drag,
                      center=self.local_center(),look=self.look)
            if self.puff>0 and self.tap_point is not None:
                # Keep rapid clicks on the same spot during hit reactions.
                at=self.mapFromGlobal(self.tap_point)
                Ink(p).oval(at.x(),at.y(),10,10,"#01000000")
            cx,y=self.badge_top()
            if y<self.height():
                p.translate(cx-120*self.scale,y-194*self.scale)
                p.scale(self.scale,self.scale)
                if len(self.display_rows)>1:
                    dual_badge(Ink(p),self.cat,self.display_rows,self.custom,self.stale,self.busy)
                else:
                    (mini_badge if self.scale<.7 else badge)(Ink(p),self.cat,label,row.percent/100 if row else None,self.stale,self.busy,self.custom)
    def leaveEvent(self,event):
        self.hover=False; self.dismiss()
    def enterEvent(self,event):
        self.hover=True
    def mousePressEvent(self,event):
        self.dismiss()
        if event.button()==RIGHT or (sys.platform=="darwin" and event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self.settle();self.host.popup(self,event.globalPosition().toPoint())
        elif event.button()==LEFT:
            self.down=event.globalPosition().toPoint()
            self.drag=False
            repeat=self.puff>0 and self.tap_point is not None and (self.down-self.tap_point).manhattanLength()<10
            self.badge_down=self.on_badge(event.position()) and not repeat
            if not self.badge_down:
                self.tap_point=self.down
                self.raise_()
                self.balloon.press(time.monotonic())
                self.clock.setInterval(16)
    def mouseDoubleClickEvent(self,event):
        self.mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self.down is not None and event.buttons() & LEFT:
            cur=event.globalPosition().toPoint()
            delta=cur-self.down
            if not self.drag and delta.manhattanLength()>=6:
                self.drag=True
                self.origin=self.rest.topLeft() if self.rest is not None else self.pos()
                self.raise_()
            if self.drag:
                if self.rest is not None:
                    self.rest.moveTopLeft(bound(self.origin+delta,self.rest.width(),self.rest.height(),screen_for(cur)))
                    self.set_pressure(self.puff)
                else:
                    self.move(bound(self.origin+delta,self.width(),self.height(),screen_for(cur)))
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
        elif self.down is None:
            over=self.on_badge(event.position())
            if over and not self.badge_hover:
                self.badge_hover=True;self.info_timer.start(390)
            elif not over:
                self.dismiss()
    def mouseReleaseEvent(self,event):
        if event.button()!=LEFT or self.down is None:return
        delta=event.globalPosition().toPoint()-self.down
        self.down=None
        if self.drag or delta.manhattanLength()>=6:
            self.balloon.release(time.monotonic(),drag=True)
            self.drag=False;self.save_pos()
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        elif self.badge_down:
            self.settle()
            self.badge_hover=True;self.details()
        else:
            now=time.monotonic()
            if self.balloon.release(now):
                self.combo=self.combo+1 if now-self.last<.8 else 1
                self.last=now
            self.clock.setInterval(16);self.update()


class Host(QObject):
    def __init__(self,app,cfg,live=True):
        super().__init__()
        self.app=app;self.cfg=cfg;self.start=time.monotonic()
        self.closing=False;self.feed=Feed()
        self.feed.done.connect(self.receive)
        # Migrate the previous shared preference without changing either pet's appearance.
        for name in NAMES:
            cfg.setValue(name+"/scale",self.stored_scale(name))
        self.pets={name:Pet(self,name) for name in NAMES}
        self.icon=make_icon();app.setWindowIcon(self.icon)
        self.tray=QSystemTrayIcon(self.icon,self)
        self.tray.setToolTip(APP+" · 額度桌寵")
        self.traymenu=menu()
        self.login_item=LoginItem.current() if live else None
        self.traymenu.addAction("重新整理全部",self.refresh)
        self.traymenu.addAction("叫回兩隻桌寵",self.reset)
        self.add_login_item(self.traymenu)
        self.traymenu.addSeparator()
        self.traymenu.addAction("結束 Quota Pals",self.quit)
        self.tray.setContextMenu(self.traymenu)
        self.tray.activated.connect(self.tray_click)
        if live and QSystemTrayIcon.isSystemTrayAvailable():self.tray.show()
        hidden=os.environ.pop("QUOTAPALS_HIDE_ONCE","") if live else ""
        for pet in self.pets.values():
            if hidden!=pet.name:pet.show()
        self.timer=QTimer(self);self.timer.timeout.connect(self.refresh)
        self.login_wait={}
        self.login_timer=QTimer(self);self.login_timer.timeout.connect(self.check_login)
        self.popup_menu=None
        if live:
            self.refresh();self.timer.start(300000)
            app.screenRemoved.connect(self.fix_screens)
            for scr in app.screens():scr.availableGeometryChanged.connect(self.fix_screens)
    def fix_screens(self,*args):
        for pet in self.pets.values():
            pet.settle()
            area=screen_for(pet.geometry().center())
            if not area.contains(pet.geometry()):
                pet.move(bound(pet.pos(),pet.width(),pet.height(),area));pet.save_pos()
    def tray_click(self,reason):
        if reason==QSystemTrayIcon.ActivationReason.DoubleClick:self.reset()
    def receive(self,name,rows,error):
        pet=self.pets[name];pet.received(rows,error)
        if rows:self.login_wait.pop(name,None)
        self.update_tip()
    def update_tip(self):
        self.tray.setToolTip("\n".join(p.nickname+" · "+NAMES[p.name]+"  "+(("~" if p.stale else "")+" / ".join(r.window+" "+r.value for r in p.display_rows) if p.selected else p.error or "同步中") for p in self.pets.values()))
    def refresh(self):
        for pet in self.pets.values():pet.refresh()
    @property
    def scale(self):
        sizes={p.scale for p in self.pets.values()}
        return next(iter(sizes)) if len(sizes)==1 else None
    def stored_scale(self,name):
        fallback=self.cfg.value("scale",.85,float)
        if fallback not in SCALES:fallback=.85
        value=self.cfg.value(name+"/scale",fallback,float)
        return value if value in SCALES else fallback
    def set_scale(self,factor,name=None):
        if factor not in SCALES:return
        if name is None:self.cfg.setValue("scale",factor)
        for key in (NAMES if name is None else (name,)):
            self.cfg.setValue(key+"/scale",factor)
            self.pets[key].set_scale(factor)
        self.cfg.sync()
    def reset(self):
        for pet in self.pets.values():
            pet.home();pet.show();pet.raise_()
    def check_login(self):
        for name,expiry in list(self.login_wait.items()):
            if time.monotonic()>expiry:self.login_wait.pop(name)
            else:self.pets[name].refresh()
        if not self.login_wait:self.login_timer.stop()
    def login(self,name):
        path=find_cli(name)
        if not path:
            self.install(name);return
        try:
            if WIN:
                subprocess.Popen([path,"login"],cwd=Path.home(),creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:
                # Use a visible Terminal window for the provider's login prompt.
                with tempfile.NamedTemporaryFile(mode="w",suffix=".command",delete=False) as f:
                    f.write('#!/bin/sh\nrm -f -- "$0"\ncd "$HOME"\nexec '+shlex.quote(path)+' login\n')
                os.chmod(f.name,0o700)
                subprocess.Popen(["open","-a","Terminal",f.name])
            self.login_wait[name]=time.monotonic()+180
            self.login_timer.start(10000)
        except OSError:
            QMessageBox.information(None,APP,f"請在終端機執行 {name} login，完成後重新整理。")
    def install(self,name):
        QDesktopServices.openUrl(QUrl(CODEX_URL if name=="codex" else AGY_URL))
    def rename(self,pet):
        dialog=QInputDialog()
        dialog.setWindowFlag(W.WindowStaysOnTopHint,True)
        dialog.setWindowTitle("修改寵物名稱 · "+NAMES[pet.name])
        dialog.setLabelText("輸入新名字，留空恢復預設名稱（最多 16 字）")
        dialog.setTextValue(pet.nickname)
        dialog.setOkButtonText("儲存")
        dialog.setCancelButtonText("取消")
        edit=dialog.findChild(QLineEdit)
        if edit:
            edit.setMaxLength(16)
            edit.selectAll()
        if dialog.exec():pet.set_name(dialog.textValue())
    def open_wardrobe(self,pet):
        dialog=Wardrobe(pet)
        try:
            dialog.exec()
        finally:
            dialog.preview.clock.stop()
            dialog.deleteLater()
    def add_login_item(self,menu):
        item=self.login_item
        if item is None:return
        action=menu.addAction("登入時自動啟動")
        action.setCheckable(True)
        def sync():
            action.setChecked(item.enabled())
        def change(checked):
            try:
                item.set_enabled(checked)
            except OSError as exc:
                QMessageBox.warning(None,APP,"無法變更自動啟動設定。\n"+str(exc))
            sync()
        sync()
        menu.aboutToShow.connect(sync)
        action.triggered.connect(change)
    def popup(self,pet,point):
        m=menu();self.popup_menu=m
        m.addAction(pet.nickname.replace("&","&&")+"  ·  "+NAMES[pet.name]).setEnabled(False)
        m.addAction("衣櫃 · 換裝…",lambda:self.open_wardrobe(pet))
        m.addAction("修改寵物名稱…",lambda:self.rename(pet))
        m.addAction("重新整理額度",pet.refresh).setEnabled(not pet.busy)
        sub=m.addMenu("顯示哪個額度")
        both=sub.addAction("同時顯示兩個")
        both.setCheckable(True);both.setChecked(pet.dual)
        both.triggered.connect(pet.set_dual)
        if pet.rows:
            sub.addSeparator()
            group=QActionGroup(sub)
            for key,title in [("", "自動  ·  最少剩餘量" if pet.cat else "自動  ·  Gemini 最少剩餘量")]+[(r.key,r.key+"   "+r.value) for r in pet.rows]:
                action=sub.addAction(title)
                action.setCheckable(True);action.setChecked(key==pet.selection)
                group.addAction(action)
                action.triggered.connect(lambda checked=False,k=key:pet.choose(k))
        if pet.error in ("缺少 CLI","請更新 CLI","無法啟動"):
            m.addAction("官方 CLI 安裝說明",lambda:self.install(pet.name))
        else:
            m.addAction("登入 "+NAMES[pet.name]+" CLI…",lambda:self.login(pet.name))
        m.addSeparator()
        for title,target,current in ((pet.nickname.replace("&","&&")+"的大小",pet.name,pet.scale),
                                     ("兩隻的大小",None,self.scale)):
            sub=m.addMenu(title)
            group=QActionGroup(sub)
            for scale in SCALES:
                action=sub.addAction(f"{round(scale*100)} %")
                action.setCheckable(True);action.setChecked(current==scale)
                group.addAction(action)
                action.triggered.connect(lambda checked=False,s=scale,n=target:self.set_scale(s,n))
        m.addAction("叫回兩隻桌寵",self.reset)
        other=self.pets["agy" if pet.cat else "codex"]
        if other.isVisible():m.addAction("先藏起"+pet.nickname.replace("&","&&"),pet.hide)
        else:m.addAction("叫出"+other.nickname.replace("&","&&"),other.show)
        m.addSeparator()
        self.add_login_item(m)
        m.addAction("結束 Quota Pals",self.quit)
        m.popup(point)
    def quit(self):
        self.closing=True
        self.cfg.sync();self.tray.hide()
        self.app.quit()

def main():
    app=QApplication(sys.argv)
    app.setApplicationName("QuotaPals")
    app.setOrganizationName("QuotaPals")
    app.setQuitOnLastWindowClosed(False)
    app.setFont(ui_font(14))
    root=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    root.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(root/"pals.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(50):
        QMessageBox.information(None,APP,"桌寵已在執行中。請從系統匣或選單列叫回桌寵。")
        return 0
    cfg=QSettings(str(root/"pals.ini"),QSettings.Format.IniFormat)
    host=Host(app,cfg)
    try:return app.exec()
    finally:
        host.tray.hide();cfg.sync();lock.unlock()

if __name__=="__main__":
    sys.exit(main())



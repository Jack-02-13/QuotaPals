"""Live wardrobe. Draft changes are committed together only on Apply."""
import json,time
from functools import lru_cache
from PySide6.QtCore import Qt,QSize,QTimer,QRectF
from PySide6.QtGui import QColor,QIcon,QPainter,QPixmap
from PySide6.QtWidgets import (QApplication,QDialog,QLabel,QWidget,QPushButton,QToolButton,
    QVBoxLayout,QHBoxLayout,QGridLayout,QComboBox,QColorDialog,QInputDialog,QFrame,
    QScrollArea,QMessageBox,QLineEdit)
from looks import Look,PRESETS,HATS,SIDES,PROPS,AURAS,MODES,HAIR,LACE_NAMES,STORY_NAMES,FIERCE_NAMES,catalog
from art import draw,Ink,radial,grad

STYLE="""
QDialog#closet, QWidget#inside { background:#151720; color:#faf9ff; }
QLabel { color:#ecebf6; background:transparent; font-size:14px; }
QLabel#title { font-size:21px; font-weight:700; }
QLabel#hint { color:#abaec4; font-size:12px; }
QPushButton, QComboBox, QToolButton {color:#f4f3fd; background:#262936;
 border:1px solid #3a3e50; border-radius:8px; font-size:13px; padding:5px 10px; min-height:20px;}
QPushButton:hover, QComboBox:hover, QToolButton:hover {background:#34384b; border-color:#aba4ee;}
QPushButton:disabled, QComboBox:disabled {color:#9093a2; background:#202330; border-color:#2c2e3e;}
QComboBox QAbstractItemView {background:#252839; color:white; selection-background-color:#565281; outline:none;}
QPushButton#apply {background:#cac0ff; color:#1f183d; font-weight:700; border-color:#d2caff;padding:6px 21px;}
QPushButton#apply:hover {background:#e5dfff;}
QPushButton#tab {padding:5px 7px;}
QToolButton {border-radius:12px; padding:1px 3px 5px 3px; font-weight:600; background:#21232f;}
QToolButton:checked,QPushButton:checked {background:#36324f; border:2px solid #c0adff; color:#f0eaff;}
QScrollArea {border:none;background:#151720;}
QFrame#rule {background:#343747; max-height:1px;min-height:1px;}
"""
def button(text,callback):
    btn=QPushButton(text);btn.setAutoDefault(False)
    btn.clicked.connect(lambda checked=False:callback())
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn

def label(text,role=""):
    item=QLabel(text);item.setTextFormat(Qt.TextFormat.PlainText)
    if role:item.setObjectName(role)
    return item

@lru_cache(maxsize=80)
def portrait(cat,look):
    pix=QPixmap(240,198);pix.fill(Qt.GlobalColor.transparent)
    with QPainter(pix) as p:draw(p,cat,1.35,show_badge=False,look=look)
    pix.setDevicePixelRatio(2.)
    return QIcon(pix)

class Mirror(QWidget):
    def __init__(self,dialog):
        super().__init__(dialog)
        self.dialog=dialog;self.t=time.monotonic()
        self.setFixedSize(280,234)
        self.clock=QTimer(self)
        self.clock.timeout.connect(self.update)
        self.clock.start(60)
    def paintEvent(self,event):
        t=time.monotonic()-self.t+1.3
        with QPainter(self) as p:
            d=Ink(p)
            d.box(1,1,278,232,15,radial(136,92,220,"#585372","#34334a","#232435"),"#46485f",1)
            d.oval(140,208,96,12,"#5030324b")
            for x,y,r in [(30,45,5),(245,27,4),(40,187,3),(244,181,6)]:d.star(x,y,r,"#a59fd4")
            p.translate(12,8);p.scale(1.07,1.07)
            draw(p,self.dialog.cat,t,show_badge=False,look=self.dialog.look)

class Wardrobe(QDialog):
    def __init__(self,pet):
        super().__init__()
        self.pet=pet;self.cat=pet.cat;self.look=pet.look
        self.page="story" if self.look.style=="classic" else self.look.mode
        self.last_look={}
        self.icons_mode=None
        self.key=pet.name+"/savedLooks"
        self.saved={}
        try:
            data=json.loads(pet.host.cfg.value(self.key,"{}",str))
            if isinstance(data,dict):
                self.saved={s:Look.load(v,self.cat) for s,v in data.items() if isinstance(v,str)}
        except (ValueError,TypeError):pass
        self.setObjectName("closet")
        self.setWindowTitle(pet.nickname+"的衣櫃")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,True)
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0)
        scroll=QScrollArea();scroll.setWidgetResizable(True);outer.addWidget(scroll)
        scroll.setStyleSheet(STYLE)
        inside=QWidget();inside.setObjectName("inside");scroll.setWidget(inside)
        root=QVBoxLayout(inside);root.setContentsMargins(20,16,20,16);root.setSpacing(13)
        header=QHBoxLayout();header.addWidget(label(pet.nickname+"的衣櫃","title"))
        header.addStretch()
        header.addWidget(label("試穿中，套用後才會儲存","hint"));root.addLayout(header)
        columns=QHBoxLayout();columns.setSpacing(20);root.addLayout(columns)
        left=QVBoxLayout();left.setSpacing(8);columns.addLayout(left)
        self.preview=Mirror(self);left.addWidget(self.preview)
        self.colors={}
        self.fields={}
        grid=QGridLayout();grid.setSpacing(8)
        grid.addWidget(label("色彩"),0,0)
        row=QHBoxLayout()
        for field,text in (("main","主色"),("trim","輔色")):
            btn=button(text,lambda k=field:self.color_dialog(k));self.colors[field]=btn
            row.addWidget(btn)
        grid.addLayout(row,0,1)
        self.field_labels={}
        for i,(key,text,choices) in enumerate([("hair","色調",HAIR[self.cat]),
                ("hat","頭飾",HATS),("sides","兩側",SIDES),("prop","手持",PROPS),("aura","特效",AURAS)],1):
            box=QComboBox()
            for k,v in choices.items():box.addItem(v,k)
            box.currentIndexChanged.connect(lambda index,k=key:self.change_field(k))
            self.fields[key]=box
            self.field_labels[key]=label(text)
            grid.addWidget(self.field_labels[key],i,0);grid.addWidget(box,i,1)
        grid.setColumnMinimumWidth(0,42)
        grid.setColumnStretch(1,1)
        left.addLayout(grid)
        self.reset_colors=button("還原這套的配色",self.restore_colors)
        self.mode_hint=label("","hint")
        self.mode_hint.setWordWrap(True)
        self.mode_hint.setFixedWidth(279)
        left.addWidget(self.reset_colors)
        left.addWidget(self.mode_hint)
        left.addStretch()
        right=QVBoxLayout();right.setSpacing(8);columns.addLayout(right)
        top=QHBoxLayout();top.setSpacing(6)
        self.tabs={}
        for key,title in MODES.items():
            tab=button(title,lambda mode=key:self.switch(mode))
            tab.setObjectName("tab");tab.setCheckable(True);tab.setMinimumWidth(49)
            self.tabs[key]=tab;top.addWidget(tab)
        self.classic=button("經典原版",lambda:self.select("classic"))
        self.classic.setCheckable(True)
        top.addWidget(self.classic)
        top.addStretch()
        self.signature=button("招牌造型",lambda:self.set_look(Look.default(self.cat,self.page,self.look.hair)))
        self.signature.setCheckable(True)
        self.signature.setMinimumWidth(94)
        top.addWidget(self.signature)
        right.addLayout(top)
        self.tiles={}
        tiles=self.grid=QGridLayout();tiles.setSpacing(7)
        for key in PRESETS:
            if key=="classic":continue
            tile=QToolButton();tile.setText(PRESETS[key][0])
            tile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            tile.setIconSize(QSize(99,82));tile.setFixedSize(116,113)
            tile.setCheckable(True)
            tile.setCursor(Qt.CursorShape.PointingHandCursor)
            tile.clicked.connect(lambda checked=False,k=key:self.select(k))
            self.tiles[key]=tile
        right.addLayout(tiles)
        right.addStretch()
        columns.addStretch()
        line=QFrame();line.setObjectName("rule");root.addWidget(line)
        footer=QHBoxLayout();footer.setSpacing(8);root.addLayout(footer)
        self.collection=QComboBox();self.collection.setFixedWidth(151)
        self.collection.activated.connect(self.load_saved)
        footer.addWidget(self.collection)
        footer.addWidget(button("另存搭配",self.save_as))
        self.remove_btn=button("移除",self.remove)
        footer.addWidget(self.remove_btn)
        footer.addStretch()
        footer.addWidget(button("取消",self.reject))
        self.apply_btn=button("套用並儲存",self.accept);self.apply_btn.setObjectName("apply")
        footer.addWidget(self.apply_btn)
        self.relist();self.sync()
        area=(QApplication.screenAt(pet.geometry().center()) or QApplication.primaryScreen()).availableGeometry()
        self.resize(min(850,area.width()-28),min(582,area.height()-50))
        self.move(area.center()-self.rect().center())


    def relist(self,name=None):
        self.collection.clear()
        self.collection.addItem("我的搭配",None)
        for key in self.saved:self.collection.addItem(key,key)
        self.collection.setCurrentIndex(max(0,self.collection.findData(name)))
        self.remove_btn.setEnabled(name in self.saved)
    def load_saved(self,index):
        key=self.collection.itemData(index)
        if key in self.saved:
            self.set_look(self.saved[key],True)
        self.remove_btn.setEnabled(key in self.saved)
    def save_as(self):
        text,ok=QInputDialog.getText(self,"另存搭配","搭配名稱（最多 20 字）")
        name=" ".join(text.split())[:20]
        if not ok or not name:return
        if name in self.saved and QMessageBox.question(self,"覆蓋搭配","用目前的造型取代同名搭配？")!=QMessageBox.StandardButton.Yes:return
        self.saved[name]=self.look;self.relist(name)
    def remove(self):
        name=self.collection.currentData()
        if name in self.saved:
            self.saved.pop(name);self.relist()
    def select(self,style):
        self.set_look(Look.outfit(style,self.cat,self.page,self.look.hair))
    def switch(self,mode):
        if self.look.style!="classic" and mode==self.page:
            self.tabs[mode].setChecked(True)
            return
        fallback=Look.default(self.cat,mode,self.look.hair)
        target=self.last_look.get(mode,fallback)
        if self.look.style!="classic":target=target.with_hair(self.cat,self.look.hair)
        self.set_look(target)
    def restore_colors(self):
        original=Look.outfit(self.look.style,self.cat,self.page,self.look.hair)
        self.set_look(self.look.changed(main=original.main,trim=original.trim))
    def set_look(self,look,from_list=False):
        if self.look.style!="classic":
            self.last_look[self.look.mode]=self.look
        self.look=look
        if look.style!="classic":self.page=look.mode
        if not from_list:
            self.collection.setCurrentIndex(0);self.remove_btn.setEnabled(False)
        self.sync()
    def change_field(self,k):
        value=self.fields[k].currentData()
        self.set_look(self.look.with_hair(self.cat,value) if k=="hair" else self.look.changed(**{k:value}))
    def color_dialog(self,k):
        before=self.look
        picker=QColorDialog(QColor(getattr(before,k)),self)
        picker.setWindowTitle(self.colors[k].text())
        picker.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog,True)
        picker.currentColorChanged.connect(lambda c:self.preview_color(k,c))
        if picker.exec():
            self.set_look(before.changed(**{k:picker.selectedColor().name()}))
        else:
            self.look=before;self.sync()
        picker.deleteLater()
    def preview_color(self,k,c):
        self.look=self.look.changed(**{k:c.name()});self.preview.update()
    def sync(self):
        editable=self.look.style!="classic"
        painted=self.page!="chibi"
        for mode,tab in self.tabs.items():tab.setChecked(editable and mode==self.page)
        if self.icons_mode!=(self.page,self.look.hair):
            wide=self.page in ("paint","fierce")
            fierce=self.page=="fierce"
            keys=catalog(self.cat,self.page)
            columns=3 if wide else 4
            names={"story":STORY_NAMES,"lace":LACE_NAMES,"fierce":FIERCE_NAMES}.get(self.page)
            for k,btn in self.tiles.items():
                self.grid.removeWidget(btn)
                if k not in keys:
                    btn.hide()
                    continue
                btn.setText(names[k] if names else PRESETS[k][0])
                btn.setFixedSize(157 if wide else 116,170 if fierce else 113)
                btn.setIconSize(QSize(148,124) if fierce else QSize(99,82))
                btn.setIcon(portrait(self.cat,Look.outfit(k,self.cat,self.page,self.look.hair)))
                r,c=divmod(keys.index(k),columns)
                self.grid.addWidget(btn,r,c)
                btn.show()
            self.icons_mode=(self.page,self.look.hair)
        self.classic.setChecked(not editable)
        self.signature.setVisible(self.page!="fierce")
        self.signature.setText("心鎖蝴蝶結" if self.page in ("story","lace") else "預設造型")
        self.signature.setChecked(self.look.style==Look.default(self.cat,self.page).style)
        self.colors["main"].setText("衣色" if painted else "主色")
        self.colors["trim"].setText("光色" if painted else "輔色")
        self.mode_hint.setText("色調會一起換髮色和服裝，保留自訂顏色。\n切到 Q 版還能自由搭配頭飾和手持物。" if editable else
                               "這是改版前的完整造型。\n選擇插畫或 Q 版即可重新搭配。")
        self.mode_hint.setVisible(painted or not editable)
        self.reset_colors.setVisible(painted and editable)
        for k,btn in self.tiles.items():
            btn.setChecked(self.look.style==k)
        for k,box in self.fields.items():
            show=editable and (k=="hair" or (k=="aura")==painted)
            box.setVisible(show);self.field_labels[k].setVisible(show)
            box.blockSignals(True);box.setCurrentIndex(box.findData(getattr(self.look,k)))
            box.blockSignals(False);box.setEnabled(editable)
        for k,btn in self.colors.items():
            pix=QPixmap(40,40);pix.fill(Qt.GlobalColor.transparent)
            with QPainter(pix) as p:Ink(p).oval(20,20,17,17,getattr(self.look,k),"#babccc",2)
            pix.setDevicePixelRatio(2.)
            btn.setIcon(QIcon(pix));btn.setEnabled(editable)
        self.preview.update()
    def accept(self):
        self.pet.look=self.look
        cfg=self.pet.host.cfg
        cfg.setValue(self.pet.name+"/look",self.look.dump())
        cfg.setValue(self.key,json.dumps({k:v.dump() for k,v in self.saved.items()},ensure_ascii=False))
        cfg.sync();self.pet.update()
        super().accept()


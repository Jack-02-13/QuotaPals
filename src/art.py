"""Wardrobe-aware animation and status badges. All coordinates are in a 240 x 244 stage."""
from __future__ import annotations
from looks import Look
from functools import lru_cache
from math import sin, cos, exp, pi, log2
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import (QPainter, QPen, QBrush, QPainterPath, QColor, QLinearGradient,
                           QRadialGradient, QFont, QFontDatabase)

NO = Qt.PenStyle.NoPen
ROUND = Qt.PenCapStyle.RoundCap
def color(c):
    return QColor(c) if isinstance(c,str) else c

def grad(x,y,u,v,*colors):
    g=QLinearGradient(x,y,u,v)
    for i,c in enumerate(colors):
        g.setColorAt(i/(len(colors)-1),color(c))
    return g

def radial(x,y,r,*colors):
    g=QRadialGradient(x,y,r)
    for i,c in enumerate(colors):
        g.setColorAt(i/(len(colors)-1),color(c))
    return g

@lru_cache(maxsize=384)
def path(s):
    p=QPainterPath()
    it=iter(s.split())
    for cmd in it:
        if cmd=="Z":
            p.closeSubpath()
            continue
        n={"M":2,"L":2,"C":6,"Q":4}[cmd]
        getattr(p,{"M":"moveTo","L":"lineTo","C":"cubicTo","Q":"quadTo"}[cmd])(*[float(next(it)) for _ in range(n)])
    return p

@lru_cache(maxsize=64)
def font(px,weight):
    installed = QFontDatabase.families()
    f=QFont(next((s for s in ("Avenir Next","Segoe UI Variable Display","Segoe UI","Helvetica Neue","Arial") if s in installed),"Sans Serif"))
    f.setFamilies([f.family()]+[n for n in ("PingFang TC","Microsoft JhengHei UI","Noto Sans CJK TC") if n in installed])
    f.setPixelSize(px)
    f.setWeight(QFont.Weight(weight))
    return f

class Ink:
    def __init__(self,p):
        self.p=p
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    def style(self,fill,line=None,w=1):
        self.p.setPen(QPen(QBrush(color(line)),w,Qt.PenStyle.SolidLine,ROUND,Qt.PenJoinStyle.RoundJoin) if line else NO)
        self.p.setBrush(QBrush(color(fill)) if fill else Qt.BrushStyle.NoBrush)
    def shape(self,s,*args):
        self.style(*args)
        self.p.drawPath(path(s) if isinstance(s,str) else s)
    def stroke(self,s,c,w):
        self.shape(s,None,c,w)
    def oval(self,x,y,rx,ry,*args):
        self.style(*args)
        self.p.drawEllipse(QRectF(x-rx,y-ry,2*rx,2*ry))
    def box(self,x,y,w,h,r,*args):
        self.style(*args)
        self.p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    def text(self,x,y,w,h,s,px,c,weight=700,align=Qt.AlignmentFlag.AlignCenter):
        self.p.setPen(QColor(c))
        self.p.setFont(font(px,weight))
        self.p.drawText(QRectF(x,y,w,h),align,s)
    def star(self,x,y,r,c,a=0,line=None):
        p=self.p
        p.save();p.translate(x,y);p.rotate(a);p.scale(r/10,r/10)
        self.shape("M 0 -11 Q 1 -2 9 0 Q 1 2 0 11 Q -1 2 -9 0 Q -1 -2 0 -11 Z",c,line,1.6)
        p.restore()
    def both(self,sign):
        self.p.save()
        if sign>0:
            self.p.translate(240,0);self.p.scale(-1,1)

SKIN=("#ac95bc","#eae0f2","#faf6ff","#e1cce6")

def face(d,t,cat,mood,gaze,blink):
    p=d.p
    ink="#281933" if cat else "#32204b"
    for k in (-1,1):
        d.both(k)
        p.translate(93,104 if cat else 103)
        # Lid crease and the shorter, lifted brow on the far side.
        if cat:
            p.save();p.translate(0,-2 if k>0 else 0)
            d.stroke("M -12 -14 Q -2 -17 10 -12","#825f68",1.7)
            p.restore()
        else:
            d.stroke("M -12 -16 Q -4 -21 7 -17","#b46c72",1.6)
        p.save();p.translate(-3,16.5);p.scale(1,.69 if mood=="puff" else .48)
        d.oval(0,0,16,16,radial(0,0,16,"#bfe088b1","#98f0adca","#00f8b0d1"))
        p.restore()
        d.stroke("M -10 15 L -12 18 M -5 15 L -7 19 M 0 15 L -2 18","#c06695",1.1)
        d.oval(-8,15,1.8,.7,"#fff3e6")
        if mood=="dizzy":
            d.stroke("M -1 0 C 3 -4 5 4 0 5 C -9 7 -10 -9 -1 -10 C 11 -12 15 2 9 10",ink,3.2)
        elif mood=="ouch":
            d.stroke("M -11 -5 L 7 2 L -11 8",ink,3.9)
            d.oval(-13,8,3,2.6,"#ffffff","#9183c0",.9)
        elif mood=="happy" and (not cat or k<0):
            d.stroke("M -16 1 L -12 3 Q -3 -10 11 3",ink,3.7)
        elif blink or mood=="sleep":
            d.stroke("M -17 1 L -13 3 Q -2 9 12 2",ink,3.1)
        else:
            if cat:
                d.stroke("M -14 -10 Q -4 -12 10 -5","#b77685",1.3)
                eye=path("M -16 -6 Q -2 -8 15 0 C 12 13 -12 17 -16 -6 Z")
            else:
                eye=path("M -15 -2 C -13 -18 13 -18 14 0 Q 14 14 0 14 Q -16 14 -15 -2 Z")
            d.shape(eye,grad(0,-7,0,12,"#c7b0ca","#fff9fc","white"),"#92556a",1.05)
            p.save();p.setClipPath(eye,Qt.ClipOperation.IntersectClip)
            # Orient both irises to the same light, independently of mirrored lashes.
            if k>0:p.scale(-1,1)
            p.translate(gaze[0]*2.35-k*.35,1+gaze[1]*1.25)
            iris=grad(0,-7,0,12,*(("#10173e","#3528a8","#6850ff","#b4cfff") if cat else
                    ("#0b264f","#1768b6","#35aefe","#8dfff1")))
            d.oval(0,0,11.5,12.9,iris,ink,1.5)
            d.oval(0,-2,4.7 if cat else 6,8,grad(0,-8,0,6,"#110c25","#392063"))
            d.shape("M -9 5 Q 0 15 9 5 Q 2 10 0 7 Q -4 10 -9 5 Z","#c2dbff" if cat else "#affffe")
            d.oval(-4,-.3 if cat else -5,2.8 if cat else 3.6,2.4 if cat else 3.7,"white")
            d.star(5,4,3.1 if cat else 4.1,"white")
            d.oval(-6,5,1.1,1.2,"#fff4ff")
            if not cat:d.oval(5,-7,2,2,"#ffdf88")
            p.restore()
            if cat:
                d.shape("M -22 -11 Q -18 -8 -15 -9 L -18 -13 C -11 -9 0 -13 17 0 Q 2 -5 -13 -4 L -13 2 Q -18 -3 -22 -11 Z",ink)
                d.stroke("M -15 -4 L -20 -6",ink,1.5)
                d.stroke("M -11 7 Q -9 9 -5 10","#713857",1.15)
            else:
                d.shape("M -20 -10 L -15 -8 Q -1 -23 13 -9 L 15 -2 Q 2 -18 -12 -6 L -15 4 Z",ink)
                d.stroke("M -15 -7 L -17 -13",ink,1.9)
        p.restore()
    p.save();p.translate(120,123 if cat else 124)
    d.oval(-1,-7,1.4,.8,"#efad9f")
    d.oval(-.5,-8,1,.65,"white")
    if mood in ("puff","dizzy","ouch"):
        d.oval(0,1,4.4,5.1,"#f58191",ink,1.9)
    elif mood=="sleep":
        d.stroke("M -4 0 Q 0 3 4 0",ink,1.8)
    elif cat:
        d.shape("M -9 0 Q -2 3 10 -3 Q 3 8 -9 0 Z","#cc6079","#541d36",1.35)
        d.shape("M 3 .2 L 8 -1.5 L 5 3.2 Z","white")
        d.stroke("M -9 0 Q 0 3 10 -3","#50233a",1.5)
        d.stroke("M 10 -3 L 11 -4","#50233a",1.25)
    else:
        d.shape("M -8 -2 Q 0 1 8 -2 Q 7 9 0 8 Q -7 8 -8 -2 Z","#fa6b85","#5e2646",1.8)
        d.oval(0,5,4.5,1.8,"#ffb6ad")
    p.restore()



def spectrum(x,y,u,v):
    return grad(x,y,u,v,"#d6cdfd","#8c6ad4","#eee5ff","#a981fa","#553394")

def ears(d,t,cat,ink,signature):
    p=d.p
    for k in (-1,1):
        d.both(k)
        p.translate(75,67);p.scale(1,.74 if cat else .81);p.rotate(k*3+6*sin(2.8*t+k)**16);p.translate(-75,-67)
        if cat and signature:
            d.shape("M 50 81 L 43 65 L 48 66 Q 38 45 41 16 Q 43 11 47 13 Q 80 22 101 49 Z",
                    grad(48,17,78,74,"#ffffff","#f7f3ff","#c3b4fa"),ink,3.3)
            d.shape("M 54 62 L 50 26 Q 71 38 80 53 Z",grad(48,30,65,59,"#7254ba","#cab6ff"))
            d.shape("M 50 60 L 45 47 L 57 52 L 55 41 L 64 51 L 77 47 L 68 71 Z","#fefdff")
        elif cat:
            d.shape("M 50 81 L 43 65 L 48 66 Q 38 45 41 16 Q 43 11 47 13 Q 80 22 101 49 Z",
                    grad(48,17,78,74,"#121214","#3c3c40","#19191b"),"#131315",3.3)
            d.stroke("M 45 45 Q 42 27 45 16 Q 66 23 80 34","#efefef",2)
            d.shape("M 54 62 L 50 26 Q 71 38 80 53 Z",grad(48,30,65,59,"#494953","#d6d7de"))
            d.shape("M 50 60 L 45 47 L 57 52 L 55 41 L 64 51 L 77 47 L 68 71 Z","#ffffff")
        else:
            d.shape("M 72 77 C 50 66 22 15 45 10 C 66 4 94 48 96 69 Z",grad(38,17,81,65,"white","#d9faff","#9ea5ff"),ink,3)
            inner=("#8abef2","#cbeeff","#4b91da") if signature else ("#b99dea","#c9abff","#8451db")
            d.shape("M 74 67 C 54 45 37 12 52 23 Q 72 40 80 61 Z",grad(45,19,76,58,*inner))
            d.stroke("M 41 25 Q 39 15 49 15","#ffffff",3)
        p.restore()

def tail(d,t,cat,ink,signature):
    p=d.p
    # Soft tail, with its base tucked into the hoodie.
    p.save();p.translate(147,169);p.rotate(5*sin(t*1.9));p.translate(-147,-169)
    if cat:
        fur="M 144 157 C 180 174 199 165 197 142 C 194 111 213 102 222 119 Q 226 127 221 134 L 218 130 C 211 138 227 169 195 181 L 199 184 Q 162 190 142 175 Z"
        d.shape(fur,grad(169,178,206,112,*(("#7548ca","#d3c4ff","#ffffff") if signature else ("#1a1921","#555463","#1a1921"))),ink,2.6)
        d.shape("M 198 143 C 193 114 210 106 217 116 Q 224 123 221 130 L 218 126 Q 213 129 214 142 L 208 137 L 205 143 L 202 139 Z",
                grad(197,116,218,137,*(("#fff","#d6c7fa","#9455d9") if signature else ("#b6b3c2","#fff","#e3e2ed"))))
        d.stroke("M 172 179 Q 202 177 205 155","#eae6ff" if signature else "#898790",1.5)
    else:
        tail="M 153 170 C 189 187 214 154 208 129"
        d.stroke(tail,ink,11)
        d.stroke(tail,grad(158,174,211,127,"#badfff","#4a9cfb","#ffffff") if signature else spectrum(158,174,211,127),7)
        d.star(208,126,14,"#85e4ff" if signature else "#ffdf59",6,ink)
        d.star(206,124,6,"white")
    p.restore()
@lru_cache(maxsize=256)
def shades(hexcolor):
    c=QColor(hexcolor)
    def shade(value,rate):
        return QColor(*(round(v*(1-rate)+value*rate) for v in c.getRgb()[:3])).name()
    return shade(255,.44),c.name(),shade(9,.32)

def flower(d,x,y,r,cloth):
    p=d.p;p.save();p.translate(x,y);p.scale(r/10,r/10)
    for i in range(5):
        d.oval(0,-5,4.5,5.3,cloth,"#643549",1)
        p.rotate(72)
    d.oval(0,0,3.4,3.4,"#ffd66c","#9b5d4e",1)
    p.restore()

def torso(d,t,cat,ink,look):
    a,b,c=shades(look.main)
    l,m,n=shades(look.trim)
    fabric=grad(77,135,89,183,a,b,c)
    edge=grad(108,135,122,175,l,m,n)
    kind=look.style
    p=d.p
    d.shape("M 79 126 Q 59 135 74 158 L 77 177 Q 115 190 163 177 L 166 158 Q 178 130 152 124 Z",fabric,ink,2.5)
    d.stroke("M 87 172 Q 120 180 153 172",c,1.6)
    if kind=="jirai":
        d.box(85,167,70,12,4,edge,ink,1.7)
        for k in (-1,1):
            d.both(k)
            for y in (138,145,152,159,166):d.oval(94,y,5,4,a,c,1)
            d.stroke("M 96 135 L 103 171",m,6)
            d.shape("M 120 152 L 111 174 L 107 167 L 100 169 L 113 150 Z",edge,ink,1.6)
            d.shape("M 118 149 Q 93 134 98 149 Q 94 163 119 155 Z",grad(97,140,113,158,m,l,n),ink,1.5)
            d.stroke("M 102 149 L 113 152",m,1.8)
            p.restore()
        jewel=("#8f58f7" if cat else "#239dff") if look.hair=="signature" else ("#5a5b66" if cat else "#6939ce")
        d.shape("M 120 160 C 104 150 116 144 120 150 C 124 144 136 150 120 160 Z",jewel,"#f4edff",1.4)
        d.oval(116,151,1.5,1.2,"white")
    elif kind=="hood":
        d.shape("M 79 133 Q 86 149 116 157 L 120 151 L 124 157 Q 154 149 161 133 L 132 127 Z",c,ink,1.6)
        d.stroke("M 103 149 L 100 163 M 138 149 L 142 163",m,2)
        d.shape("M 106 164 L 134 164 L 140 174 L 101 174 Z",b,ink,1.1)
    elif kind=="knit":
        d.box(85,132,70,15,6,m,ink,2)
        for i in (151,160,169):
            p.save();p.translate(94,i)
            d.stroke("M 0 0 L 6 5 L 12 0 L 18 5 L 24 0 L 30 5 L 36 0 L 42 5 L 48 0 L 54 5",l if i!=160 else m,2.5)
            p.restore()
    elif kind=="sailor":
        d.shape("M 75 133 L 120 162 L 165 133 L 149 127 L 120 149 L 91 127 Z",edge,ink,2)
        d.stroke("M 85 135 L 120 157 L 155 135","white",1.6)
        d.shape("M 116 156 L 105 176 L 120 170 L 131 176 L 124 156 Z",b,ink,1.3)
        d.box(113,151,14,10,4,c,ink,1.4)
    elif kind=="maid":
        for k in (-1,1):
            d.both(k)
            for y in range(140,174,7):d.oval(97,y,7,5,l,n,1.2)
            p.restore()
        d.shape("M 92 133 L 105 134 L 109 148 L 131 148 L 135 134 L 148 133 L 140 158 L 147 177 Q 121 184 93 177 L 100 158 Z",edge,ink,1.9)
        d.stroke("M 99 161 L 141 161",c,3)
        d.shape("M 120 157 C 104 148 118 141 120 149 C 122 141 136 148 120 157 Z",b)
    elif kind=="mage":
        d.shape("M 81 132 Q 119 153 159 132 L 173 176 Q 146 180 120 152 Q 98 179 68 176 Z",grad(77,147,151,147,c,b,c),ink,2)
        d.stroke("M 72 172 Q 101 174 120 149 Q 145 176 168 172",m,2.7)
        for x in (96,144):d.star(x,154,5,m)
        d.star(120,148,10,m,0,ink)
    elif kind=="uniform":
        d.shape("M 98 133 L 120 170 L 142 133 Z","white",ink,1.4)
        d.shape("M 115 139 L 125 139 L 123 147 L 127 157 L 120 167 L 113 157 L 117 147 Z",m,ink,1.4)
        for k in (-1,1):
            d.both(k)
            d.shape("M 97 134 L 120 170 L 94 152 L 100 149 L 91 142 Z",b,ink,1.6)
            d.stroke("M 92 141 L 102 148 L 96 152 L 117 167",m,1.5)
            d.oval(110,171,2,2,l)
            p.restore()
    elif kind=="kimono":
        d.shape("M 91 134 L 126 166 L 137 162 L 102 131 Z",m,ink,1.5)
        d.shape("M 140 133 L 98 171 L 111 174 L 151 135 Z",m,ink,1.5)
        d.stroke("M 102 138 L 119 154 M 143 137 L 112 163",l,2.4)
        d.box(84,160,72,16,3,c,ink,2)
        d.stroke("M 89 167 L 151 167",l,2)
        flower(d,126,167,9,l);flower(d,99,151,6,"#fff0ed")
    elif kind=="coat":
        d.stroke("M 120 151 L 120 178",ink,1.4)
        for y in (159,170):
            d.box(108,y-2,24,4,2,m,ink,1.4)
            d.oval(111,y,2.5,2.5,l,ink,1)
        d.shape("M 141 137 L 155 139 L 148 175 L 133 173 Z",edge,ink,1.8)
        d.stroke("M 136 164 L 149 166 M 134 169 L 147 171",b,2)
        d.box(77,132,86,19,9,edge,ink,2.1)
        d.stroke("M 86 144 Q 114 151 144 142",n,2)
    elif kind=="rain":
        d.shape("M 71 129 L 117 142 L 108 155 L 70 139 Z",l,ink,1.7)
        d.shape("M 169 129 L 123 142 L 132 155 L 170 139 Z",l,ink,1.7)
        d.stroke("M 120 141 L 120 180",n,2)
        for y in (150,161,172):d.oval(120,y,3,3,m,ink,1.4)
        for x in (88,134):d.box(x,157,18,12,3,b,c,1.6);d.box(x,156,18,4,2,m)
    elif kind=="astro":
        d.box(83,132,74,15,7,edge,ink,2)
        d.box(96,148,48,26,6,"#272c49",m,2.5)
        d.box(101,152,22,10,3,"#44e2f9")
        d.stroke("M 104 158 L 108 158 L 111 154 L 114 160 L 118 157","white",1.5)
        for x in (129,137):d.oval(x,157,2.8,2.8,m if x==129 else "#ff785a")
        d.stroke("M 103 168 L 132 168","#f1f3ff",2)
    elif kind=="royal":
        d.shape("M 80 139 Q 114 138 120 157 Q 128 137 160 139 L 164 172 Q 122 191 76 172 Z",fabric,ink,2)
        d.stroke("M 81 140 Q 105 141 120 155 Q 137 140 159 140 M 84 173 Q 119 163 156 173",m,3)
        d.shape("M 109 151 L 120 145 L 131 151 L 120 166 Z",m,ink,1.4)
        d.oval(120,154,4,6,"#ffebfa")
        for x in (95,103,137,145):d.oval(x,160,2,2,l)
    elif kind=="biker":
        d.shape("M 91 136 L 105 136 L 144 174 L 129 180 Z",c,ink,1.7)
        d.shape("M 144 133 L 106 180 L 118 181 L 153 137 Z",b,ink,1.6)
        d.stroke("M 150 135 L 112 180 M 91 158 L 104 164",m,2.4)
        d.box(86,171,68,8,3,"#12121a",ink,1.5)
        d.box(115,171,12,8,2,m)
        for x in (96,104,136,144):d.oval(x,175,1.6,1.6,"white")
    for k in (-1,1):
        d.both(k)
        p.translate(89,176);p.rotate(-19)
        d.oval(0,0,13,12,grad(-8,-10,5,12,"#faf9ff","#d7d4e1","#918d9d"),ink,2)
        d.shape("M -12 0 Q 0 5 12 0 Q 9 12 0 11 Q -10 11 -12 0 Z",c)
        d.stroke("M -5 4 Q 0 6 5 4",l,1.4)
        p.restore()



def pin(d,t,cat,ink,look):
    p=d.p
    a,b,c=shades(look.main)
    l,m,n=shades(look.trim)
    style=look.hat
    if style=="terminal":
        p.save();p.translate(162,65);p.rotate(25)
        d.box(-14,-9,28,18,7,"#171719","white",1.5)
        d.stroke("M -7 -4 L -3 0 L -7 4 M 0 4 L 7 4","white",2.25)
        p.restore()
        d.stroke("M 161 77 L 175 87 M 175 77 L 162 88",ink,4)
        d.stroke("M 161 77 L 175 87 M 175 77 L 162 88","white",1.8)
    elif style=="star":
        d.star(160,66,16,"#ffde54",10,"#9c4a60")
        d.star(159,64,8,"white")
        d.star(173,79,7,"#57f4ff",-5,ink)
    elif style=="cap":
        p.save();p.translate(100,44);p.rotate(-13)
        d.box(-4,-29,9,12,4,c,ink,2)
        d.shape("M -41 8 C -70 -12 -13 -33 22 -19 Q 61 -4 37 7 Z",grad(-20,-19,0,10,a,b,c),ink,2.4)
        d.box(-42,3,81,9,4,c,ink,2)
        d.stroke("M -32 7 L 31 7",m,1.5)
        d.star(-27,-4,10,m,12,ink);p.restore()
    elif style=="crown":
        p.save();p.translate(117,46);p.rotate(-8);p.scale(1,.86)
        gold=grad(-23,-14,14,2,"#ffb635","#fff98a","#ffba36")
        d.shape("M -21 5 L -30 -24 L -11 -12 L 0 -32 L 11 -12 L 30 -24 L 21 5 Z",gold,ink,2.2)
        for x,y in [(-30,-24),(0,-32),(30,-24)]:d.oval(x,y,3,3,"#ffffba",ink,1.5)
        d.box(-24,-2,48,9,4,gold,ink,1.8)
        d.oval(0,-6,6,8,b,ink,1.4);d.oval(-2,-9,1.8,1.8,"white")
        p.restore()
    elif style=="witch":
        p.save();p.translate(102,47);p.rotate(-7);p.scale(.93,.76)
        d.oval(0,0,53,12,grad(0,-15,0,11,a,b,c),ink,2.5)
        d.shape("M -33 -2 Q -25 -55 25 -31 L 9 -24 L 30 -2 Q 0 7 -33 -2 Z",grad(-26,-15,20,0,b,c,b),ink,2.1)
        d.stroke("M -28 -8 Q -2 -3 21 -10",m,5)
        d.star(-12,-7,10,l,9,ink)
        d.star(25,-31,6,"#ffdf88",5,ink)
        p.restore()
    elif style=="bloom":
        d.shape("M 155 65 Q 147 44 170 39 Q 172 60 155 65 M 158 58 Q 179 41 188 51 Q 186 60 158 58","#61bc92",ink,1.7)
        flower(d,159,64,16,b);flower(d,175,76,10,l)
        d.stroke("M 170 80 L 178 98 M 175 79 L 185 90",m,1.7)
        d.oval(178,98,3,4,l,ink,1.2)
    elif style=="ruffle":
        for i in range(9):
            x=64+14*i;y=34+.006*(x-120)**2
            d.oval(x,y,10,12,"#fffbf4",ink,1.6)
        d.stroke("M 59 60 Q 116 10 181 60",ink,9)
        d.stroke("M 59 60 Q 116 10 181 60",b,6)
        flower(d,164,49,10,b)
    elif style=="frog":
        p.save();p.translate(116,42);p.rotate(3)
        d.oval(0,0,44,15,grad(0,-15,0,15,l,m,n),ink,2)
        for x in (-23,23):
            d.oval(x,-13,12,12,l,ink,2)
            d.oval(x,-13,6,7,"white",ink,1.3)
            d.oval(x,-13,3.6,4.2,ink)
            d.oval(x-1,-15,1.3,1.5,"white")
        d.stroke("M -7 1 Q 0 7 7 1",ink,2);p.restore()
    elif style=="sprout":
        p.save();p.translate(120,45);p.scale(.96,.86);p.rotate(6*sin(t*2))
        d.stroke("M 0 0 Q -4 -8 3 -19","#245146",3.5)
        d.shape("M 0 -15 Q -26 -36 -28 -22 Q -20 -6 0 -15 M 0 -15 Q 16 -42 28 -24 Q 24 -11 0 -15 Z",
                grad(0,-35,0,-15,"#f7ff82","#53dc77"),"#285342",2.2)
        p.restore()
    elif style=="moon":
        d.shape("M 165 48 C 128 52 151 98 176 72 C 151 77 157 51 165 48 Z","#ffdb49",ink,1.9)
        d.star(171,59,8,l,0,ink);d.star(151,83,6,m,0,ink)

def side_item(d,t,cat,ink,look):
    a,b,c=shades(look.main)
    l,m,n=shades(look.trim)
    if look.sides=="flower":flower(d,52,106,14,m)
    if look.sides=="phones":
        d.box(37,83,24,47,12,grad(36,99,58,99,c,a,b),ink,2.8)
        d.box(32,92,17,31,8,c,ink,2)
        d.box(37,98,5,19,2,m)
    if look.sides=="bow":
        p=d.p;p.save();p.translate(51,108);p.scale(.81,.81);p.rotate(5*sin(t*2.6))
        silk=grad(-21,-13,9,24,a,b,c,b) if cat or look.style!="knit" or look.hair=="signature" else grad(-21,-13,9,24,"#302447","#5b32a2","#9460ea","#261950")
        if look.style=="jirai":
            p.scale(1.24,1.24)
            silk=grad(-22,-12,9,19,n,l,m,n)
        d.shape("M 0 0 C -17 -22 -24 -15 -20 -7 Q -29 4 -19 7 L -2 3 Q -19 9 -22 27 L -12 22 L -8 28 L 5 3 Q 16 13 18 0 L 13 -11 Z",silk,ink,2.1)
        d.stroke("M -14 -6 L -5 -1 M -5 8 L -14 18","#94ffffff",1.45)
        if look.hair=="signature":
            d.oval(0,0,5.6,5.6,"#976aff" if cat else "#46b7ff","#ffffff",1.6)
            d.oval(-1.5,-1.6,1.6,1.45,"#ffffff")
        else:d.oval(0,0,6,6,l,ink,1.7)
        p.restore()


def hands(d,t,cat,ink,look):
    p=d.p
    a,b,c=shades(look.main)
    l,m,n=shades(look.trim)
    prop=look.prop
    if prop=="laptop":
        d.shape("M 88 154 Q 87 150 92 150 L 156 150 Q 160 150 159 154 L 153 181 L 94 181 Z",
                grad(98,148,126,183,"#888792","#474554","#24232c"),"#15131c",2.2)
        d.stroke("M 92 152 L 157 152","#d5d3df",1.3)
        d.box(91,180,66,4.5,2.2,"#bcbacb","#17151f",1.6)
        d.stroke("M 116 161 L 122 166 L 116 171 M 126 171 L 133 171","white",2.55)
        d.shape("M 161 136 Q 179 144 172 158 Q 167 167 149 158 L 146 144 Z",grad(162,138,164,162,a,c),ink,2)
        d.oval(148,150,10,6,"#f2ddeb","#552f39",1.6)
        d.stroke("M 146 151 L 146 155 M 151 151 L 151 155","#ca877b",1.1)
        d.shape("M 73 139 Q 53 160 69 173 Q 85 185 96 158 L 100 141 Z",grad(66,147,91,171,a,b,c),ink,2.4)
        d.stroke("M 67 158 Q 75 157 79 161 M 87 159 L 93 154",c,1.35)
        d.shape("M 73 143 Q 69 133 76 126 Q 83 118 92 124 Q 96 128 96 134 L 90 148 Z",
                grad(77,123,88,142,"#f9eaf3","#e7c4d3"),"#512b38",1.8)
        d.stroke("M 74 132 Q 75 125 83 126 M 77 135 Q 78 130 84 130 M 82 137 Q 83 133 87 133","#bc746b",1.15)
        p.save();p.translate(82,145);p.rotate(17)
        d.box(-16,-6,32,13,4,grad(-16,0,16,0,b,a,b),ink,2)
        for x in range(-11,13,5):
            d.stroke(f"M {x} -3 L {x} 3",c,1.35)
        p.restore()
        return
    p.save();p.translate(120,162+sin(t*2.7))
    if prop=="star":
        p.rotate(3*sin(t*2.5));p.scale(.94,.89)
        d.shape("M 0 -25 Q 4 -27 12 -11 L 27 -9 Q 31 -8 19 6 L 22 20 Q 21 26 0 16 Q -23 27 -22 18 L -19 6 Q -32 -8 -26 -9 L -11 -11 Q -4 -26 0 -25 Z",
                grad(-2,-23,3,20,"#fff684","#ffe64c","#ffb32e"),"#8e4b51",2.4)
        d.stroke("M -6 -12 L 0 -21 L 4 -14","#ffffcb",2.4)
        d.oval(-7,1,1.65,2.6,"#663447");d.oval(7,1,1.65,2.6,"#663447")
        d.stroke("M -3 4 Q 0 8 3 4","#773649",1.45)
        d.star(24,-15,6+sin(t*2),"white",15)
    elif prop=="heart":
        d.shape("M 0 21 C -59 -8 -17 -35 0 -14 C 16 -35 60 -9 0 21 Z",grad(0,-17,0,17,* (("#F2F2F2","#636363","#151515") if cat else ("#e5ceff","#8a60d5","#5622a4"))),"#6a233f",2.7)
        d.stroke("M -19 -10 Q -15 -16 -10 -13","#fff",3)
        d.star(12,0,6,"#ffdfed")
    elif prop=="book":
        d.shape("M -31 -15 Q -13 -21 0 -13 Q 13 -21 31 -15 L 29 13 Q 14 10 0 17 Q -14 10 -29 13 Z","#fff6dc",ink,2)
        d.shape("M -32 -11 L 0 -6 L 32 -11 L 31 16 L 0 21 L -31 16 Z",grad(0,-8,0,17,"#a34b56","#662945"),ink,2)
        d.stroke("M 0 -5 L 0 19 M -29 12 L -5 16 M 5 16 L 29 12","#fed788",1.5)
        d.star(15,2,7,"#fed788")
    elif prop=="cup":
        d.oval(19,1,9,10,None,ink,6)
        d.oval(19,1,9,10,None,"white",3.3)
        d.box(-21,-13,42,30,9,grad(-22,0,21,0,"#c7b6de","#fff","#e7d3fa"),ink,2.1)
        d.oval(0,-12,21,5,"#985443",ink,2)
        d.oval(0,-13,11,2.4,"#fff5db")
        d.shape("M 0 10 C -18 -2 -2 -6 0 0 C 3 -6 18 -2 0 10 Z","#df5a84")
    p.restore()
    for k in (-1,1):
        d.both(k)
        if prop=="none":
            p.translate(-2,0)
            d.shape("M 77 136 C 58 148 59 171 84 165 L 94 146 Z",grad(64,142,83,165,a,b,c),ink,2.5)
            d.oval(86,159,9,6,"#f2ddeb","#754557",1.65)
            d.box(71,149,9,16,3,m,ink,1.7)
        else:
            d.shape("M 80 138 C 54 155 69 178 94 166 L 92 148 Z",grad(71,144,91,172,a,b,c),ink,2.5)
            d.oval(95,157,9,7,"#f2ddeb","#754557",1.8)
            d.stroke("M 97 155 L 103 155 M 97 159 L 103 159","#c67978",1.15)
            d.box(80,147,11,21,4,m,ink,1.8)
            d.stroke("M 84 151 L 84 162",l,2)
        p.restore()


def fringe(d,cat,ink,palette):
    # Overlapping locks with tapered shadows and light-catching streaks.
    hair=grad(96,40,118,112,"#fefefe","#dbdbdf","#ffffff","#ababaf") if cat else grad(96,39,126,109,"#c0adff","#fcf8ff","#d9c6ff","#ab7ee2")
    line="#606064" if cat else "#634684"
    shadow="#9a9a9d" if cat else "#9988e5"
    if palette=="signature":
        line,shadow=("#716796","#c0afea") if cat else ("#496a94","#aac6e5")
        hair=grad(96,40,118,112,"#fff","#edeefb","#fff","#d5c9fc" if cat else "#c8e5ff")
    elif palette=="lavender":
        hair=grad(103,37,96,107,"#d1c6ff","#f1efff","#ddd5ff","#a398ef")
        line="#635693"
        shadow="#aba1ea"
    d.shape("M 57 107 C 51 58 77 32 120 34 C 169 34 192 70 177 115 Q 163 109 155 86 Q 157 95 163 99 Q 136 97 130 69 Q 130 86 141 95 C 122 97 108 90 104 78 Q 102 90 83 97 L 86 88 Q 74 105 57 107 Z",hair,line,1.6)
    d.shape("M 118 41 Q 86 47 84 75 Q 93 53 118 41 M 110 50 Q 93 61 94 87 Q 90 72 110 50 M 77 66 Q 71 88 63 98 Q 78 94 83 71 Q 79 93 72 96 Q 51 106 77 66 Z",shadow)
    d.shape("M 111 55 Q 109 84 133 93 Q 113 91 106 78 Q 104 86 95 90 Q 106 78 111 55 M 123 49 Q 139 61 142 81 Q 139 68 123 49 M 143 72 Q 149 89 157 95 Q 146 92 143 72",shadow)
    d.stroke("M 116 46 Q 91 45 78 61 M 122 43 Q 153 47 164 73",line,1.15)
    d.shape("M 83 62 Q 113 43 153 61 L 141 60 L 144 66 L 127 61 L 117 65 L 110 59 L 98 66 L 99 61 Z","#caffffff")
    d.oval(74,70,4,2,"white")
    d.oval(81,66,1.9,1.7,"white")
    if not cat:
        d.stroke("M 86 85 Q 95 45 126 46",grad(89,83,121,47,"#58bffa","#fcfeff","#478ddd") if palette=="signature" else spectrum(89,83,121,47),5)
        d.stroke("M 93 84 Q 97 65 107 61","white",1.8)

def chibi(d,t,cat,mood,gaze,blink,look):
    p=d.p
    ink="#18181b" if cat else "#392955"
    dark="#3c3c40" if cat else "#7350a2"
    hair=grad(52,44,63,160,"#f8f8f8","#99999f","#fdfdfd","#6a6a70") if cat else spectrum(35,53,66,159)
    signature=look.hair=="signature"
    if signature:
        ink,dark=("#302054","#7656b3") if cat else ("#0d2a54","#518ac7")
        hair=grad(54,43,64,155,"#ffffff","#eff0ff","#ffffff","#c5a7ff" if cat else "#acdeff","#7347d9" if cat else "#429ce6")
    elif cat and look.hair=="lavender":
        hair=grad(52,44,63,160,"#f4f2ff","#c8beff","#d9d6ff","#9681ed")
        dark="#6d5bb5"
    elif cat and look.hair in ("frost","accent"):
        hair=grad(52,44,63,157,"#f8f8fd","#c8c8db","#fdfdff","#cdbffd","#7850da" if look.hair=="frost" else "#bba9e4")
        dark="#6c6292"
    d.shape("M 58 65 C 30 82 55 117 34 145 L 46 140 Q 45 165 74 159 Q 86 178 105 153 L 134 151 Q 169 177 177 153 Q 202 149 198 136 L 205 143 C 186 87 193 56 170 54 Z",hair,ink,3)
    tail(d,t,cat,ink,signature)
    torso(d,t,cat,ink,look)
    p.save()
    p.translate(120,110);p.rotate((-8 if cat else 2.5)+sin(t*1.65)*1.1);p.translate(-120,-110)
    ears(d,t,cat,ink,signature)
    scalp="M 47 105 C 44 62 76 33 105 35 Q 99 27 91 28 Q 109 21 123 34 C 151 29 197 50 193 105 L 180 133 L 59 133 Z"
    d.shape(scalp,hair,ink,2.8)
    d.stroke("M 69 52 Q 89 36 103 38 M 133 35 Q 161 35 177 58","white",2)
    skin=grad(126,78,125,145,*SKIN)
    d.shape("M 57 103 C 58 65 88 54 120 54 C 159 53 181 72 183 106 C 184 127 148 141 120 142 C 91 140 56 130 57 103 Z",skin,ink,2.4)
    face(d,t,cat,mood,gaze,blink)
    for k in (-1,1):
        d.both(k)
        p.translate(54,97);p.rotate(2.5*sin(t*2+k));p.translate(-54,-97)
        d.shape("M 65 65 Q 32 88 52 122 Q 64 139 55 146 Q 74 144 73 127 Q 81 135 82 144 Q 88 135 80 121 C 64 106 69 80 82 64 Z",hair,ink,2.1)
        d.stroke("M 57 83 Q 46 103 61 121 M 64 115 Q 70 127 67 132","white",2.1)
        d.stroke("M 60 78 Q 48 105 68 120",dark,1.1)
        side_item(d,t,cat,ink,look)
        p.restore()
    p.save();p.translate(0,5);p.scale(1,.92);fringe(d,cat,ink,look.hair);p.restore()
    if cat:
        # Graphite side-sweep and the terminal hairpin.
        d.shape("M 127 37 Q 170 34 185 80 Q 170 71 163 66 Q 165 78 176 87 Q 155 85 146 62 Q 137 43 127 37 Z",
                grad(140,40,164,83,*(("#361271","#8b68eb","#491a98") if signature else ("#1c1c20","#65656b","#1a1a1c"))),ink,1.4)
        d.stroke("M 149 49 L 157 56 M 162 58 L 168 63","#9f9fa4",2)
    pin(d,t,cat,ink,look)
    p.restore()
    hands(d,t,cat,ink,look)
    if cat:
        d.star(32,71+2*sin(t*3),7+2*sin(t*3),"white",8,ink)
        d.star(205,53,5+sin(t*3),ink,7,"white")
    else:
        d.stroke("M 44 147 C 49 156 54 158 61 160 M 176 159 Q 204 153 214 130","#97ffffff",2.7)
        d.star(184+5*sin(t*2),156,6,"#ffdb6c",12,ink)



HIT_LENGTH=.32
DIZZY_LENGTH=1.65

def facial_state(t,cat,dt,count,ratio,hover,drag,holding):
    """Return one expression for the whole face, including during zoom."""
    if dt<HIT_LENGTH:return "ouch",False
    if count>=3 and dt<DIZZY_LENGTH:return "dizzy",False
    blink=t%4.6<.13 or 1.65<t%9.2<1.76
    if holding:return "puff",blink
    if ratio is not None and ratio<=.1 and not hover:
        return ("" if cat and t%4.2<1.4 else "sleep"),blink
    return ("happy" if drag or (hover and t%3.1<.8) else ""),blink

def hit_fx(d,cat,dt,count,legacy=False,painted=False):
    p=d.p
    palette=("#dbdbdb","#acacac","#ffffff","#ececec") if cat else ("#ff7287","#ffda3a","#50ffa9","#6ecbff")
    if not legacy:
        palette=("#c4a9ff","#f8f3ff","#916fff","#daceff") if cat else ("#66c1ff","#f3fbff","#479ced","#b0ebff")
    if dt<.46:
        f=dt/.46
        p.save();p.setOpacity((1-f)**.64)
        for i in range(11):
            a=i*2*pi/11+count*1.9
            r=53+42*(1-(1-f)**3)+5*sin(7*i)
            x,y=120+r*cos(a),112+r*.83*sin(a)
            if i%2:
                p.save();p.translate(x,y);p.rotate(a*180/pi)
                d.box(-8,-3,19,6,3,palette[i%4],"#293766",1.6);p.restore()
            else:
                d.star(x,y,12-6*f,palette[i%4],i*34+f*110,"#293766")
        p.restore()
    if count>=3 and dt<DIZZY_LENGTH:
        p.save();p.setOpacity(min(1,(DIZZY_LENGTH-dt)*4))
        if painted:p.translate(0,-16)
        d.oval(120,51,58,12,None,"#c8ffffff" if cat else ("#c8fff395" if legacy else "#deb4e8ff"),2.5)
        for i in range(3):
            a=dt*6+i*2*pi/3
            d.star(120+58*cos(a),51+12*sin(a),11,"white" if cat else ("#ffda36" if legacy else "#8adfff"),dt*150,"#191919" if cat else ("#994723" if legacy else "#123967"))
        p.restore()
    if dt<.78:
        p.save();p.setOpacity(min(1,(.78-dt)*5))
        p.translate(160,33-min(dt,.48)*19);p.rotate(-9)
        s="POW!" if count==1 else "×"+str(count)
        w=max(74,15*len(s)+12) if count==1 or count>=100 else 56
        d.box(-w/2,-14,w,28,12,("white" if legacy else "#e6d8ff") if cat else ("#ffdf46" if legacy else "#cbefff"),"#151515" if cat else "#172345",2.6)
        d.text(-w/2,-15,w,28,s,18,"#172345",900)
        p.restore()

@lru_cache(maxsize=128)
def fit(s,width,px,weight):
    from PySide6.QtGui import QFontMetricsF
    return QFontMetricsF(font(px,weight)).elidedText(s,Qt.TextElideMode.ElideRight,width-2)

def plate(d,cat,x,w,h):
    top,bottom,line=("#fb3a295a","#fd181025","#e4d9ff") if cat else ("#fb204275","#fc0f1b39","#d3faff")
    d.box(x,196,w,h,min(19,h*.5),grad(0,196,0,196+h,top,bottom),line,2.2)

def bar(d,cat,x,y,w,r,h=4):
    d.box(x,y,w,h,h/2,"#5a4a71" if cat else "#38527a")
    if r:
        c=("#a388ef","#c5acff","#f3eaff") if cat else ("#479be8","#8bdcff","#e0f7ff")
        d.box(x,y,max(w*r,h),h,h/2,grad(x,0,x+w*r,0,*c))

def tint(cat,ratio,stale):
    if cat:return "#d3d3d3" if stale else "#ffffff"
    return "#ffd380" if stale or (ratio is not None and ratio<=.15) else "#d5f7ff"

def badge(d,cat,label,ratio,stale=False,busy=False,nickname=""):
    x=20 if nickname else (42 if cat else 26)
    w=240-2*x
    plate(d,cat,x,w,39)
    d.p.save();d.p.translate(x+19,211)
    if cat:
        d.stroke("M -7 -4 L -2 0 L -7 4 M 0 4 L 6 4","white",2.3)
    else:
        d.stroke("M -8 6 C -3 3 -4 -6 0 -6 C 4 -6 3 3 8 6",grad(-8,0,8,0,"#72e1ff","#ffffff","#62acfa"),3.2)
    d.p.restore()
    title=nickname or ("Codex" if cat else "Antigravity")
    d.text(x+32,198,w-93,25,fit(title,w-93,15,600),15,"white",600,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft)
    s=("~" if stale else "")+label
    px=(15 if len(s)>4 else 18) if "%" in s else (11 if len(s)>4 else 12)
    d.text(x+w-75,198,63,25,s,px,tint(cat,ratio,stale),800,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight)
    bar(d,cat,x+19,224,w-38,ratio)
    if busy:d.oval(x+w-7,211,2,2,"white")

def name_line(d,nickname):
    if nickname:
        d.text(19,196,202,29,fit(nickname,202,24,600),24,"white",600)
        return 26
    return 0

def mini_badge(d,cat,label,ratio,stale,busy,nickname=""):
    plate(d,cat,15,210,46+(26 if nickname else 0))
    d.p.save();d.p.translate(0,name_line(d,nickname))
    if cat:
        d.stroke("M 38 207 L 48 215 L 38 223 M 52 223 L 62 223","white",4.5)
    else:
        d.stroke("M 39 224 C 45 220 46 205 52 205 C 58 205 59 220 65 224",
                 grad(39,215,65,215,"#72e1ff","#ffffff","#62acfa"),5.5)
    s=("~" if stale else "")+label
    px=32 if "%" in label else (29 if len(s)<=4 else 24)
    d.text(69,195,132,36,s,px,tint(cat,ratio,stale),800)
    bar(d,cat,38,231,164,ratio,5)
    if busy:d.oval(209,216,3.2,3.2,"white")
    d.p.restore()

def dual_badge(d,cat,rows,nickname,stale,busy):
    plate(d,cat,13,214,65+(26 if nickname else 0))
    y=198+name_line(d,nickname)
    for r in rows:
        s={"5 小時":"5h","每週":"7d","每日":"1d"}.get(r.window,r.window)
        d.text(22,y,56,29,fit(s,56,22,700),22,"#eeeeee" if cat else "#d9dbff",700)
        bar(d,cat,78,y+12,45,r.percent/100,6)
        text=("~" if stale else "")+r.value
        d.text(123,y,93,29,text,24 if len(text)>4 else 27,tint(cat,r.percent/100,stale),800)
        y+=31
    if busy:d.oval(218,212,2.5,2.5,"white")


def face_center(cat):
    return 109 if cat else 106

def draw(p,cat,t,label="",ratio=None,dt=100,count=0,gaze=(0,0),hover=False,drag=False,stale=False,busy=False,show_badge=True,compact=False,inflating=False,pressure=0.,motion=1.,look=None):
    look=look or Look.default(cat)
    if look.style=="classic":
        from classic import draw as original
        return original(p,cat,t,label,ratio,dt,count,gaze,hover,drag,stale,busy,show_badge,compact,inflating,pressure,motion)
    d=Ink(p)
    painted=look.mode!="chibi"
    if not cat:
        t+=.94
    mood,blink=facial_state(t,cat,dt,count,ratio,hover,drag,inflating)
    bob=((1.2 if cat else 2.7)*sin(t*2.5)-(2 if hover else 0))*motion
    if painted:bob*=.60
    gaze=(gaze[0]*motion,gaze[1]*motion)
    d.oval(120,186,64+bob,10,radial(120,186,64,"#70000000","#30000000","#00000000"))
    if not cat and not painted:
        d.star(37,80+bob,6+sin(t*3)*2,"#ffe665",12,"#85498a")
        d.star(194,64-bob,5+sin(t*3),"#62f5fe",5,"#405196")
    pivot=181+(face_center(cat)-181)*min(1.,pressure*6)
    p.save();p.translate(120,pivot+bob)
    if inflating:
        swell=motion*pressure*(.042+.019*sin(t*11)) if not painted else 0.
        p.scale(1+swell,1-.4*swell)
        p.rotate(motion*pressure*1.6*sin(t*7))
    if dt<.66:
        a=motion*exp(-dt*7)*sin(dt*25+.39)
        p.translate(8*a*(-1 if count%2 else 1),-motion*abs(sin(dt*9))*11*max(0,1-dt/.55))
        p.rotate((6 if painted else 10)*a*(-1 if count%2 else 1))
        if not painted:p.scale(1+.24*a,1-.32*a)
    elif drag:
        p.rotate(motion*(3 if painted else 6)*sin(9*t))
        if not painted:p.scale(1-.04*motion,1+.06*motion)
    elif painted:
        p.rotate(motion*.42*sin(t*1.65)+gaze[0]*.60)
    else:
        p.rotate(motion*(1 if cat else 2.4)*sin(1.75*t)+gaze[0]*1.2)
        p.scale(1+motion*sin(t*2.5)*.012,1-motion*sin(t*2.5)*.012)
    p.translate(-120,-pivot-2)
    if painted:
        from portrait import illustrate
        illustrate(d,t,cat,mood,gaze,blink,look)
    else:
        chibi(d,t,cat,mood,gaze,blink,look)
    p.restore()
    if inflating:
        for i in range(5):
            phase=(t*1.35+i*.2)%1.
            x=120+(1 if i%2 else -1)*(95+7*sin(i+t*4))
            y=163-138*phase
            r=(3+5*pressure)*sin(pi*phase)
            if r>.6:
                d.oval(x,y,r,r,"#60d7c1ff" if cat else "#61ace3ff","white" if cat else "#eaffff",1.3)
                d.oval(x-r*.3,y-r*.35,r*.27,r*.21,"#ffffffff")
    if dt<DIZZY_LENGTH:
        hit_fx(d,cat,dt,count,painted=painted)
    if show_badge:
        (mini_badge if compact else badge)(d,cat,label,ratio,stale,busy)




def draw_zoom(p,cat,t,w,h,base,scale,ratio,dt,count,gaze,hover,drag,holding,center=None,look=None):
    """Zoom in logical units, with a fixed-size viewport and a steady face at extreme scales."""
    d=Ink(p)
    look=look or Look.default(cat)
    if look and look.style=="classic":
        from classic import draw_zoom as original
        return original(p,cat,t,w,h,base,scale,ratio,dt,count,gaze,hover,drag,holding,center)
    multiple=scale/base
    focus=face_center(cat)
    cx,cy=center if center is not None else (w*.5,(h-50*base)*focus/194)
    # A clipped window can have its pivot close to any of its four corners.
    depth=scale/(2*max(cx,w-cx,cy,h-cy))
    motion=max(0.,min(1.,(1/34-depth)*60))
    p.save()
    if depth<1/31:
        p.translate(cx,cy)
        p.scale(scale,scale)
        p.translate(-120,-focus)
        draw(p,cat,t,ratio=ratio,dt=dt,count=count,gaze=gaze,hover=hover,drag=drag,
             show_badge=False,inflating=holding,pressure=min(1.,(multiple-1)/2.5),motion=motion,look=look)
    elif look.mode!="chibi":
        from portrait import macro
        phase=t if cat else t+.94
        mood,blink=facial_state(phase,cat,dt,count,ratio,hover,drag,holding)
        macro(p,cat,look,focus+2,w,h,cx,cy,scale,phase,mood,blink)
    else:
        # At this depth only the visor / pearl face and mouth intersect the viewport.
        # Rebase in visible coordinates so Qt never rasterizes giant paths.
        y=focus+2
        if cat:
            fill=grad(cx,cy+(78-y)*scale,cx,cy+(145-y)*scale,*SKIN)
        else:
            fill=grad(cx,cy+(78-y)*scale,cx,cy+(145-y)*scale,
                      *SKIN)
        p.fillRect(QRectF(0,0,w,h),fill)
        if depth<.10:
            p.translate(cx,cy)
            p.scale(scale,scale)
            p.translate(-120,-y)
            phase=t if cat else t+.94
            mood,blink=facial_state(phase,cat,dt,count,ratio,hover,drag,holding)
            face(d,phase,cat,mood,(0,0),blink)
    p.restore()
    if depth>1/58:
        # Logarithmic layers keep the shimmer moving even when just a detail fills the screen.
        p.save()
        strength=min(1.,(depth*58-1)*.45)
        unit=max(w,h)
        phase=log2(depth*58)
        for i in range(68):
            f=(phase*.25+i*.236068+.11*sin(i*12.53))%1.
            radius=unit*.052*2**(4*f)
            angle=i*2.39996+.06*sin(t+i)
            p.setOpacity(strength*sin(pi*f)*(.77+.22*sin(2*t+i)))
            x=cx+radius*cos(angle);y=cy+radius*sin(angle)
            if not -60<x<w+60 or not -60<y<h+60:continue
            r=radius*(.035+.012*(i%4))
            c=("#ac85ff","#6e41db","#7548eb")[i%3] if cat else ("#4ab2ff","#0c457f","#4b95ed")[i%3]
            if i%3:
                d.star(x,y,r,c,12*sin(i+t))
            else:
                d.oval(x,y,r,r,None,c,max(1.,r*.1))
        p.restore()



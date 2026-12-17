from art import Ink, grad, radial, path, badge, mini_badge, hit_fx, face_center, facial_state, DIZZY_LENGTH
from PySide6.QtCore import Qt, QRectF
from math import sin, cos, pi, log2, exp
SKIN=("#da919d","#ffe0cf","#fff0de","#ffcab9")

def face(d,t,cat,mood,gaze,blink):
    p=d.p
    ink="#241429" if cat else "#322048"
    for k in (-1,1):
        d.both(k)
        p.translate(92,108)
        if not cat:p.translate(0,-1)
        # Angled eyebrows and a narrow lash line for the cat.
        if cat:
            d.stroke("M -15 -15 Q -4 -20 11 -11","#626266",2.3)
        else:
            d.stroke("M -14 -17 Q -6 -23 9 -18","#ac6572",2.2)
        if mood=="dizzy":
            d.stroke("M -1 0 C 3 -4 5 4 0 5 C -9 7 -10 -9 -1 -10 C 11 -12 15 2 9 10",ink,3.3)
        elif mood=="ouch":
            d.stroke("M -12 -6 L 8 2 L -11 9",ink,4.1)
            d.oval(-12,8,3,3,"#fff",ink,1.1)
        elif mood=="happy" and (not cat or k<0):
            d.stroke("M -13 3 Q 0 -12 12 3",ink,4.7)
        elif blink or mood=="sleep":
            d.stroke("M -14 0 Q 0 9 13 2 M -14 0 L -18 -3",ink,3.4)
        else:
            eye=path("M -17 -9 Q -4 -6 15 0 Q 11 13 -3 12 Q -16 11 -17 -9 Z" if cat else
                     "M -15 -2 C -13 -19 13 -17 14 -1 Q 14 14 0 14 Q -16 14 -15 -2 Z")
            d.shape(eye,"white",ink,1.5)
            p.save();p.setClipPath(eye,Qt.ClipOperation.IntersectClip)
            p.translate(-k*gaze[0]*2,1+gaze[1]*1.8)
            iris=grad(0,-6,0,12,*(("#230d4d","#6228a7","#a454fb","#f8bbff") if cat else
                    ("#361b83","#9252ee","#4edafa","#a4fff8")))
            d.oval(1,0,12 if cat else 11,13,iris,ink,1.45)
            if cat:
                d.stroke("M -7 6 Q -1 12 8 7","#e69bff",1.7)
                d.oval(1,0,3.0,7.7,"#341057")
                d.oval(1,1,1.5,5.1,"#190d28")
                d.oval(-6,3,4,3,radial(-6,3,4,"#bfa9ffff","#00ae62ff"))
            else:d.oval(1,-1,6.4,8.5,ink)
            d.oval(-4,0 if cat else -5,2.65 if cat else 3.8,2.3 if cat else 4,"white")
            d.star(6,5,3.1 if cat else 3.9,"white")
            d.oval(-5,6,1.5,1.2,"white")
            if not cat:d.oval(5,-7,2,2,"#ffd476")
            p.restore()
            if cat:
                d.shape("M -23 -14 L -16 -11 L -18 -16 C -10 -10 -3 -10 17 0 Q 6 2 -14 -5 L -13 3 Q -19 -3 -23 -14 Z",ink)
                d.stroke("M -15 -4 L -21 -7",ink,1.8)
            else:
                d.shape("M -21 -11 L -15 -8 Q -1 -24 13 -9 L 15 -2 Q 2 -18 -12 -6 L -15 4 Z",ink)
                d.stroke("M -15 -7 L -17 -14",ink,2)
        p.save();p.translate(-4,16);p.scale(1,.61 if mood=="puff" else .39)
        d.oval(0,0,16,16,radial(0,0,16,"#ffff738e" if cat else "#ffff849f","#bcff90a6","#00ff9caa"))
        p.restore()
        d.stroke("M -10 14 L -12 17 M -5 14 L -7 18 M 0 14 L -2 17","#ed506f" if cat else "#ef627b",1.28)
        p.restore()
    p.save();p.translate(120,127 if cat else 126)
    if mood in ("puff","dizzy","ouch"):
        d.oval(0,1,4.8,5.6,"#e76284" if cat else "#ee597c",ink,2.3)
    elif mood=="sleep":
        d.stroke("M -4 0 Q 0 3 4 0",ink,1.8)
    elif cat:
        d.shape("M -11 0 Q 0 3 13 -6 C 10 5 3 11 -11 0 Z",grad(0,-3,0,5,"#822d4c","#fe859c"),ink,1.6)
        d.shape("M 3 0 L 11 -4 L 8 4 Z","white")
        d.stroke("M 11 -5 L 13 -5",ink,1.6)
    else:
        d.shape("M -9 -2 Q 0 1 9 -2 Q 7 10 0 9 Q -7 9 -9 -2 Z","#ff6689",ink,2)
        d.oval(0,5,4.5,1.8,"#ffafb2")
    p.restore()

def spectrum(x,y,u,v):
    return grad(x,y,u,v,"#746bff","#43ccff","#3beabf","#fff180","#ffae61","#ff6388","#bd77ff")

def ears(d,t,cat,ink):
    p=d.p
    for k in (-1,1):
        d.both(k)
        p.translate(75,67);p.scale(1,.78 if cat else .80);p.rotate(k*3+6*sin(2.8*t+k)**16);p.translate(-75,-67)
        if cat:
            d.shape("M 50 81 L 43 65 L 48 66 Q 38 45 41 16 Q 43 11 47 13 Q 80 22 101 49 Z",
                    grad(48,17,78,74,"#121214","#3c3c40","#19191b"),"#131315",3.3)
            d.stroke("M 45 45 Q 42 27 45 16 Q 66 23 80 34","#efefef",2)
            d.shape("M 54 62 L 50 26 Q 71 38 80 53 Z",grad(48,30,65,59,"#a25b78","#ffb7c9"))
            d.shape("M 50 60 L 45 47 L 57 52 L 55 41 L 64 51 L 77 47 L 68 71 Z","#ffffff")
        else:
            d.shape("M 72 77 C 50 66 22 15 45 10 C 66 4 94 48 96 69 Z",grad(38,17,81,65,"white","#d9faff","#9ea5ff"),ink,3)
            d.shape("M 74 67 C 54 45 37 12 52 23 Q 72 40 80 61 Z",grad(45,19,76,58,"#ff7695","#ffca6b","#5aefd4"))
            d.stroke("M 41 25 Q 39 15 49 15","#ffffff",3)
        p.restore()

def bow(d,x,y,k,cat,t):
    p=d.p;p.save();p.translate(x,y);p.scale(k,1);p.rotate(9*sin(t*2.6+k))
    ink="#141417" if cat else "#583472"
    silk=grad(-21,-13,9,24,*(("#0b0b0b","#535357","#151516","#38383a") if cat else
               ("#ff8db8","#fc5887","#b653df","#6c6dfa")))
    d.shape("M 0 0 C -17 -22 -24 -15 -20 -7 Q -29 4 -19 7 L -2 3 Q -19 9 -22 27 L -12 22 L -8 28 L 5 3 Q 16 13 18 0 L 13 -11 Z",silk,ink,2.1)
    d.stroke("M -14 -6 L -5 -1 M -5 8 L -14 18","#94ffffff",1.45)
    d.oval(0,0,6,6,"#fefefe" if cat else "#ffda56",ink,1.7)
    p.restore()

def outfit(d,t,cat,ink):
    p=d.p
    # Curling tail / prismatic comet trail.
    p.save();p.translate(156,169);p.rotate(6*sin(t*2));p.translate(-156,-169)
    tail="M 146 168 C 185 199 225 155 207 124 Q 199 112 188 122"
    d.stroke(tail,ink,20)
    d.stroke(tail,grad(175,173,196,117,"#2d2d30","#6b6b70","#161616") if cat else spectrum(160,170,211,125),15)
    d.stroke("M 218 144 Q 219 111 198 118","#f7f7f7",2)
    if cat:d.stroke("M 205 122 Q 196 115 188 122","white",13)
    else:d.star(205,119,14,"#ffdf59",6,ink)
    p.restore()
    d.shape("M 73 157 Q 66 123 94 124 L 144 124 Q 174 120 168 154 L 153 175 L 87 175 Z",
            grad(87,121,125,164,"#88888d","#1c1c1e") if cat else spectrum(76,139,169,153),ink,3)
    d.shape("M 99 131 Q 84 141 82 177 Q 119 188 158 177 Q 157 145 139 131 Z",
            grad(94,141,148,183,"#141415","#49494c","#131315") if cat else grad(98,139,140,178,"#7cbcff","white","#a18bff"),ink,2.5)
    d.stroke("M 120 151 L 120 181","#99999d" if cat else "#8574bf",1.5)
    for k in (-1,1):
        d.both(k)
        p.save();p.translate(95,177);p.rotate(-13)
        d.oval(0,0,15.3,10.6,grad(-3,-9,0,10,"#ffffff","#bcbcc0" if cat else "#c3e8ff"),ink,2.5)
        d.stroke("M -8 -1 L -8 2 M -3 -2 L -3 1","#656569" if cat else "#8e62db",1.6)
        p.restore()
        d.oval(99,147,12,13,"#353537" if cat else "#7766db",ink,2.6)
        d.oval(99,147,8,9,"#121215" if cat else "#91f4ff","white",1.4)
        d.stroke("M 95 145 L 98 148 L 95 150 M 100 150 L 103 150","white" if cat else ink,1.5)
        p.restore()
    d.star(120,158,8,"#e9e9e9" if cat else "#ffda4e",0,ink)
    d.star(119,156,3,"white")

def fringe(d,cat,ink):
    # Overlapping locks with tapered shadows and light-catching streaks.
    hair=grad(96,40,118,112,"#fefefe","#dbdbdf","#ffffff","#ababaf") if cat else grad(96,39,126,109,"#fffcb1","#fefdf5","#d4fbff","#91b9ff")
    line="#606064" if cat else "#634684"
    shadow="#9a9a9d" if cat else "#9988e5"
    d.shape("M 57 107 C 51 58 77 32 120 34 C 169 34 192 70 177 115 Q 163 109 155 86 Q 157 95 163 99 Q 136 97 130 69 Q 130 86 141 95 C 122 97 108 90 104 78 Q 102 90 83 97 L 86 88 Q 74 105 57 107 Z",hair,line,1.6)
    d.shape("M 118 41 Q 86 47 84 75 Q 93 53 118 41 M 110 50 Q 93 61 94 87 Q 90 72 110 50 M 77 66 Q 71 88 63 98 Q 78 94 83 71 Q 79 93 72 96 Q 51 106 77 66 Z",shadow)
    d.shape("M 111 55 Q 109 84 133 93 Q 113 91 106 78 Q 104 86 95 90 Q 106 78 111 55 M 123 49 Q 139 61 142 81 Q 139 68 123 49 M 143 72 Q 149 89 157 95 Q 146 92 143 72",shadow)
    d.stroke("M 116 46 Q 91 45 78 61 M 122 43 Q 153 47 164 73",line,1.15)
    d.shape("M 83 62 Q 113 43 153 61 L 141 60 L 144 66 L 127 61 L 117 65 L 110 59 L 98 66 L 99 61 Z","#caffffff")
    d.oval(74,70,4,2,"white")
    d.oval(81,66,1.9,1.7,"white")
    if not cat:
        d.stroke("M 86 85 Q 95 45 126 46",spectrum(89,83,121,47),5)
        d.stroke("M 93 84 Q 97 65 107 61","white",1.8)

def chibi(d,t,cat,mood,gaze,blink):
    p=d.p
    ink="#18181b" if cat else "#392955"
    dark="#3c3c40" if cat else "#7350a2"
    hair=grad(52,44,63,160,"#f8f8f8","#99999f","#fdfdfd","#6a6a70") if cat else spectrum(35,53,66,159)
    d.shape("M 58 65 C 30 82 55 117 34 145 L 46 140 Q 45 165 74 159 Q 86 178 105 153 L 134 151 Q 169 177 177 153 Q 202 149 198 136 L 205 143 C 186 87 193 56 170 54 Z",hair,ink,3)
    outfit(d,t,cat,ink)
    p.save()
    p.translate(120,110);p.rotate((-5 if cat else 3)+sin(t*1.85)*1.6);p.translate(-120,-110)
    ears(d,t,cat,ink)
    scalp="M 47 105 C 44 62 76 33 105 35 Q 99 27 91 28 Q 109 21 123 34 C 151 29 197 50 193 105 L 180 133 L 59 133 Z"
    d.shape(scalp,hair,ink,2.8)
    d.stroke("M 69 52 Q 89 36 103 38 M 133 35 Q 161 35 177 58","white",2)
    skin=grad(126,78,125,145,*SKIN) if cat else grad(126,78,125,145,"#eea1aa","#ffe6d6","#fff5ea","#ffd5ce")
    d.shape("M 57 103 C 58 65 88 54 120 54 C 159 53 181 72 183 106 C 186 131 158 143 120 144 C 84 143 54 134 57 103 Z",skin,ink,2.4)
    face(d,t,cat,mood,gaze,blink)
    for k in (-1,1):
        d.both(k)
        p.translate(54,97);p.rotate(2.5*sin(t*2+k));p.translate(-54,-97)
        d.shape("M 65 65 Q 32 88 52 122 Q 64 139 55 146 Q 74 144 73 127 Q 81 135 82 144 Q 88 135 80 121 C 64 106 69 80 82 64 Z",hair,ink,2.1)
        d.stroke("M 57 83 Q 46 103 61 121 M 64 115 Q 70 127 67 132","white",2.1)
        d.stroke("M 60 78 Q 48 105 68 120",dark,1.1)
        bow(d,51,107,1,cat,t)
        p.restore()
    fringe(d,cat,ink)
    if cat:
        # Graphite side-sweep and the terminal hairpin.
        d.shape("M 127 37 Q 170 34 185 80 Q 170 71 163 66 Q 165 78 176 87 Q 155 85 146 62 Q 137 43 127 37 Z",
                grad(140,40,164,83,"#1c1c20","#65656b","#1a1a1c"),ink,1.4)
        d.stroke("M 149 49 L 157 56 M 162 58 L 168 63","#9f9fa4",2)
        p.save();p.translate(159,66);p.rotate(24)
        d.box(-15,-10,30,20,8,"#171719","white",1.6)
        d.stroke("M -8 -4 L -3 0 L -8 4 M 0 4 L 8 4","white",2.4)
        p.restore()
        d.stroke("M 161 77 L 175 87 M 175 77 L 162 88",ink,4)
        d.stroke("M 161 77 L 175 87 M 175 77 L 162 88","white",1.8)
    else:
        d.star(160,66,16,"#ffde54",10,"#9c4a60")
        d.star(159,64,8,"white")
        d.star(173,79,7,"#57f4ff",-5,ink)
    p.restore()
    # Oversized cuffs, raised paw tucked against the cat's cheek.
    for k in (-1,1):
        d.both(k)
        up=cat and k<0
        p.translate(80 if up else 77,149 if up else 160+sin(3*t+k)*2)
        p.rotate(-8 if up else -32)
        cloth=grad(-13,0,15,2,"#18181b","#555559","#242428") if cat else grad(-15,0,18,2,"#6480f6","#ccfcff","#ffa1e4")
        d.oval(0,1,15,19,cloth,ink,2.4)
        d.box(-15,-14,30,12,5,cloth,ink,2)
        d.stroke("M -9 -10 L -9 -6 M -4 -10 L -4 -6 M 1 -10 L 1 -6 M 6 -10 L 6 -6","#a9ffffff",1.35)
        d.oval(0,-18,11,8,grad(0,-25,0,-10,"#fff0dc","#ffcab9") if cat else "#fff0df",ink,2)
        d.stroke("M -4 -23 L -4 -20 M 1 -24 L 1 -21","#bc746d" if cat else "#c2798c",1.3)
        p.restore()
    if cat:
        d.star(32,71+2*sin(t*3),7+2*sin(t*3),"white",8,ink)
        d.star(205,53,5+sin(t*3),ink,7,"white")
    else:
        d.stroke("M 44 147 C 74 177 197 165 214 130","#97ffffff",2.7)
        d.star(174+9*sin(t*2),155,6,"#ffdb6c",12,ink)



def draw(p,cat,t,label="",ratio=None,dt=100,count=0,gaze=(0,0),hover=False,drag=False,stale=False,busy=False,show_badge=True,compact=False,inflating=False,pressure=0.,motion=1.):
    d=Ink(p)
    if not cat:
        t+=.94
    mood,blink=facial_state(t,cat,dt,count,ratio,hover,drag,inflating)
    bob=((1.8 if cat else 4.1)*sin(t*2.5)-(5 if hover else 0))*motion
    gaze=(gaze[0]*motion,gaze[1]*motion)
    d.oval(120,186,64+bob,10,radial(120,186,64,"#70000000","#30000000","#00000000"))
    if not cat:
        d.star(37,80+bob,6+sin(t*3)*2,"#ffe665",12,"#85498a")
        d.star(194,64-bob,5+sin(t*3),"#62f5fe",5,"#405196")
    pivot=181+(face_center(cat)-181)*min(1.,pressure*6)
    p.save();p.translate(120,pivot+bob)
    if inflating:
        swell=motion*pressure*(.042+.019*sin(t*11))
        p.scale(1+swell,1-.4*swell)
        p.rotate(motion*pressure*1.6*sin(t*7))
    if dt<.66:
        a=motion*exp(-dt*7)*sin(dt*25+.39)
        p.translate(8*a*(-1 if count%2 else 1),-motion*abs(sin(dt*9))*11*max(0,1-dt/.55))
        p.rotate(10*a*(-1 if count%2 else 1));p.scale(1+.24*a,1-.32*a)
    elif drag:
        p.rotate(motion*6*sin(9*t));p.scale(1-.04*motion,1+.06*motion)
    else:
        p.rotate(motion*(1 if cat else 2.4)*sin(1.75*t)+gaze[0]*2.4)
        p.scale(1+motion*sin(t*2.5)*.012,1-motion*sin(t*2.5)*.012)
    p.translate(-120,-pivot-2)
    chibi(d,t,cat,mood,gaze,blink)
    p.restore()
    if inflating:
        for i in range(5):
            phase=(t*1.35+i*.2)%1.
            x=120+(1 if i%2 else -1)*(95+7*sin(i+t*4))
            y=163-138*phase
            r=(3+5*pressure)*sin(pi*phase)
            if r>.6:
                d.oval(x,y,r,r,"#60eeeeee" if cat else "#61fdbbff","white" if cat else "#eaffff",1.3)
                d.oval(x-r*.3,y-r*.35,r*.27,r*.21,"#ffffffff")
    if dt<DIZZY_LENGTH:
        hit_fx(d,cat,dt,count,True)
    if show_badge:
        (mini_badge if compact else badge)(d,cat,label,ratio,stale,busy)




def draw_zoom(p,cat,t,w,h,base,scale,ratio,dt,count,gaze,hover,drag,holding,center=None):
    """Zoom in logical units, with a fixed-size viewport and a steady face at extreme scales."""
    d=Ink(p)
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
             show_badge=False,inflating=holding,pressure=min(1.,(multiple-1)/2.5),motion=motion)
    else:
        # At this depth only the visor / pearl face and mouth intersect the viewport.
        # Rebase in visible coordinates so Qt never rasterizes giant paths.
        y=focus+2
        if cat:
            fill=grad(cx,cy+(78-y)*scale,cx,cy+(145-y)*scale,*SKIN)
        else:
            fill=grad(cx,cy+(78-y)*scale,cx,cy+(145-y)*scale,
                      "#eea1aa","#ffe6d6","#fff5ea","#ffd5ce")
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
            c=("#606060","#171717","#929292")[i%3] if cat else ("#ffae31","#f34b95","#3878ee")[i%3]
            if i%3:
                d.star(x,y,r,c,12*sin(i+t))
            else:
                d.oval(x,y,r,r,None,c,max(1.,r*.1))
        p.restore()



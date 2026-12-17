"""Layered illustration renderer. Only the visible source region is read for deep zoom."""
from math import sin,cos,pi,atan2,degrees,hypot
from functools import lru_cache
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QPainter,QImage
from art import Ink,grad,radial
from looks import Look
from sprites import illustration,original

SMOOTH=Qt.TransformationMode.SmoothTransformation
IMAGE_HINT=QPainter.RenderHint.SmoothPixmapTransform

def source(cat,look):
    sprite=illustration(cat,look)
    base=Look.outfit(look.style,cat,look.mode,look.hair)
    if look.main.upper()!=base.main.upper():
        from dye import colored
        return sprite,colored(sprite,look.main,base.main,cat,look.style,look.mode,look.hair)
    if look.mode=="lace" and look.style=="jirai":return sprite,original(sprite)
    from dye import themed
    return sprite,themed(sprite,cat,look.style,look.mode,look.hair)

@lru_cache(maxsize=12)
def small(color,mode,cat,style,hair,height):
    look=Look.outfit(style,cat,mode,hair).changed(main=color)
    return source(cat,look)[1].scaledToHeight(height,SMOOTH)

def macro(p,cat,look,y,w,h,cx,cy,scale,t=0.,mood="",blink=False):
    sp,image=source(cat,look)
    left,top=sp.origin
    k=sp.unit*scale
    x=(120-left)/sp.unit
    v=(y-top)/sp.unit
    box=QRectF(x-cx/k,v-cy/k,w/k,h/k)
    if box.width()<.75 or box.height()<.75:
        p.fillRect(QRectF(0,0,w,h),image.pixelColor(int(x),int(v)))
    else:
        p.setRenderHint(IMAGE_HINT)
        p.drawImage(QRectF(0,0,w,h),image,box)
    # Use the same expression when an eye crosses into the clipped zoom view.
    if mood in ("ouch","dizzy","happy","sleep") or blink:
        p.save()
        p.translate(cx,cy)
        p.scale(scale,scale)
        p.translate(-120,-y)
        expression(Ink(p),sp,t,cat,mood,(0.,0.),blink,look.hair=="signature",
                   QRectF(120-cx/scale,y-cy/scale,w/scale,h/scale))
        p.restore()

def illustrate(d,t,cat,mood,gaze,blink,look):
    p=d.p
    sp=illustration(cat,look)
    h=sp.height*sp.unit
    tf=p.deviceTransform()
    height=h*hypot(tf.m11(),tf.m12())
    # Render from a close mip level so individual silver hairs stay smooth even on 30% pets.
    if height<sp.height*.67:
        level=next(k for k in (80,128,192,256,384,512,768,1024) if k>=height)
        image=small(look.main,look.mode,cat,look.style,look.hair,level)
    else:
        image=source(cat,look)[1]
    p.save()
    p.setRenderHint(IMAGE_HINT)
    p.drawImage(QRectF(*sp.origin,sp.width*sp.unit,h),image)
    expression(d,sp,t,cat,mood,gaze,blink,look.hair=="signature")
    particles(d,t,look,mood)
    p.restore()

def particles(d,t,look,mood):
    # Each fleck follows its own path around the outside of the hair.
    p=d.p
    col=QColor(look.trim)
    effect=look.aura
    if effect=="none":return
    for i in range(5 if effect!="snow" else 9):
        phase=(t*(.27 if effect!="snow" else .18)+i*.38197)%1
        depth=sin(pi*phase)
        x=120+(1 if i%2 else -1)*(91+9*sin(2*pi*phase+i*3.9))
        y=24+phase*144 if effect in ("petal","snow") else 167-phase*143
        r=(2.1+2.2*(i%3)/2)*depth
        if r<.55:continue
        p.save()
        p.translate(x,y);p.setOpacity(.85*depth)
        a=QColor(col);a.setAlpha(85)
        clear=QColor(col);clear.setAlpha(0)
        d.oval(0,0,2.6*r,2.6*r,radial(0,0,2.6*r,a,clear))
        if effect=="petal":
            p.rotate(phase*280+171*i)
            p.scale(r/6,r/6)
            d.shape("M 0 6 Q -9 -4 -3 -6 L 0 -4 L 3 -6 Q 9 -4 0 6",grad(-4,-6,3,6,"white",col))
        elif effect=="snow":
            d.oval(0,0,r*.67,r*.67,col,"#bdffffff",.65)
        elif effect=="heart":
            p.rotate(20*sin(3*t+i))
            p.scale(r/6,r/6)
            d.shape("M 0 5 C -13 -1 -4 -9 0 -4 C 4 -9 13 -1 0 5 Z",grad(0,-6,1,5,"white",col),"#c3ffffff",.8)
        else:
            if effect=="star":
                d.stroke(f"M 0 0 L {r*.38} {r*3.7}",grad(0,0,0,r*3.7,col,clear),1.1)
            d.star(0,0,r*(1.6 if effect=="shine" else 1.25),col,16*sin(t*2+i),"#9affffff")
            d.star(0,0,r*.66,"white")
        p.restore()

def cover_eye(d,cat,cool,junior=False):
    # Baked-in irises must be completely opaque under a replacement expression.
    # Keep the soft edge outside both corners rather than across the pupil.
    if junior:
        tones=("#f9eef3","#f8e8f0","#f5e3ec","#00f4deeb")
    else:
        tones=("#eee6f6","#eadbed","#e9d7ea","#00e6cee9") if cool else ("#eddae9","#e8d0e1","#e7cade","#00e0b8d8")
    skin=radial(-3,-1,42,*tones)
    skin.setColorAt(.81 if junior else .71,QColor(tones[2]))
    d.p.save()
    d.p.scale(1.13 if junior else 1.1,.84 if junior else (.49 if cat else .56))
    d.oval(-3,-1,42,42,skin)
    d.p.restore()

SPIRAL="M 0 0 C 2 -4 8 -1 6 4 C 3 11 -9 8 -10 -1 C -11 -14 5 -19 14 -9 C 21 -1 17 12 7 17"

def expression(d,sp,t,cat,mood,gaze,blink,cool=False,visible=None):
    p=d.p
    # Eye centres are keyed separately for every illustration. Eyelashes, tear
    # highlights and catchlights are live painted details, independent of the body.
    x,y,u,v=sp.eyes
    for i,(ex,ey) in enumerate(((x,y),(u,v))):
        xx,yy=sp.stage(ex,ey)
        size=sp.gap*sp.unit
        if visible is not None and not visible.intersects(QRectF(xx-size*.55,yy-size*.55,size*1.1,size*1.1)):
            continue
        p.save();p.translate(xx,yy)
        k=size/100
        p.scale(k,k)
        if sp.junior:p.rotate(degrees(atan2(v-y,u-x)))
        else:p.rotate(((-9 if cat else -19) if i==0 else (-23 if cat else -16)))
        if i==1:p.scale(-1,1)
        if mood=="dizzy":
            cover_eye(d,cat,cool,sp.junior)
            if sp.junior:p.scale(1.32,1.32)
            p.rotate((t*220)%360)
            d.stroke(SPIRAL,"#fdf8ff",7.4)
            d.stroke(SPIRAL,"#38234f" if cat else "#152955",4.6)
        elif mood=="ouch" or mood=="sleep" or blink or (mood=="happy" and i==0):
            cover_eye(d,cat,cool,sp.junior)
            if sp.junior:p.scale(1.1,1.28)
            ink=grad(-34,0,18,0,"#572331","#200f23","#30131c")
            if mood=="ouch":
                d.stroke("M -24 -10 L 9 1 L -20 10",ink,4.9)
                d.oval(-26,11,3,4,"#dbf4ff","#b18898",1.1)
            elif mood=="happy":
                d.shape("M -36 4 Q -29 5 -22 -2 Q 2 -20 21 4 Q 1 -10 -13 1 Q -25 10 -36 4 Z",ink)
            else:
                d.shape("M -37 -5 Q -12 10 20 -1 Q -12 17 -37 -5 Z",ink,ink,.8)
                d.stroke("M -29 -1 L -32 -5 M -23 2 L -29 -4",ink,1.7)
        else:
            p.setOpacity(.6+.18*sin(t*3+i))
            d.star((-1 if i else 1)*(-1+gaze[0]*3),-2+gaze[1]*2,2.3+sin(t*3+i)*.85,"white")
        p.restore()



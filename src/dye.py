"""Real-time clothing dyes for the wardrobe. The PNG texture stays unchanged.
The indexed material shader maps dark, mid and bright folds separately, applying
the selected colour only to the fabric. Qt performs the pixel conversion.
"""
from functools import lru_cache
from PySide6.QtGui import QImage,QColor,QPainter,QPainterPath,qRgb,qRgba
from PySide6.QtCore import Qt,QRectF
from sprites import original
from art import path as vector_path,radial

F=QImage.Format

def ramp(tint,base):
    r,g,b=QColor(tint).getRgb()[:3]
    mid=max(64,min(189,QColor(base).lightness()))
    def curve(l,c):
        if l<=mid:
            return round((l/mid)**.84 * c)
        return round(c+(255-c)*((l-mid)/(255-mid))**1.5)
    return [qRgb(*[curve(i,x) for x in (r,g,b)]) for i in range(256)]

@lru_cache(maxsize=5)
def gray_ink(sp):
    gray=original(sp).convertToFormat(F.Format_Grayscale8)
    if not gray.reinterpretAsFormat(F.Format_Indexed8):
        raise ValueError("Grayscale dye table unavailable")
    return gray

@lru_cache(maxsize=4)
def clothing(sp,cat,style):
    image=original(sp)
    w,h=image.width(),image.height()
    # Match the neckline and sleeves, excluding the face and anything held in front.
    overlay=QImage(w,h,F.Format_Alpha8)
    overlay.fill(0)
    with QPainter(overlay) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(w/1000,h/1000)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("white"))
        if sp.junior:
            p.resetTransform()
            p.translate(-sp.rect[0],-sp.rect[1])
            path=STORY_CLOTH[sp.sheet,style,cat]
            if isinstance(path,tuple):
                # Matching poses can share a seam at an offset on the atlas.
                p.translate(*path)
                path=STORY_CLOTH[sp.sheet,style,True]
            p.drawPath(vector_path(path))
        elif sp.sheet in TAILORED:
            p.resetTransform()
            p.translate(-sp.rect[0],-sp.rect[1])
            p.drawPath(vector_path(TAILORED[sp.sheet]))
            return overlay
        elif sp.sheet.removeprefix("gem_") in ("study","sugar","moon","petals2","frost","orbit"):
            p.resetTransform()
            p.translate(-sp.rect[0],-sp.rect[1])
            p.drawPath(vector_path(SLEEVES[style,cat]))
        else:
            key=(sp.sheet,cat,style)
            outlines=SHAPES.get(key, DEFAULTS[cat])
            path=QPainterPath()
            for shape in outlines:
                coords=iter(shape)
                path.moveTo(next(coords),next(coords))
                for x in coords:path.lineTo(x,next(coords))
                path.closeSubpath()
            p.drawPath(path)
    # A second mask protects the original warm and cool skin, gold details and
    # fine coloured outlines within the sleeves. Computed once per garment.
    rgb=image.convertToFormat(F.Format_RGBA8888)
    px=rgb.constBits()
    coverage=overlay.bits()
    for y in range(h//2,h):
        start=y*overlay.bytesPerLine()
        pos=y*rgb.bytesPerLine()
        for x in range(w):
            m=start+x
            if not coverage[m]:continue
            i=pos+4*x
            r,g,b,a=px[i:i+4]
            if a<6 or (r>g+7 and r>b-9 and r>45):
                coverage[m]=0
            elif not sp.junior and not cat and style not in ("coat","kimono") and b<r+5 and r>70:
                coverage[m]=0
    # Soften the transition at seams and where fabric turns under the cuffs.
    return overlay.scaled(max(1,w//7),max(1,h//7),Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation).scaled(w,h,
                         Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)

@lru_cache(maxsize=6)
def colored(sp,tint,base,cat,style,mode,hair="signature"):
    cloth=QImage(gray_ink(sp))
    cloth.setColorTable(ramp(tint,base))
    toned=cloth.convertToFormat(F.Format_ARGB32_Premultiplied)
    toned.setAlphaChannel(clothing(sp,cat,style))
    out=themed(sp,cat,style,mode,hair).copy()
    with QPainter(out) as p:
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        p.setOpacity(.94)
        p.drawImage(0,0,toned)
    return out

DEFAULTS={
 True:[(0,1000,0,730,135,654,250,566,408,605,517,650,630,584,710,606,881,801,940,995)],
 False:[(0,1000,0,877,130,681,300,602,445,645,521,665,615,590,800,650,873,824,1000,938,1000,1000)]}
SHAPES={}
TAILORED={
"cool_cat":"""M 228 1089 L 251 1000 Q 353 934 366 824 Q 392 741 411 688 L 437 660
L 455 693 L 494 735 L 537 696 Q 586 662 623 664 Q 698 682 699 716
L 674 738 Q 813 804 885 699 L 978 730 Q 1110 668 1121 823
Q 1199 877 1207 949 Q 1302 994 1303 1154 L 795 1170 L 771 1139 L 807 1123
Q 767 1096 802 1061 L 747 1055 L 572 1044 L 495 1101 L 442 1114 L 435 1166
L 290 1166 Z""",
"cool_bun":"""M 60 1129 L 141 955 L 243 904 Q 306 846 354 797 L 381 741
Q 442 654 483 655 L 606 734 L 662 680 Q 711 741 801 749 L 864 690 L 804 821
L 810 918 L 846 943 L 816 980 L 821 1067 L 799 1109 L 805 1166 L 137 1166 Z
M 1032 1027 L 1101 992 L 1132 901 L 1224 968 L 1306 1009 L 1313 1166
L 1054 1166 Q 1100 1087 1032 1027 Z"""
}

for sheet_name in ("accent_cat","frost_cat","lilac_cat","pearl_cat"):
    TAILORED[sheet_name]=TAILORED["cool_cat"]
TAILORED["crystal_bun"]=TAILORED["cool_bun"]

# Everyday sets share the same identity colours as the lace collection.
# Keep the iris highlights and use a cool complexion for face, neck and hands.
HANDS={
 ("hood",True):[(482,535,688,681)],
 ("knit",False):[(440,636,581,771),(800,667,960,820)],
 ("sailor",True):[(208,533,278,592)],("sailor",False):[(831,544,973,626)],
 ("maid",True):[(350,1170,462,1247)],("maid",False):[(806,1082,966,1243)],
 ("mage",True):[],("mage",False):[(775,498,865,584),(1096,507,1178,586)],
 ("royal",True):[(366,1079,453,1182)],("royal",False):[(855,1006,954,1100),(1053,1019,1159,1110)],
 ("uniform",True):[(365,1169,500,1247)],("uniform",False):[(936,1151,1024,1249)],
 ("coat",True):[(361,433,433,551)],("coat",False):[(842,362,940,456),(969,345,1044,462)],
 ("kimono",True):[(433,468,533,573)],("kimono",False):[(845,358,932,473),(981,367,1065,482)],
 ("rain",True):[(241,1147,352,1244)],("rain",False):[(885,1118,1036,1244)]}

def gradient_table(stops):
    table=[]
    for (a,color1),(b,color2) in zip(stops,stops[1:]):
        lo=QColor(color1).getRgb()[:3];hi=QColor(color2).getRgb()[:3]
        for i in range(a,b):
            table.append(qRgb(*(round(l+(r-l)*(i-a)/(b-a)) for l,r in zip(lo,hi))))
    return table

TONE={
 True:gradient_table([(0,"#020204"),(82,"#424247"),(150,"#909099"),(228,"#E4E4ED"),(256,"#FFFFFF")]),
 False:gradient_table([(0,"#07030F"),(64,"#28184A"),(131,"#6641AA"),(183,"#9973EC"),(229,"#E3D7FF"),(256,"#FFFFFF")])}
SKINTONE=gradient_table([(0,"#0D0910"),(80,"#75556F"),(148,"#B58FAE"),(190,"#DFC3DA"),(221,"#F0E1F0"),(256,"#FFF9FD")])
PORCELAIN=gradient_table([(0,"#190f1b"),(76,"#764c67"),(148,"#bd93b4"),(190,"#e5cfe4"),(222,"#f1e6f2"),(256,"#fffafd")])
JEWEL_TONES={
 True:gradient_table([(0,"#090318"),(40,"#301550"),(80,"#5834a1"),(117,"#916edb"),(157,"#c8b8ee"),(204,"#ebe8fb"),(256,"#fff")]),
 False:gradient_table([(0,"#020816"),(42,"#0d2352"),(83,"#145195"),(125,"#519fe5"),(172,"#b0d5f8"),(215,"#e8f2ff"),(256,"#fff")])}
IRIS=gradient_table([(0,"#070622"),(60,"#201b66"),(100,"#3537b4"),(151,"#8276fc"),(196,"#acc6ff"),(240,"#eef6ff"),(256,"#fff")])
HAIR_DYE=gradient_table([(0,"#09051a"),(70,"#2c1e55"),(128,"#6954c0"),(177,"#a182f7"),(222,"#d9caff"),(256,"#fff")])

def layer(sp,table):
    material=QImage(gray_ink(sp))
    material.setColorTable(table)
    return material.convertToFormat(F.Format_ARGB32_Premultiplied)

def eyes_path(sp):
    x0,y0=sp.rect[:2]
    x,y,u,v=sp.eyes
    eyes=QPainterPath()
    for left,top in ((x,y),(u,v)):
        r=sp.gap*.161
        eyes.addEllipse(QRectF(left-x0-r,top-y0-r*.61,r*2,r*1.22))
    return eyes

# Keep white fabric neutral under the coloured ribbons. This layer is confined to
# the garment; it is never used on the face, curls or plush animals.
WHITE=[qRgba(i,i,i,max(0,min(255,(i-135)*5))) for i in range(256)]
def white_fabric(sp,style,image):
    if sp.junior:
        # The original story portrait has a white smock beneath the violet
        # ribbons. Desaturate only the folds, preserving hair, skin and trim.
        if sp.sheet!="sprout_cat":return image
        outline=STORY_CLOTH[sp.sheet,style,True]
    else:
        if style not in ("sailor","knit","maid","biker","uniform","astro","mage","royal","rain","coat"):return image
        outline=SLEEVES[style,True]
    out=image.copy()
    with QPainter(out) as p:
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        p.translate(-sp.rect[0],-sp.rect[1])
        p.setClipPath(vector_path(outline))
        p.drawImage(sp.rect[0],sp.rect[1],layer(sp,WHITE))
    return out

def tint_locks(sp,image,hair):
    # Hair colour for the optional monochrome clothes, with light feathered edges.
    x,y,u,v=sp.eyes
    cx,cy=(x+u)*.5-sp.rect[0],(y+v)*.5-sp.rect[1]
    g=sp.gap
    mask=QImage(sp.width,sp.height,F.Format_Alpha8)
    mask.fill(0)
    with QPainter(mask) as p:
        p.setPen(Qt.PenStyle.NoPen)
        p.translate(cx,cy);p.scale(g,g)
        def spot(x,y,w,h,strength=255):
            p.save();p.translate(x,y);p.scale(w,h)
            p.setBrush(radial(0,0,1,QColor(255,255,255,strength),QColor(255,255,255,strength//2),QColor(0,0,0,0)))
            p.drawEllipse(QRectF(-1,-1,2,2));p.restore()
        if hair=="lavender":
            spot(-.2,-1.02,1.58,1.14)
            spot(1.0,-.76,.65,1.0)
        spot(-1.94,1.58,.74,1.7,137 if hair=="accent" else 255)
        spot(1.59,.63,.6,.91,119 if hair=="accent" else 239)
        if hair=="frost":
            spot(-2.04,2.46,.52,1.1)
            spot(-.26,-.78,1.35,.84,66)
    tint=layer(sp,HAIR_DYE)
    tint.setAlphaChannel(mask)
    out=image.copy()
    with QPainter(out) as p:
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        p.drawImage(0,0,tint)
        p.setClipPath(eyes_path(sp))
        p.drawImage(0,0,layer(sp,IRIS))
    return out

@lru_cache(maxsize=10)
def themed(sp,cat,style,mode,hair):
    if sp.junior:
        if hair=="signature":return white_fabric(sp,style,original(sp)) if cat else original(sp)
        return story_palette(sp,cat,hair)
    if style=="jirai":return original(sp)
    if mode=="paint":
        image=everyday(sp,cat,style,hair=="signature")
    else:
        image=original(sp)
        if cat and hair=="signature":return white_fabric(sp,style,image)
    if cat and hair in ("lavender","frost","accent"):
        return tint_locks(sp,image,hair)
    return image

@lru_cache(maxsize=5)
def everyday(sp,cat,style,signature=False):
    image=original(sp)
    out=layer(sp,(JEWEL_TONES if signature else TONE)[cat])
    skin=layer(sp,PORCELAIN if signature else SKINTONE)
    x,y,u,v=sp.eyes
    cx,cy=(x+u)/2,(y+v)/2
    w,h=sp.width,sp.height
    mask=QImage(w,h,F.Format_Alpha8)
    mask.fill(0)
    x0,y0=sp.rect[:2]
    pix=image.constBits()
    cover=mask.bits()
    reach=sp.gap
    regions=[(cx-reach,cy-reach*.75,cx+reach*.92,cy+reach*1.05)]
    if cat:regions.append((x-reach*.56,y,x+reach*.66,y+reach*.98))
    regions.append((cx+reach*.10,cy+reach*.63,cx+reach*.89,cy+reach*1.48))
    regions.extend(HANDS[style,cat])
    for x1,y1,x2,y2 in regions:
        rx=(x2-x1)*.5;ry=(y2-y1)*.5
        wx=[((i+x0-x1-rx)/rx)**2 for i in range(w)]
        for row in range(max(0,int(y1-y0)),min(h,int(y2-y0))):
            wy=((row+y0-y1-ry)/ry)**2
            a=row*image.bytesPerLine()
            j=row*mask.bytesPerLine()
            for col in range(max(0,int(x1-x0)),min(w,int(x2-x0))):
                i=a+4*col
                red=pix[i+2]
                green,blue=pix[i+1],pix[i]
                if red>green+6 and red>blue+1 and red>green+blue*.02 and wx[col]+wy<1:
                    opacity=min(255,(red-blue-1)*15,(red-green-5)*14,(1-wx[col]-wy)*690)
                    cover[j+col]=max(cover[j+col],int(opacity))
    skin.setAlphaChannel(mask)
    if signature:
        # Tint only the painted skin, so a curl crossing a cheek stays white.
        with QPainter(skin) as p:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            p.translate(cx-x0,cy-y0);p.scale(reach,reach)
            p.rotate(-21)
            p.scale(1,.51)
            for xx in (-.55,.55):
                p.fillRect(QRectF(xx-.42,-.06,.84,.84),radial(xx,.36,.42,"#75db82ac","#35e3a2bd","#00e3a2bd"))
    with QPainter(out) as p:
        if signature and cat:
            white=layer(sp,WHITE)
            white.setAlphaChannel(clothing(sp,cat,style))
            p.drawImage(0,0,white)
        p.drawImage(0,0,skin)
        p.save()
        p.setClipPath(eyes_path(sp))
        p.drawImage(0,0,layer(sp,IRIS) if cat and signature else image)
        p.restore()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        p.drawImage(0,0,image)
    return out


# Per-garment silhouettes in atlas pixel coordinates. The left and right
# sleeves can be separate subpaths where a book, animal or cup lies in front.
SLEEVES={
("hood",True):"""M 147 484 Q 123 406 190 378 L 227 366 L 244 345 L 317 362
L 357 400 L 415 329 L 458 312 Q 549 385 576 483 L 619 584 L 587 629 L 389 629 L 347 613 L 348 563 L 235 551 L 191 581 L 161 490 Z""",
("hood",False):"""M 768 480 Q 792 386 864 383 L 895 362 L 954 378 L 1011 432
L 1083 331 Q 1175 318 1211 472 L 1250 595 L 1220 626 L 982 626 L 966 572 L 864 551 L 823 584 L 796 493 Z""",
("knit",True):"""M 88 1252 Q 66 1134 125 1094 L 143 1015 L 181 981 L 213 984 L 239 973 L 285 984
L 361 1020 L 441 965 L 512 981 L 547 1066 L 597 1146 L 628 1232 L 590 1252 L 316 1252 L 314 1190 L 267 1189 L 243 1253 Z""",
("knit",False):"""M 767 1252 Q 695 1210 781 1098 L 818 1002 L 902 981 L 960 991 L 1021 1020
L 1097 967 L 1151 988 L 1234 1169 L 1253 1246 L 973 1246 L 965 1183 L 915 1183 L 887 1252 Z""",
("sailor",True):"""M 120 602 Q 93 477 178 350 L 238 348 L 287 349 L 374 399 L 416 329 L 519 366
L 570 572 L 566 626 L 343 626 L 341 556 L 271 544 L 226 565 L 202 624 Z""",
("sailor",False):"""M 694 626 L 730 500 L 800 355 L 927 334 L 983 408 L 1029 341 L 1135 365 L 1177 450
L 1223 563 L 1216 626 L 1096 626 L 1061 554 L 957 555 L 932 626 Z""",
("maid",True):"""M 76 1242 L 98 1172 L 110 1080 L 155 1006 L 190 1028 L 255 1047
L 297 980 L 363 1001 L 421 960 L 519 988 L 602 1117 L 610 1250 L 478 1249
L 426 1146 L 434 1082 L 369 1071 L 282 1143 L 265 1201 L 200 1249 Z""",
("maid",False):"""M 670 1248 L 717 1171 L 707 1099 L 785 984 L 804 1008 L 843 1067 L 893 1055 L 895 994
L 978 1016 L 1045 955 L 1130 964 L 1208 1048 L 1240 1192 L 1235 1248 L 1076 1248 L 1010 1162
L 926 1204 L 905 1246 Z""",
("mage",True):"""M 3 609 L 43 511 L 143 395 L 241 346 L 308 360 L 375 402 L 451 356 L 523 395
L 628 528 L 624 624 L 485 622 L 510 509 L 473 490 L 384 513 L 301 491 L 270 522 L 267 555
L 198 557 L 147 622 Z""",
("mage",False):"""M 632 617 L 642 520 L 757 441 L 796 367 L 864 347 L 931 365 L 992 401 L 1082 337
L 1157 405 L 1241 542 L 1249 616 L 1110 620 L 1140 511 L 1019 528 L 895 519 L 897 564
L 834 560 L 779 622 Z""",
("royal",True):"""M 10 1241 L 86 1140 L 176 1005 L 217 990 L 264 971 L 321 986 L 379 1012 L 419 971
L 534 1025 L 611 1118 L 610 1248 L 299 1248 L 283 1190 L 224 1185 L 148 1246 Z""",
("royal",False):"""M 642 1249 L 701 1146 L 806 1012 L 913 987 L 981 1011 L 1057 999 L 1149 1011 L 1221 1108
L 1251 1249 L 963 1249 L 935 1191 L 867 1184 L 786 1249 Z""",
("kimono",True):"""M 0 594 L 42 521 L 130 470 L 172 403 L 190 337 L 245 336 L 302 371 L 311 331 L 388 371 L 401 319
L 475 367 L 511 373 L 583 471 L 569 517 L 628 589 L 612 626 L 402 626 L 360 564 L 269 566 L 217 626 L 49 626 Z""",
("kimono",False):"""M 649 624 L 658 502 L 769 455 L 824 346 L 939 320 L 1018 376 L 1048 332
L 1125 399 L 1210 492 L 1254 570 L 1254 623 L 1112 623 L 1051 505 L 1096 474 L 1112 412 L 990 400
L 960 464 L 977 529 L 918 625 Z""",
("rain",True):"""M 4 1231 L 142 1096 L 113 1059 L 217 956 L 283 955 L 378 979 L 461 945 L 533 1031 L 615 1191
L 617 1253 L 540 1253 L 519 1174 L 481 1122 L 394 1130 L 371 1161 L 408 1253 L 105 1252 Z""",
("rain",False):"""M 647 1247 L 724 1104 L 803 976 L 892 939 L 1010 977 L 1093 944 L 1193 1051
L 1253 1213 L 1243 1253 L 1168 1253 L 1152 1172 L 1071 1132 L 969 1131 L 951 1171 L 1034 1222 L 1034 1253 Z""",
("coat",True):"""M 43 623 L 81 481 L 87 413 L 167 348 L 253 341 L 290 366 L 335 337 L 466 301 L 512 361
L 597 512 L 618 623 L 515 623 L 504 481 L 491 386 L 438 362 L 356 372 L 361 498 L 440 513 L 478 623 Z""",
("coat",False):"""M 671 626 L 695 542 L 728 442 L 814 350 L 863 329 L 1009 371 L 1114 333 L 1196 420
L 1252 594 L 1241 626 L 1091 625 L 1084 512 L 1101 442 L 1035 389 L 965 393 L 930 442 L 958 537 L 958 626 Z""",
("uniform",True):"""M 95 1253 L 114 1072 L 154 1010 L 207 990 L 287 977 L 349 1022 L 406 961 L 524 1001
L 556 1113 L 617 1181 L 606 1253 L 356 1253 L 342 1165 L 230 1166 L 168 1219 L 146 1253 Z""",
("uniform",False):"""M 719 1250 L 753 1109 L 781 988 L 908 961 L 993 1010 L 1074 955 L 1168 991
L 1229 1181 L 1238 1248 L 1075 1248 L 1021 1074 L 875 1053 L 837 1096 L 891 1209 L 988 1221 L 1000 1249 Z""",
("astro",True):"""M 88 617 L 112 467 L 181 358 L 218 343 L 314 340 L 432 339 L 519 393 L 584 478 L 594 622
L 350 622 L 317 554 L 242 548 L 178 621 Z""",
("astro",False):"""M 738 619 L 756 465 L 839 360 L 934 353 L 1065 333 L 1161 359 L 1218 478 L 1249 621
L 1126 621 L 1135 547 L 1032 537 L 1007 618 Z""",
("biker",True):"""M 76 1246 L 119 1111 L 160 1007 L 239 971 L 301 994 L 356 1015 L 423 957 L 536 995 L 607 1211
L 603 1246 L 325 1246 L 291 1186 L 232 1184 L 172 1246 Z""",
("biker",False):"""M 746 1249 L 755 1160 L 811 995 L 931 973 L 999 1019 L 1071 941 L 1165 983
L 1225 1125 L 1237 1249 Z"""}


# Draw the quick colour variations in the wardrobe without loading a second
# copy of every sheet. The cool-colour mask leaves skin and paper whites alone.
COOL_MASK=bytes(max(0,min(255,(i-7)*12)) for i in range(256))
INVERSE=bytes(reversed(range(256)))

@lru_cache(maxsize=4)
def story_ink(sp):
    w,h=sp.width,sp.height
    rgba=original(sp).convertToFormat(F.Format_RGBA8888)
    px=bytes(rgba.constBits())
    # Qt's saturating add computes 255 - (blue - red), clamped to 255.
    r=QImage(px[0::4],w,h,w,F.Format_Grayscale8).convertToFormat(F.Format_RGB32)
    b=QImage(px[2::4].translate(INVERSE),w,h,w,F.Format_Grayscale8).convertToFormat(F.Format_RGB32)
    with QPainter(r) as p:
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        p.drawImage(0,0,b)
    alpha=bytes(r.constBits())[::4].translate(INVERSE).translate(COOL_MASK)
    mask=QImage(alpha,w,h,w,F.Format_Alpha8).copy()
    with QPainter(mask) as p:
        p.setPen(Qt.PenStyle.NoPen)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.setBrush(QColor("white"))
        for x,y in zip(sp.eyes[::2],sp.eyes[1::2]):
            x-=sp.rect[0];y-=sp.rect[1]
            a,b=sp.gap*.365,sp.gap*.295
            p.drawEllipse(QRectF(x-a,y-b,2*a,2*b))
    return mask

def story_palette(sp,cat,hair):
    image=original(sp).copy()
    mask=story_ink(sp)
    tone=layer(sp,TONE[cat])
    if cat and hair in ("frost","accent","lavender"):
        # Local highlights on the two locks. The fabric stays monochrome.
        wash=QImage(sp.width,sp.height,F.Format_Alpha8)
        wash.fill(0)
        with QPainter(wash) as p:
            p.setPen(Qt.PenStyle.NoPen)
            p.scale(sp.width,sp.height)
            def glow(x,y,rx,ry,opacity):
                p.save();p.translate(x,y);p.scale(rx,ry)
                c=QColor("white");c.setAlpha(opacity)
                shade=radial(0,0,1,c,Qt.GlobalColor.transparent)
                shade.setColorAt(.5,c)
                p.setBrush(shade);p.drawEllipse(QRectF(-1,-1,2,2));p.restore()
            amount=113 if hair=="accent" else 255
            glow(.11,.75,.18,.35,amount)
            glow(.82,.69,.15,.28,amount)
            if hair=="lavender":
                glow(.47,.31,.62,.43,237)
            elif hair=="accent":
                glow(.31,.35,.12,.32,163)
        shine=layer(sp,HAIR_DYE) if hair=="lavender" else original(sp).copy()
        shine.setAlphaChannel(wash)
        with QPainter(tone) as p:p.drawImage(0,0,shine)
    tone.setAlphaChannel(mask)
    with QPainter(image) as p:
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        p.drawImage(0,0,tone)
    return image

# Seam paths in original sheet coordinates, kept separate from face anchors.
STORY_CLOTH={
 ("sprout_cat","jirai",True):"""M 171 1174 L 170 1097 L 236 999 L 261 937 L 308 901
 Q 268 827 367 842 L 380 831 Q 474 860 524 853 L 598 827 Q 665 895 757 821
 L 844 860 Q 964 791 968 911 L 1019 982 L 1100 1058 L 1106 1230 L 713 1230 L 729 1181
 L 706 1123 Q 592 1052 566 1144 L 572 1230 L 170 1230 Z""",
 ("sprout_bun","jirai",False):"""M 176 1230 L 181 1083 L 225 1015 L 257 921 L 296 910
 Q 270 830 364 837 L 388 824 Q 471 846 521 857 L 590 826 Q 666 891 736 825
 L 758 823 Q 669 916 699 945 L 750 934 L 735 1007 L 701 1056 L 625 1194
 L 646 1230 Z M 835 1152 L 855 1106 L 824 1045 L 901 1052 L 981 1002 L 1070 1025
 L 1118 1111 L 1111 1230 L 834 1230 Z""",
}


STORY_CLOTH.update({
 ("kids_study","hood",True):"""M 91 552 L 129 467 L 144 439 L 193 400 Q 227 392 271 414 L 277 396
 L 313 397 L 342 432 L 390 393 L 431 380 Q 515 386 505 462 Q 544 513 536 581 L 507 618 L 384 614
 L 368 602 L 385 578 Q 395 518 312 536 L 285 477 L 149 473 L 179 611 L 94 601 Z""",
 ("kids_study","hood",False):(633,0),
 ("kids_study","knit",True):"""M 86 1199 L 117 1092 L 152 1052 L 181 1043 L 197 1015
 L 265 1042 L 282 1020 Q 346 1046 427 1001 L 453 1027 L 489 1039 L 508 1083
 Q 551 1130 529 1232 L 357 1252 L 345 1224 L 362 1216 L 355 1170 L 339 1171 L 348 1155
 L 371 1150 Q 380 1098 336 1074 L 302 1029 L 287 1026 L 243 1074 L 179 1076
 Q 143 1080 191 1167 L 189 1186 L 172 1214 L 170 1245 L 83 1242 Z""",
 ("kids_study","knit",False):"""M 716 1184 L 746 1091 L 778 1049 L 811 1042 L 824 1013
 L 891 1040 L 904 1024 Q 974 1040 1063 1006 L 1080 1023 L 1123 1053 L 1138 1080
 Q 1193 1140 1172 1242 L 989 1252 L 981 1234 Q 1000 1193 968 1169 L 1007 1153
 Q 1041 1096 960 1090 Q 897 1009 856 1096 Q 748 1119 836 1188 L 837 1240 L 718 1247 Z""",
 ("kids_sugar","sailor",True):"""M 93 587 L 123 510 L 153 480 L 158 431 L 213 398 L 284 407 L 280 388
 L 308 392 Q 361 438 384 380 L 467 398 L 501 440 L 516 499 Q 552 525 535 608
 L 377 622 L 354 561 Q 278 540 266 605 L 112 622 Z""",
 ("kids_sugar","sailor",False):(618,0),
 ("kids_sugar","maid",True):"""M 100 1249 L 119 1181 L 132 1130 L 166 1090 L 161 1053 L 199 1023
 L 275 1048 L 289 1019 Q 362 1058 393 1012 L 450 1016 L 477 1030 L 471 1063
 Q 557 1122 537 1227 L 525 1254 L 405 1254 L 425 1222 L 415 1185 L 392 1168 L 387 1126
 L 369 1107 L 378 1081 L 354 1065 L 318 1085 L 323 1100 L 293 1127 L 287 1175
 L 266 1190 L 269 1245 L 219 1254 Z""",
 ("kids_sugar","maid",False):(619,0),
})


STORY_CLOTH.update({
 ("kids_magic","mage",True):"""M 22 587 L 169 464 L 162 441 L 222 418 L 280 445 L 290 417
 Q 345 453 408 398 L 449 397 L 486 450 L 474 469 L 599 580 L 592 618 L 424 618
 L 429 574 L 402 552 L 405 518 L 364 499 L 297 519 L 243 501 L 201 502
 L 180 522 L 202 619 L 30 617 Z""",
 ("kids_magic","mage",False):(606,0),
 ("kids_magic","royal",True):"""M 54 1209 L 105 1176 L 125 1147 L 149 1134 Q 143 1074 211 1058
 L 227 1044 L 282 1063 L 295 1041 Q 353 1070 389 1034 L 403 1050 L 363 1093 L 358 1141
 L 329 1168 L 309 1239 L 84 1245 Z M 397 1184 L 487 1133 L 517 1140 L 570 1218 L 557 1249
 L 422 1249 L 441 1219 L 427 1198 Z""",
 ("kids_magic","royal",False):(604,0),
 ("kids_imp","jirai",True):"""M 17 607 L 111 529 L 132 485 L 206 429 L 229 439 L 272 428 L 297 437
 L 308 424 L 363 454 L 405 414 L 466 432 L 441 452 L 506 463 L 528 517
 L 600 599 L 594 623 L 359 620 L 352 587 L 334 568 L 293 574 L 276 616 L 21 621 Z""",
 ("kids_imp","jirai",False):"""M 647 608 L 721 528 Q 717 489 805 447 L 842 439 L 901 453 L 911 426 L 970 460 L 1014 419
 L 1089 438 L 1058 463 Q 1145 492 1152 551 L 1238 596 L 1215 621 L 973 620 L 976 595
 L 950 567 L 914 573 L 895 618 L 653 621 Z""",
 ("kids_imp","hood",True):"""M 74 1187 Q 84 1112 139 1091 L 137 1125 Q 211 1187 263 1118
 L 283 1081 L 278 1052 L 314 1067 L 345 1096 L 377 1066 L 420 1047 L 395 1091
 Q 429 1203 510 1153 L 529 1116 L 567 1187 L 536 1249 L 95 1254 Z""",
 ("kids_imp","hood",False):"""M 669 1246 Q 668 1123 759 1083 L 757 1117 Q 816 1194 891 1114 L 901 1061
 L 941 1076 L 952 1097 L 1001 1062 L 996 1105 Q 1043 1209 1122 1114 L 1126 1095
 Q 1194 1123 1197 1237 L 1157 1254 L 679 1253 Z""",
 ("kids_storm","rain",True):"""M 79 590 L 108 504 L 147 465 Q 122 422 204 395 L 367 457 L 440 396 L 490 436 L 504 491
 L 450 464 Q 422 447 394 482 Q 318 476 358 538 L 383 562 L 388 611 L 249 613
 L 270 579 Q 260 517 196 550 L 178 584 L 173 619 L 98 618 Z
 M 427 548 L 501 521 L 508 495 L 543 520 L 557 617 L 449 617 L 456 574 Z""",
 ("kids_storm","rain",False):"""M 678 596 L 707 501 L 769 449 L 777 406 L 828 404 L 961 459 L 1067 395 L 1106 462
 L 1085 463 Q 1054 440 1021 484 Q 940 490 980 547 L 1016 570 L 1019 607 L 854 612
 L 862 563 Q 797 502 775 605 L 692 619 Z M 1059 552 L 1134 500 L 1164 528 L 1183 608 L 1094 619 L 1090 568 Z""",
 ("kids_storm","uniform",True):"""M 145 1247 L 173 1118 Q 178 1077 271 1042 L 339 1068 L 400 1040 L 460 1069
 L 495 1136 L 501 1249 L 163 1254 Z M 194 1168 Q 216 1105 262 1156 Z M 371 1147 L 379 1183 L 414 1167 Q 397 1140 371 1147 Z""",
 ("kids_storm","uniform",False):"""M 767 1247 L 794 1102 L 811 1076 L 876 1048 L 946 1068 L 1007 1042 L 1088 1071
 L 1124 1169 L 1108 1248 Z M 827 1167 Q 842 1108 888 1159 Z M 976 1151 L 996 1185 L 1024 1169 L 1014 1154 Z""",
 ("kids_rock","biker",True):"""M 118 602 Q 165 457 270 456 L 268 468 Q 244 472 230 520 L 250 551
 L 242 575 L 259 583 L 298 505 L 320 494 L 345 455 L 381 443 L 448 479 L 455 454
 L 480 471 L 512 446 L 553 511 L 555 610 L 118 620 Z""",
 ("kids_rock","biker",False):"""M 719 610 Q 746 492 859 457 L 843 474 L 824 521 L 839 543 L 823 587 L 849 599
 L 883 524 L 914 487 L 932 464 L 971 454 L 1051 492 L 1060 465 L 1085 501 L 1126 470 L 1171 541
 L 1151 616 L 721 618 Z""",
 ("kids_rock","royal",True):"""M 41 1238 L 109 1124 Q 112 1023 229 1028 L 330 1052 L 468 1024
 Q 542 1038 539 1116 L 615 1211 L 601 1253 L 413 1254 L 435 1219 L 413 1153
 L 367 1140 L 279 1144 L 248 1204 L 272 1248 L 42 1248 Z""",
 ("kids_rock","royal",False):(608,0),
})


STORY_CLOTH.update({
 ("kids_rain","kimono",True):"""M 59 603 L 121 508 L 163 454 L 185 420 L 225 402 L 243 480 L 268 388
 L 335 397 Q 317 451 350 481 L 388 503 L 357 595 L 389 604 L 399 564 L 425 581
 L 409 511 L 467 491 L 555 604 L 488 615 L 52 615 Z""",
 ("kids_rain","kimono",False):"""M 697 603 L 803 479 L 861 406 L 878 482 L 906 388 L 969 397
 Q 956 459 990 490 L 1020 504 L 997 595 L 1022 601 L 1038 565 L 1071 578 L 1053 507
 L 1125 493 L 1199 590 L 1182 613 L 703 612 Z""",
 ("kids_rain","rain",True):"""M 56 1226 L 109 1151 L 118 1099 L 178 1054 L 166 1029 L 242 1033 L 263 1055 L 273 1023
 L 350 1022 L 327 1094 L 333 1118 L 305 1144 L 322 1166 L 301 1207 L 307 1246 L 75 1248 Z
 M 404 1239 L 416 1197 L 392 1165 L 459 1147 L 491 1101 L 531 1148 L 540 1242 Z""",
 ("kids_rain","rain",False):"""M 708 1235 L 762 1151 L 745 1120 L 784 1069 L 817 1030 L 879 1035 L 895 1056 L 905 1026
 L 991 1028 L 963 1071 L 972 1113 Q 934 1138 958 1166 L 938 1242 L 721 1245 Z
 M 1041 1244 L 1051 1196 L 1028 1160 L 1102 1143 L 1128 1103 L 1175 1151 L 1182 1243 Z""",
 ("kids_snow","coat",True):"""M 92 591 L 124 493 L 167 467 L 148 442 Q 128 399 221 372 L 244 366 Q 313 415 412 366
 L 479 375 L 506 411 L 508 471 L 547 540 L 516 615 L 96 617 Z M 259 486 L 267 457 Q 310 441 367 460
 L 374 486 Q 419 529 379 566 L 359 557 Q 310 580 261 555 L 223 561 Q 218 480 259 486 Z""",
 ("kids_snow","coat",False):"""M 724 603 L 750 503 L 779 464 L 773 423 L 803 390 L 854 366
 Q 946 413 1045 361 L 1098 361 L 1145 420 L 1157 484 L 1185 581 L 1173 613 L 745 614 Z
 M 897 482 L 907 459 Q 961 439 1006 459 L 1012 486 L 1040 495 L 1041 548 L 1027 566
 L 998 556 L 984 572 L 928 572 L 915 554 Q 857 590 876 501 Z""",
 ("kids_snow","uniform",True):"""M 133 1224 L 195 1065 L 217 1024 L 291 1014 L 344 1030 L 386 1008
 L 462 1037 L 541 1184 L 538 1243 L 456 1246 L 429 1227 L 452 1212 L 458 1172 L 433 1148 L 424 1081
 L 314 1094 L 312 1148 L 296 1167 L 299 1215 L 321 1210 L 307 1250 L 190 1251 Z""",
 ("kids_snow","uniform",False):(632,0),
})


STORY_CLOTH.update({
 ("kids_music","astro",True):"""M 89 569 L 126 474 L 155 430 L 198 395 L 272 415 L 280 392
 Q 366 423 435 374 L 484 409 L 558 516 L 543 602 L 378 604 Q 429 565 382 533 L 359 532
 Q 414 485 351 482 Q 252 418 234 514 Q 168 560 227 566 L 215 606 L 101 606 Z""",
 ("kids_music","astro",False):(624,0),
 ("kids_music","biker",True):"""M 81 1182 L 119 1072 L 154 1065 L 165 1027 L 201 1027 L 237 1047
 L 283 1021 L 334 1035 L 387 1013 L 455 1029 L 548 1113 L 556 1211 L 512 1247
 L 387 1246 Q 416 1165 356 1172 L 351 1155 L 254 1158 L 238 1207 L 212 1216 L 204 1243 L 113 1242 Z""",
 ("kids_music","biker",False):(632,2),
})


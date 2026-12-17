"""The atlas is immutable. Geometry is in sheet pixels (bounds and the two iris centres).
Clothes, effects and expression anchors use the same cutout on both platforms.
"""
from dataclasses import dataclass
from pathlib import Path
from math import hypot
from functools import lru_cache
from PySide6.QtGui import QImage,QPainter
from PySide6.QtCore import QRect

ROOT=Path(__file__).resolve().with_name("atelier")

@dataclass(frozen=True)
class Sprite:
    sheet:str
    rect:tuple
    eyes:tuple
    @property
    def width(self):return self.rect[2]-self.rect[0]
    @property
    def height(self):return self.rect[3]-self.rect[1]
    @property
    def junior(self):return self.sheet.startswith(("sprout_","kids_"))
    @property
    def gap(self):
        x,y,u,v=self.eyes
        return hypot(u-x,v-y)
    @property
    def origin(self):
        return 120-self.width*self.unit*.5,190-self.height*self.unit
    @property
    def unit(self):return min(218/self.width,181/self.height)
    def stage(self,x,y):
        a,b=self.origin
        return a+(x-self.rect[0])*self.unit,b+(y-self.rect[1])*self.unit

REGISTRY={}
def ensemble(mode,sheet,key,cat,bun):
    for animal,slot in ((True,cat),(False,bun)):
        REGISTRY[mode,key,animal]=Sprite(sheet,*slot)

CAT_EYES=(600,524,770,453)
BUN_EYES=(603,496,782,422)
REGISTRY["lace","jirai",True]=Sprite("pearl_cat",(184,0,1349,1166),CAT_EYES)
REGISTRY["lace","jirai",False]=Sprite("crystal_bun",(101,0,1317,1166),BUN_EYES)
ALTERNATES={
    (True,"frost"):Sprite("frost_cat",(184,0,1349,1166),CAT_EYES),
    (True,"accent"):Sprite("accent_cat",(197,0,1349,1166),CAT_EYES),
    (True,"lavender"):Sprite("lilac_cat",(197,0,1349,1166),CAT_EYES),
    (True,"silver"):Sprite("cool_cat",(197,0,1349,1166),CAT_EYES),
    (False,"violet"):Sprite("cool_bun",(101,0,1317,1166),BUN_EYES),
}

def illustration(cat,look):
    if look.mode=="lace" and look.style=="jirai" and look.hair!="signature":
        return ALTERNATES[cat,look.hair]
    if look.mode=="lace" and look.hair=="signature" and (look.style,cat) in JEWELS:
        return JEWELS[look.style,cat]
    return REGISTRY[look.mode,look.style,cat]

JEWELS={}
REGISTRY["story","jirai",True]=Sprite("sprout_cat",(0,0,1278,1230),(493,658,764,593))
REGISTRY["story","jirai",False]=Sprite("sprout_bun",(0,0,1278,1230),(494,658,767,593))
REGISTRY["paint","hood",True]=Sprite("cat_hood",(0,0,1349,1166),(601,524,770,453))
REGISTRY["paint","knit",False]=Sprite("bun_knit",(105,0,1280,1166),(600,508,777,432))

ensemble("paint","magic","mage",((0,0,660,625),(280,284,373,245)),((661,0,1254,625),(922,272,1010,237)))
ensemble("paint","magic","royal",((9,625,659,1254),(281,912,374,873)),((660,625,1254,1254),(921,897,1011,862)))
ensemble("paint","spring","kimono",((32,0,634,624),(280,266,368,229)),((657,0,1234,624),(915,263,1006,220)))
ensemble("paint","spring","rain",((78,626,634,1250),(280,893,368,858)),((657,626,1234,1250),(915,890,1006,849)))
ensemble("paint","cafe","sailor",((28,0,641,629),(263,290,357,251)),((649,0,1254,628),(925,277,1019,236)))
ensemble("paint","cafe","maid",((60,629,641,1254),(263,917,357,878)),((649,628,1254,1254),(925,902,1019,860)))
ensemble("paint","winter","coat",((48,0,633,622),(257,274,350,235)),((640,0,1238,623),(903,266,996,228)))
ensemble("paint","winter","uniform",((48,623,633,1254),(257,901,350,862)),((640,624,1235,1254),(903,893,996,855)))
@lru_cache(maxsize=3)
def sheet(name):
    image=QImage(str(ROOT/(name+".png")))
    if image.isNull():
        raise ValueError("Missing illustration: "+name)
    return image

@lru_cache(maxsize=6)
def original(sprite):
    x,y,x2,y2=sprite.rect
    image=sheet(sprite.sheet).copy(QRect(x,y,x2-x,y2-y)).convertToFormat(QImage.Format.Format_RGBA8888)
    # Avoid a barely transparent centre and invisible mouse targets in the
    # clear margin. Keep soft alpha along the hair, ribbons and lace.
    raw=image.bits()
    raw[3::4]=bytes(raw[3::4]).translate(ALPHA)
    if (sprite.sheet,y) in SILVER and x<100:
        # The two companions' tech outfits share glowing details. Use neutral
        # silver for Codex's LEDs and stones without changing the violet eyes.
        mono=image.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(image.format())
        mono.bits()[3::4]=raw[3::4]
        with QPainter(image) as p:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            for left,top,right,bottom in SILVER[sprite.sheet,y]:
                zone=QRect(left-x,top-y,right-left,bottom-top)
                p.drawImage(zone,mono,zone)
    return image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)

ALPHA=bytes(0 if a<10 else 255 if a>242 else a for a in range(256))
SILVER={("orbit",0):[(396,69,529,339),(381,254,424,314),(110,431,589,536)],
        ("orbit",623):[(313,990,409,1083)],
        ("frost",0):[(318,389,371,466)],("frost",627):[(325,995,398,1095)]}

ensemble("lace","study","hood",((0,0,627,627),(249,271,347,235)),((627,0,1254,627),(917,261,1011,225)))
ensemble("lace","study","knit",((10,627,627,1254),(249,899,347,863)),((634,627,1254,1254),(917,889,1011,853)))
ensemble("lace","sugar","sailor",((30,0,627,627),(254,260,348,226)),((629,0,1250,627),(894,248,982,214)))
ensemble("lace","sugar","maid",((10,627,627,1254),(254,878,348,842)),((629,627,1254,1254),(894,868,982,832)))

ensemble("lace","moon","mage",((0,0,631,627),(270,279,362,241)),((632,0,1254,627),(902,266,987,233)))
ensemble("lace","moon","royal",((0,627,631,1254),(275,902,364,865)),((632,627,1254,1254),(909,890,999,858)))

ensemble("lace","petals2","kimono",((0,0,630,627),(272,253,356,218)),((640,0,1254,627),(904,240,993,205)))
ensemble("lace","petals2","rain",((0,627,630,1254),(272,875,356,840)),((640,627,1254,1254),(904,863,993,830)))

ensemble("lace","frost","coat",((5,0,640,627),(250,267,342,230)),((640,0,1254,627),(918,255,1007,221)))
ensemble("lace","frost","uniform",((5,627,640,1254),(250,896,342,858)),((640,627,1254,1254),(918,884,1007,849)))
ensemble("lace","orbit","astro",((18,0,633,623),(263,264,349,229)),((634,0,1254,623),(901,253,991,218)))
ensemble("lace","orbit","biker",((18,623,633,1254),(263,891,349,856)),((634,623,1254,1254),(901,880,991,845)))

# The two collections use the same layout so the same garment seams and
# expression anchors also work when switching between the new and old colours.
for (mode,key,cat),base in REGISTRY.items():
    if mode=="lace" and key!="jirai":
        x,y,u,v=base.rect
        if base.sheet=="sugar" and cat:u=630
        if base.sheet=="study" and cat:u=628
        if base.sheet=="petals2":
            if key=="kimono":v=624
            else:y=624
        if base.sheet=="orbit":
            if key=="astro":v=626
            else:y=626
        JEWELS[key,cat]=Sprite("gem_"+base.sheet,(x,y,u,v),base.eyes)

# Young companions. Each pair shares a sheet, with independent pupils and
# margins to avoid clipping ears or including the neighbouring character.
ensemble("story","kids_study","hood",((0,0,627,627),(251,316,383,285)),((627,0,1254,627),(885,316,1016,285)))
ensemble("story","kids_study","knit",((0,627,627,1254),(251,943,383,912)),((627,627,1254,1254),(885,943,1016,912)))
ensemble("story","kids_sugar","sailor",((0,0,627,625),(253,307,383,277)),((627,0,1254,625),(875,308,1003,278)))
ensemble("story","kids_sugar","maid",((0,625,627,1254),(253,935,383,904)),((627,625,1254,1254),(875,935,1003,904)))

ensemble("story","kids_magic","mage",((0,0,627,627),(262,339,390,307)),((627,0,1254,627),(864,338,993,308)))
ensemble("story","kids_magic","royal",((0,627,627,1254),(264,962,391,930)),((627,627,1254,1254),(866,960,995,928)))

ensemble("fierce","kids_imp","jirai",((0,0,627,627),(270,351,412,321)),((627,0,1254,627),(878,355,1020,326)))
ensemble("fierce","kids_imp","hood",((0,627,622,1254),(265,953,411,942)),((622,627,1254,1254),(871,953,1016,944)))
ensemble("fierce","kids_storm","rain",((0,0,627,627),(268,328,412,317)),((627,0,1254,627),(868,328,1012,319)))
ensemble("fierce","kids_storm","uniform",((0,627,620,1254),(264,957,410,951)),((620,627,1254,1254),(870,957,1015,950)))
ensemble("fierce","kids_rock","biker",((0,0,624,627),(264,342,405,322)),((624,0,1254,627),(868,349,1007,331)))
ensemble("fierce","kids_rock","royal",((0,627,625,1254),(261,947,408,936)),((625,627,1254,1254),(868,945,1011,942)))


ensemble("story","kids_rain","kimono",((0,0,627,627),(248,310,378,280)),((627,0,1254,627),(880,310,1011,280)))
ensemble("story","kids_rain","rain",((0,627,627,1254),(248,942,378,912)),((627,627,1254,1254),(880,942,1011,912)))
ensemble("story","kids_snow","coat",((0,0,627,627),(258,306,390,274)),((627,0,1254,627),(877,307,1007,275)))
ensemble("story","kids_snow","uniform",((0,627,627,1254),(258,933,390,902)),((627,627,1254,1254),(877,934,1007,903)))
ensemble("story","kids_music","astro",((0,0,627,627),(255,311,391,277)),((627,0,1254,627),(882,313,1015,280)))
ensemble("story","kids_music","biker",((0,627,627,1254),(255,939,391,905)),((627,627,1254,1254),(882,940,1015,907)))


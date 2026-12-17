"""Outfit data is stored separately for each desktop pet."""
from dataclasses import dataclass,asdict,replace
import json,re

HATS={"terminal":"程式髮夾","star":"雙星髮夾","cap":"貝雷帽","crown":"小皇冠","witch":"魔女帽",
      "bloom":"花朵","ruffle":"蕾絲髮箍","frog":"青蛙帽","sprout":"小嫩芽","moon":"月亮","none":"不戴頭飾"}
SIDES={"bow":"蝴蝶結","phones":"耳機","flower":"小花","none":"無"}
PROPS={"none":"空手","laptop":"小筆電","star":"星星抱枕","heart":"愛心抱枕","book":"故事書","cup":"熱可可"}
AURAS={"shine":"微光","star":"流星","petal":"櫻花","snow":"飄雪","heart":"愛心","none":"關閉"}
HAIR={
    True:{"signature":"霜白 × 紫晶","frost":"黑白灰 × 紫色髮尾","accent":"黑白灰 × 淡紫挑染",
          "lavender":"黑白灰 × 薰衣草髮","silver":"經典銀白"},
    False:{"signature":"霜白 × 冰藍","violet":"經典紫羅蘭"},
}

# Short stable keys allow future releases to extend the closet without breaking saved looks.
PRESETS={
 "classic":("經典原版","#333338","#FFFFFF","none","none","none"),
 "jirai":("地雷系","#FFF2F6","#261E29","ruffle","bow","none"),
 "hood":("夜貓帽衫","#34343E","#F0EFF7","terminal","bow","laptop"),
 "knit":("星糖毛衣","#A8DAFF","#A280ED","star","bow","star"),
 "sailor":("海風水手服","#F3FBFF","#185BB0","star","none","none"),
 "maid":("草莓圍裙","#DC4C74","#FFF4E4","ruffle","bow","none"),
 "mage":("暮色魔法袍","#54379A","#FFD687","witch","none","book"),
 "uniform":("學院西裝","#43526F","#DAAB70","cap","none","none"),
 "kimono":("櫻花浴衣","#FF9FBB","#9A3567","bloom","flower","none"),
 "coat":("雪日大衣","#9A2E43","#FFECD1","cap","none","cup"),
 "rain":("池塘雨衣","#FBC340","#59BE8C","frog","none","none"),
 "astro":("星際飛行服","#E6E9FF","#725AF0","moon","phones","none"),
 "royal":("玫瑰禮服","#A43F92","#FFD471","crown","bow","heart"),
 "biker":("午夜皮衣","#272336","#EC4A7F","none","phones","none"),
}

# The partners deliberately use distinct base palettes. These are also the
# swatches used to return a changed outfit to its original material colours.
PALETTE={
 "jirai":("#F2F2F2","#7045CF","heart"), "hood":("#2A2A2A","#442985","shine"),
 "knit":("#CCCCCC","#9C88E9","star"), "sailor":("#333333","#463997","shine"),
 "maid":("#282828","#493181","heart"), "mage":("#404040","#6535AB","star"),
 "uniform":("#3E3E3E","#503795","shine"), "kimono":("#E4E4E4","#7D63DC","petal"),
 "coat":("#EAEAEA","#9881DF","snow"), "rain":("#636363","#7250D1","shine"),
 "astro":("#EEEEEE","#9C82EC","star"), "royal":("#222222","#4B2A90","heart"),
 "biker":("#282828","#35235E","shine"),
}
ICE_FABRIC={
 "jirai":"#E6F1FF","hood":"#183F77","knit":"#BDE4FF","sailor":"#153C80",
 "maid":"#153D74","mage":"#345F99","uniform":"#2D568A","kimono":"#B9DDFF",
 "coat":"#D5ECFF","rain":"#5797D5","astro":"#DDF1FF","royal":"#194078","biker":"#12274A",
}
AMETHYST_FABRIC={
 "jirai":"#F4F4F4","hood":"#392074","knit":"#F0F0F0","sailor":"#F4F4F4",
 "maid":"#533488","mage":"#5234A7","uniform":"#351B72","kimono":"#AA90F0",
 "coat":"#DBD0FC","rain":"#7C5CCE","astro":"#E5DDFF","royal":"#4F2E9F","biker":"#2C1A61",
}
MODES={"story":"幼年版","fierce":"兇兇版","lace":"地雷系","paint":"日常","chibi":"Q 版"}
FIERCE_FABRIC={
 "jirai":("#3D2369","#143E77"),"hood":("#704495","#578CCC"),
 "rain":("#6D38A5","#599DDE"),"uniform":("#423260","#243F68"),
 "biker":("#3D246C","#16478C"),"royal":("#EEEEF3","#E2ECFA"),
}
FIERCE_NAMES={"jirai":"腹黑小魔王","hood":"炸毛出爪","rain":"氣噗噗雷雲",
              "uniform":"風紀委員","biker":"叛逆主唱","royal":"冰霜霸主"}
STORY_NAMES={"jirai":"心鎖蝴蝶結","hood":"小小工程師","knit":"抱抱毛衣","sailor":"小水手",
    "maid":"甜點學徒","mage":"星月魔法師","uniform":"書包小隊","kimono":"夏祭浴衣",
    "coat":"雪花外套","rain":"青蛙雨衣","astro":"星球探險家","royal":"小王冠","biker":"節拍耳機"}
LACE_NAMES={"jirai":"心鎖蝴蝶結","hood":"深夜連帽衫","knit":"雲朵毛衣","sailor":"暗夜水手服",
    "maid":"蕾絲女僕","mage":"月蝕魔女","uniform":"哥德學院","kimono":"夜櫻浴衣",
    "coat":"初雪外套","rain":"雨夜披風","astro":"霓虹太空服","royal":"荊棘禮服","biker":"鉚釘皮衣"}
def catalog(cat,mode):
    if mode=="fierce":return list(FIERCE_NAMES)
    if mode=="paint":
        return ["hood" if cat else "knit","mage","royal","sailor","maid","uniform","kimono","coat","rain"]
    return [k for k in PRESETS if k not in ("classic","jirai")]

@dataclass(frozen=True)
class Look:
    style:str
    main:str
    trim:str
    hat:str
    sides:str
    prop:str
    mode:str="chibi"
    aura:str="shine"
    hair:str="signature"

    @classmethod
    def preset(cls,key,mode="lace"):
        v=cls(key,*PRESETS[key][1:])
        if key!="classic":
            main,_,aura=PALETTE[key]
            trim=("#29292D" if int(main[1:3],16)>140 else "#F3F3F3") if mode=="chibi" else "#B9A4FF"
            return replace(v,mode=mode,main=main,trim=trim,aura=aura)
        return v

    @classmethod
    def default(cls,cat,mode="story",hair="signature"):
        return cls.outfit(("hood" if cat else "knit") if mode=="paint" else "jirai",cat,mode,hair)

    @classmethod
    def outfit(cls,key,cat,mode="story",hair="signature"):
        if mode=="fierce" and key not in FIERCE_NAMES and key!="classic":key="jirai"
        if mode=="paint" and key not in catalog(cat,mode) and key!="classic":
            key="hood" if cat else "knit"
        v=cls.preset(key,mode)
        if key=="classic":return v
        if hair not in HAIR[cat]:hair="signature"
        if mode=="fierce" and hair=="signature":
            return replace(v,main=FIERCE_FABRIC[key][0 if cat else 1],trim="#C5AFFF" if cat else "#95DCFF")
        if mode=="story" and hair=="signature" and key in ("coat","royal","sailor","knit"):
            return replace(v,main="#F0F0F0" if cat else "#E1EDFD",trim="#C5AFFF" if cat else "#95DCFF")
        if cat and hair=="signature":
            main=AMETHYST_FABRIC[key]
            trim=("#301762" if int(main[1:3],16)>120 else "#F0EAFF") if mode=="chibi" else "#C5AFFF"
            return replace(v,main=main,trim=trim)
        if cat:
            if hair=="silver":
                v=replace(v,trim="#343434" if mode=="chibi" and int(v.main[1:3],16)>140 else "#F3F3F3")
            return replace(v,hair=hair)
        if hair=="violet":
            main=PALETTE[key][1]
            trim=("#211C38" if int(main[1:3],16)>120 else "#E8E4FF") if mode=="chibi" else "#C5B0FF"
        else:
            main=ICE_FABRIC[key]
            trim=("#102D60" if int(main[1:3],16)>120 else "#E2F5FF") if mode=="chibi" else "#95DCFF"
        return replace(v,main=main,trim=trim,hair=hair)

    def with_hair(self,cat,hair):
        # Keep any custom dyes. Only switch colours that still match the preset.
        old=Look.outfit(self.style,cat,self.mode,self.hair)
        new=Look.outfit(self.style,cat,self.mode,hair)
        return replace(self,hair=new.hair,
            main=new.main if self.main.upper()==old.main else self.main,
            trim=new.trim if self.trim.upper()==old.trim else self.trim)

    def changed(self,**settings):
        return replace(self,**settings)

    def dump(self):
        return json.dumps(asdict(self),separators=(',',':'))

    @classmethod
    def load(cls,s,cat):
        try:
            data=json.loads(s)
            if isinstance(data,dict) and "hair" not in data and data.get("style")!="classic":
                data["hair"]="silver" if cat else "violet"
            v=cls(**data)
            if (v.style in PRESETS and v.hat in HATS and v.sides in SIDES and v.prop in PROPS and
                v.mode in MODES and v.aura in AURAS and v.hair in HAIR[cat] and
                (v.mode not in ("paint","fierce") or v.style in catalog(cat,v.mode)) and
                all(re.fullmatch(r"#[0-9A-Fa-f]{6}",c) for c in (v.main,v.trim))):
                return v
        except (TypeError,ValueError,KeyError):
            pass
        return cls.default(cat)



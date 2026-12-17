import json, os, sys, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt,QPoint,QSettings
from PySide6.QtWidgets import QApplication
from main import Host,LEFT,RIGHT,SCALES,Balloon,screen_for,magnification
from quota import *

class Usage(unittest.TestCase):
    def test_codex(self):
        data={"primary":{"windowDurationMins":300,"usedPercent":23},
              "secondary":{"usedPercent":79,"windowDurationMins":10080,"resetsAt":1797895279}}
        rows=codex_rows({"rateLimitsByLimitId":{"codex":data},"rateLimits":{"primary":{"usedPercent":0}}})
        self.assertEqual([(r.window,r.value) for r in rows],[("5 小時","77%"),("每週","21%")])
        self.assertEqual(pick(rows).percent,21)
        self.assertEqual(pick(rows,rows[0].key).percent,77)
        self.assertIsNone(pick(rows,"no longer offered"))
        self.assertEqual(codex_rows({"rateLimits":{"primary":None}}),[])
        self.assertEqual(codex_rows({"rateLimits":{"primary":{"usedPercent":100}}})[0].value,"0%")
    def test_agy(self):
        data={"status":"SUCCESS","response":"Gemini Models\t Weekly Limit Remaining\t 42%\t 2026-12-14T03:51:08Z\n Gemini Models\t Five Hour Limit Remaining\t 92%\t 2026-12-09T07:45:43Z\n Claude and GPT models\t Weekly Limit Remaining\t 20%\t 2026-12-11T08:29:56Z\n Claude and GPT models\t Five Hour Limit Remaining\t 100%\t\n"}
        rows=agy_rows(data)
        self.assertEqual(len(rows),4)
        self.assertEqual(pick(rows).value,"42%")
        self.assertEqual(rows[1].window,"5 小時")
        self.assertEqual(pick(rows,rows[2].key).value,"20%")
        self.assertIsNotNone(rows[0].reset)
        self.assertIsNone(rows[-1].reset)
        self.assertEqual(agy_rows({"response":"Gemini\t Weekly Limit Remaining\t 5\t"}),[])
    @unittest.skipUnless(sys.platform == "win32", "Windows updater console")
    def test_agy_silent_refresh_is_scoped_to_child(self):
        key = "AGY_CLI_DISABLE_AUTO_UPDATE"
        payload = json.dumps({"response": "Gemini\tWeekly Limit Remaining\t42%\t"}).encode()
        reply = subprocess.CompletedProcess([], 0, payload, b"")
        with patch.dict(os.environ, {key: "false"}), patch("quota.subprocess.run", return_value=reply) as run:
            self.assertEqual(read_agy("agy.exe")[0].value, "42%")
            self.assertEqual(run.call_args.args[0], ["agy.exe", "usage", "--json"])
            self.assertEqual(run.call_args.kwargs["env"][key], "true")
            self.assertEqual(run.call_args.kwargs["creationflags"], subprocess.CREATE_NO_WINDOW)
            self.assertEqual(os.environ[key], "false")

    def test_agy_structured(self):
        rows=agy_rows({"command":{"data":{"groups":[{"name":"Gemini","buckets":[
                {"name":"Weekly limit","remaining_fraction":0,"reset_time":"2026-12-11T08:29:56Z"},
                {"id":"gemini-5h","remaining_fraction":.57},{"name":"empty"}]}]}}})
        self.assertEqual([r.value for r in rows],["0%","57%"])
        self.assertEqual(rows[1].window,"5 小時")
    def test_bad_values(self):
        for v in [None,False,-1,123.3,float('nan'),"a"]:
            self.assertIsNone(percent(v))
        self.assertIsNone(stamp("0001-01-01T00:00:00Z"))
        self.assertEqual(Meter("a","b",.6).value,"<1%")
        with patch("quota.find_cli",return_value=None):
            self.assertEqual(query("agy"),([],"缺少 CLI"))
        with patch("quota.find_cli",return_value="agy"),patch("quota.subprocess.run",return_value=subprocess.CompletedProcess([],1,b"",b"Please sign in to view account usage")):
            self.assertEqual(query("agy"),([],"請登入"))

class Growth(unittest.TestCase):
    def test_dizzy_excludes_blink_and_hold(self):
        from art import facial_state,HIT_LENGTH,DIZZY_LENGTH
        for cat in (True,False):
            for t in (0.,1.69,4.66,6.2):
                for hold in (True,False):
                    def state(dt,n=4):
                        return facial_state(t,cat,dt,n,.04,True,False,hold)
                    self.assertEqual(state(HIT_LENGTH-.001),("ouch",False))
                    for dt in (HIT_LENGTH,.63,1.0,DIZZY_LENGTH-.001):
                        self.assertEqual(state(dt),("dizzy",False))
                        self.assertNotEqual(state(dt,2)[0],"dizzy")
                    self.assertNotEqual(state(DIZZY_LENGTH)[0],"dizzy")

    def test_dizzy_replaces_painted_irises(self):
        from art import Ink
        from portrait import expression
        from sprites import REGISTRY,ALTERNATES,JEWELS
        from PySide6.QtGui import QPainter,QImage
        samples=[(cat,sp) for (_,_,cat),sp in REGISTRY.items()]
        samples.extend((cat,sp) for (cat,_),sp in ALTERNATES.items())
        samples.extend((cat,sp) for (_,cat),sp in JEWELS.items())
        for cat,sp in samples:
            with self.subTest(sheet=sp.sheet,eyes=sp.eyes):
                img=QImage(720,588,QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(Qt.GlobalColor.transparent)
                with QPainter(img) as p:
                    p.scale(3.,3.)
                    expression(Ink(p),sp,4.65,cat,"dizzy",(0,0),True,True)
                for x,y in zip(sp.eyes[::2],sp.eyes[1::2]):
                    cx,cy=sp.stage(x,y)
                    gap=sp.gap*sp.unit
                    for dx in (-.12,-.07,0,.07,.12):
                        for dy in (-.055,0,.055):
                            col=img.pixelColor(round(3*(cx+dx*gap)),round(3*(cy+dy*gap)))
                            self.assertEqual(col.alpha(),255)
                    # The centre of the spiral is always ink, even on blink frames.
                    self.assertLess(img.pixelColor(round(cx*3),round(cy*3)).lightness(),142)

    def test_pressure(self):
        b=Balloon()
        levels=[]
        for i in range(10):
            t=10+i*.15
            b.press(t)
            self.assertTrue(b.release(t+.025))
            levels.append(b.advance(t+.14))
        self.assertEqual(levels,sorted(levels))
        self.assertGreater(levels[4],levels[2])
        self.assertEqual(levels[-1],10.)
        self.assertGreater(b.advance(t+.43),0.)
        self.assertEqual(b.advance(t+.68),0.)
        b.press(15.)
        self.assertEqual(b.advance(15.18),0.)
        self.assertGreater(b.advance(15.5),0.)
        self.assertGreater(b.advance(18.),10.)
        self.assertFalse(b.release(18.1))
        self.assertTrue(0<b.advance(18.25)<10)
        self.assertEqual(b.advance(18.4),0.)
    def test_dizzy_zoom_transition(self):
        from PySide6.QtGui import QImage,QPainter
        from art import draw_zoom,face_center
        from looks import Look
        from portrait import macro
        from sprites import illustration
        app=QApplication.instance() or QApplication([])
        for cat in (True,False):
            for mode,key in (("paint","kimono"),("lace","jirai"),("story","jirai"),("fierce","hood")):
                look=Look.outfit(key,cat,mode)
                sp=illustration(cat,look)
                # Hold, low quota, hover and the blink timer all request
                # different faces. Only dizzy may reach either renderer.
                for scale in (13.8,13.,10.,3.,1.):
                    image=QImage(416,350,QImage.Format.Format_ARGB32_Premultiplied)
                    image.fill(Qt.GlobalColor.transparent)
                    phase=4.66 if cat else 4.66-.94
                    with patch("portrait.expression") as expr,QPainter(image) as p:
                        draw_zoom(p,cat,phase,416,350,1.,scale,.03,.84,5,(0.,0.),True,False,True,
                                  (208,175),look)
                        self.assertEqual(expr.call_count,1)
                        args=expr.call_args.args
                        self.assertEqual((args[4],args[6]),("dizzy",False))
                        self.assertEqual(len(args)==9,scale>=416/31)
                # A clipped viewport centred over either iris must also hide
                # the texture. Sample the first (fixed) point of the spiral.
                for x,y in zip(sp.eyes[::2],sp.eyes[1::2]):
                    xx,yy=sp.stage(x,y)
                    pivot=face_center(cat)+2
                    with QPainter(image) as p:
                        macro(p,cat,look,pivot,416,350,208+(120-xx)*16,175+(pivot-yy)*16,
                              16.,4.66,"dizzy",True)
                    self.assertLess(image.pixelColor(208,175).lightness(),140)
    def test_unbounded(self):
        b=Balloon()
        for i in range(10000):
            t=i*.15
            b.press(t)
            b.release(t+.03)
            self.assertAlmostEqual(b.advance(t+.145),i+1)
        self.assertGreater(magnification(b.value),1e6)
        b.press(1500)
        last=b.value
        for elapsed in (1,10,120,3600,86400):
            level=b.advance(1500+elapsed)
            self.assertGreater(level,last)
            last=level
        self.assertGreater(magnification(last),1e9)
        b.release(87900)
        self.assertEqual(b.advance(87900.31),0.)
    def test_deep_zoom_render(self):
        from PySide6.QtGui import QImage,QPainter
        from art import draw_zoom
        app=QApplication.instance() or QApplication([])
        for cat in (True,False):
            for n in (20,40,100,1000,10000,388800):
                size=.3*magnification(n)
                im=QImage(720,430,QImage.Format.Format_ARGB32_Premultiplied)
                im.fill(Qt.GlobalColor.transparent)
                with QPainter(im) as p:
                    draw_zoom(p,cat,4,720,430,.3,size,.45,.05,n,(0,0),False,False,True)
                self.assertEqual(im.pixelColor(360,215).alpha(),255)
    def test_zoom_has_no_scale_label(self):
        from PySide6.QtGui import QImage,QPainter
        from art import Ink,draw_zoom
        app=QApplication.instance() or QApplication([])
        for n in (8,50,5000):
            im=QImage(360,230,QImage.Format.Format_ARGB32_Premultiplied)
            with patch.object(Ink,"text") as text, QPainter(im) as painter:
                draw_zoom(painter,True,2,360,230,.3,.3*magnification(n),.5,2,0,(0,0),False,False,True)
                text.assert_not_called()

class Pals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.tmp=tempfile.TemporaryDirectory()
        cls.settings=QSettings(str(Path(cls.tmp.name)/"test.ini"),QSettings.Format.IniFormat)
        cls.host=Host(cls.app,cls.settings,False)
        QTest.qWait(80)
    @classmethod
    def tearDownClass(cls):
        for p in cls.host.pets.values():p.hide()
        cls.settings.sync();cls.tmp.cleanup()
    def test_login_switch(self):
        from startup import LoginItem
        from PySide6.QtWidgets import QMenu
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            target=root/"Quota Pals.app";target.mkdir()
            items=[LoginItem(root/"LaunchAgents"/"app.quotapals.desktop.plist",target)]
            if sys.platform=="win32":
                items.append(LoginItem(root/"啟動"/"Quota Pals.lnk",Path(sys.executable).resolve()))
            for item in items:
                with self.subTest(target=item.target),patch.object(self.host,"login_item",item):
                    self.assertFalse(item.enabled())
                    actions=[]
                    menus=[QMenu(),QMenu()]
                    for menu in menus:
                        self.host.add_login_item(menu)
                        actions.append(menu.actions()[0])
                    self.assertFalse(actions[0].isChecked())
                    actions[0].trigger()
                    self.assertTrue(item.enabled())
                    before=item.entry.read_bytes()
                    item.set_enabled(True)
                    self.assertEqual(before,item.entry.read_bytes())
                    menus[1].aboutToShow.emit()
                    self.assertTrue(actions[1].isChecked())
                    actions[1].trigger()
                    self.assertFalse(item.entry.exists())
                    self.assertTrue(item.target.exists())
                    item.entry.write_bytes(b"untouched")
                    with self.assertRaises(OSError):item.set_enabled(True)
                    item.set_enabled(False)
                    self.assertEqual(item.entry.read_bytes(),b"untouched")
    def test_input(self):
        for p in self.host.pets.values():
            p.last=-100.;p.combo=0
            pos=p.rect().center()
            QTest.mouseClick(p,LEFT,pos=pos)
            QTest.mouseDClick(p,LEFT,pos=pos)
            QTest.mouseRelease(p,LEFT,pos=pos)
            QTest.mouseClick(p,LEFT,pos=pos)
            self.assertEqual(p.combo,3)
            start=p.pos()
            QTest.mousePress(p,LEFT,pos=pos)
            QTest.mouseMove(p,pos-QPoint(55,65),delay=20)
            QTest.mouseRelease(p,LEFT,pos=pos)
            self.assertNotEqual(p.pos(),start)
            self.assertEqual(p.combo,3)
            self.assertEqual(p.pos(),self.settings.value(p.name+"/pos"))
            QTest.mouseClick(p,LEFT,pos=QPoint(pos.x(),int(210*p.scale)))
            self.assertTrue(p.info.isVisible())
            self.assertEqual(p.combo,3)
            p.dismiss()
            QTest.mouseClick(p,RIGHT,pos=pos)
            self.assertTrue(self.host.popup_menu.isVisible())
            self.host.popup_menu.close()
    def test_inflate_taps(self):
        self.host.set_scale(.3)
        p=self.host.pets["codex"]
        p.last=-100
        p.move(470,350);p.save_pos()
        base=p.geometry()
        center=base.center()
        widths=[]
        for i in range(5):
            QTest.mouseClick(p,LEFT,pos=p.mapFromGlobal(center))
            QTest.qWait(130)
            widths.append(p.width())
        self.assertEqual(p.combo,5)
        self.assertGreater(widths[0],base.width())
        self.assertEqual(widths,sorted(set(widths)))
        self.assertGreater(p.width(),base.width()*2)
        QTest.qWait(575)
        self.assertEqual(p.geometry(),base)
        self.assertEqual(self.settings.value(p.name+"/pos"),base.topLeft())
        self.host.set_scale(.85);self.host.reset()
    def test_long_hold(self):
        self.host.set_scale(.3)
        p=self.host.pets["agy"]
        p.move(0,0);p.save_pos()
        base=p.geometry();prev=p.combo
        center=base.center()
        QTest.mousePress(p,LEFT,pos=p.mapFromGlobal(center))
        QTest.qWait(560)
        halfway=p.width()
        QTest.qWait(420)
        self.assertGreater(halfway,base.width())
        self.assertGreater(p.width(),halfway)
        self.assertTrue(screen_for(center).contains(p.geometry()))
        QTest.mouseRelease(p,LEFT,pos=p.mapFromGlobal(center))
        QTest.qWait(340)
        self.assertEqual(p.geometry(),base)
        self.assertEqual(p.combo,prev)
        self.host.set_scale(.85);self.host.reset()
    def test_fixed_center(self):
        for s in (.3,.85,1.5):
            self.host.set_scale(s)
            for p in self.host.pets.values():
                area=screen_for(p.geometry().center())
                for x in (area.x(),area.center().x()-p.width()//2,area.right()+1-p.width()):
                    for y in (area.y(),area.center().y()-p.height()//2,area.bottom()+1-p.height()):
                        p.move(x,y)
                        base=p.geometry()
                        def anchor():
                            u,v=p.local_center()
                            return p.x()+u,p.y()+v
                        original=anchor()
                        for n in (1,5,30,200000,9,2,0):
                            p.set_pressure(n)
                            for expected,result in zip(original,anchor()):
                                self.assertAlmostEqual(expected,result)
                            self.assertTrue(area.contains(p.geometry()))
                            if n==200000:self.assertEqual(p.geometry(),area)
                            if p.badge_top()[1]>p.height():
                                self.assertFalse(p.on_badge(QPoint(p.width()//2,p.height()-2)))
                        self.assertEqual(p.geometry(),base)
        self.host.set_scale(.85);self.host.reset()
    def test_puff_drag(self):
        self.host.set_scale(.4)
        p=self.host.pets["agy"]
        p.move(235,290);p.save_pos()
        base=p.geometry();prev=p.combo
        QTest.mousePress(p,LEFT,pos=p.rect().center())
        QTest.qWait(510)
        self.assertGreater(p.width(),base.width())
        delta=QPoint(90,-30)
        target=base.center()+delta
        QTest.mouseMove(p,p.mapFromGlobal(target),delay=20)
        self.assertTrue(p.drag)
        QTest.mouseRelease(p,LEFT,pos=p.mapFromGlobal(target))
        QTest.qWait(360)
        self.assertEqual(p.combo,prev)
        self.assertEqual(p.geometry(),base.translated(delta))
        self.assertEqual(self.settings.value(p.name+"/pos"),p.pos())
        self.host.set_scale(.85);self.host.reset()
    def test_fresh(self):
        p=self.host.pets["agy"]
        p.received([Meter("Gemini","5 小時",42),Meter("Gemini","每週",12)],"")
        self.assertEqual(p.selected.percent,12)
        p.choose(p.rows[0].key)
        self.assertEqual(p.selected.percent,42)
        p.received([],"連線逾時")
        self.assertTrue(p.stale)
        p.received([],"請登入")
        self.assertIsNone(p.selected)
        p.received([Meter("Gemini","每週",0)],"")
        self.assertEqual(p.error,"請重選")
        p.choose("")
        self.assertEqual(p.selected.value,"0%")
    def test_drag_stacking(self):
        a,b=self.host.pets.values()
        self.host.set_scale(.5)
        for top,other in [(a,b),(b,a)]:
            top.move(160,170);other.move(245,170);other.raise_()
            QTest.qWait(30)
            pos=top.rect().center()
            QTest.mousePress(top,LEFT,pos=pos)
            QTest.mouseMove(top,pos+QPoint(46,0),delay=20)
            QTest.qWait(40)
            try:
                self.assertTrue(top.drag)
                overlap=top.geometry().intersected(other.geometry())
                self.assertGreater(overlap.width(),top.width()*.5)
                if WIN and self.app.platformName()=="windows":
                    import ctypes
                    # GW_HWNDPREV follows the actual Win32 stacking order.
                    prev=ctypes.windll.user32.GetWindow
                    prev.argtypes=[ctypes.c_void_p,ctypes.c_uint]
                    prev.restype=ctypes.c_void_p
                    h=int(other.winId())
                    while h and h!=int(top.winId()):
                        h=prev(h,3)
                    self.assertEqual(h,int(top.winId()))
            finally:
                QTest.mouseRelease(top,LEFT,pos=pos)
        self.host.set_scale(.4)
        self.assertLess(a.pos().x(),400)
        self.assertLess(b.pos().x(),400)
        self.host.set_scale(.85);self.host.reset()
    def test_menu_scales(self):
        pet=self.host.pets["agy"]
        self.host.popup(pet,pet.geometry().center())
        m=self.host.popup_menu
        sub=next(a.menu() for a in m.actions() if a.text()=="兩隻的大小")
        try:
            self.assertEqual([a.text() for a in sub.actions()],[f"{round(f*100)} %" for f in SCALES])
            for action,f in zip(sub.actions(),SCALES):
                action.trigger()
                self.assertTrue(action.isChecked())
                self.assertEqual(self.host.scale,f)
                self.assertTrue(all(p.scale==f for p in self.host.pets.values()))
        finally:
            m.close();self.host.set_scale(.85)
    def test_nicknames_and_dual(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QInputDialog
        path=str(Path(self.tmp.name)/"names.ini")
        cfg=QSettings(path,QSettings.Format.IniFormat)
        cfg.setValue("scale",.3)
        host=Host(self.app,cfg,False)
        c,a=host.pets.values()
        data=[Meter("Gemini","每週",19),Meter("Gemini","5 小時",76),
              Meter("Claude","每週",21),Meter("Claude","5 小時",90)]
        host.receive("agy",data,"")
        self.assertEqual(a.selected.value,"19%")
        self.assertEqual(a.display_rows,[data[0]])
        def answer(name):
            dialog=QApplication.activeModalWidget()
            if isinstance(dialog,QInputDialog):
                if name is None:dialog.reject()
                else:dialog.setTextValue(name);dialog.accept()
        for pet,name in ((c,"墨墨"),(a,"小彩虹"),(a,None)):
            host.popup(pet,pet.geometry().center())
            menu=host.popup_menu
            action=next(i for i in menu.actions() if i.text()=="修改寵物名稱…")
            menu.close()
            QTimer.singleShot(80,lambda n=name:answer(n))
            action.trigger()
        self.assertEqual((c.nickname,a.nickname),("墨墨","小彩虹"))
        host.popup(a,a.geometry().center())
        m=host.popup_menu
        sub=next(i.menu() for i in m.actions() if i.text()=="顯示哪個額度")
        toggle=next(i for i in sub.actions() if i.text()=="同時顯示兩個")
        toggle.trigger();m.close()
        self.assertEqual(a.display_rows,[data[1],data[0]])
        self.assertFalse(c.dual)
        self.assertEqual(a.height(),round(290*.3))
        a.choose(data[2].key)
        self.assertEqual(a.display_rows,[data[3],data[2]])
        self.assertIn("5 小時 90%",host.tray.toolTip())
        for p in host.pets.values():p.hide()
        again=Host(self.app,QSettings(path,QSettings.Format.IniFormat),False)
        c,a=again.pets.values()
        self.assertEqual((c.nickname,a.nickname),("墨墨","小彩虹"))
        again.receive("agy",data,"")
        self.assertEqual(a.display_rows,[data[3],data[2]])
        a.received([data[2]],"")
        self.assertEqual(a.display_rows,[data[2]])
        a.received(data,"")
        a.set_dual(False)
        self.assertEqual(a.display_rows,[data[2]])
        c.set_name("   ")
        self.assertEqual(c.nickname,"小雲")
        for p in again.pets.values():p.hide()
    def test_individual_preferences(self):
        path=str(Path(self.tmp.name)/"split.ini")
        cfg=QSettings(path,QSettings.Format.IniFormat)
        cfg.setValue("scale",.3)
        host=Host(self.app,cfg,False)
        self.assertEqual(host.scale,.3)
        for name,title,other,f in [("codex","小雲的大小","agy",.55),("agy","星芒的大小","codex",1.25)]:
            p=host.pets[name];peer=host.pets[other]
            before=(peer.scale,peer.geometry())
            host.popup(p,p.geometry().center())
            m=host.popup_menu
            sub=next(a.menu() for a in m.actions() if a.text()==title)
            self.assertEqual([a.text() for a in sub.actions() if a.isChecked()],["30 %"])
            sub.actions()[SCALES.index(f)].trigger()
            m.close()
            self.assertIsNone(host.scale)
            self.assertEqual(p.scale,f)
            self.assertEqual((peer.scale,peer.geometry()),before)
            self.assertEqual(p.width(),round(240*f))
        host.reset()
        a,b=host.pets.values()
        self.assertLess(a.geometry().right(),b.geometry().center().x())
        for p in host.pets.values():p.hide()
        again=Host(self.app,QSettings(path,QSettings.Format.IniFormat),False)
        self.assertEqual([p.scale for p in again.pets.values()],[.55,1.25])
        for name,p in again.pets.items():
            self.assertEqual(p.geometry(),host.pets[name].geometry())
            again.popup(p,p.geometry().center())
            m=again.popup_menu
            shared=next(a.menu() for a in m.actions() if a.text()=="兩隻的大小")
            self.assertFalse(any(a.isChecked() for a in shared.actions()))
            m.close()
        again.set_scale(.65)
        self.assertEqual(again.scale,.65)
        for p in again.pets.values():p.hide()
    def test_size(self):
        self.assertEqual([round(f*100) for f in SCALES if f<.7],list(range(30,70,5)))
        for f in SCALES:
            self.host.set_scale(f)
            self.assertEqual(self.settings.value("scale",type=float),f)
            for p in self.host.pets.values():
                self.assertEqual(p.width(),round(240*f))
                im=p.grab().toImage()
                self.assertEqual(im.pixelColor(0,0).alpha(),0)
                self.assertEqual(im.pixelColor(im.width()//2,im.height()//2).alpha(),255)
    def test_wardrobe_roundtrip(self):
        from looks import Look, catalog, MODES
        from wardrobe import Wardrobe
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QColor
        from PySide6.QtWidgets import QColorDialog
        path=str(Path(self.tmp.name)/"looks.ini")
        cfg=QSettings(path,QSettings.Format.IniFormat)
        host=Host(self.app,cfg,False)
        c,a=host.pets.values()
        initial=(c.look,a.look)
        cfg.sync()
        self.assertEqual(initial,(Look.default(True),Look.default(False)))
        self.assertEqual(c.look.style,"jirai")
        self.assertEqual(c.look.mode,"story")
        self.assertNotEqual(c.look.main,a.look.main)
        w=Wardrobe(c);w.show();QTest.qWait(50)
        self.assertTrue(w.signature.isChecked())
        QTest.mouseClick(w.tiles["mage"],LEFT)
        with patch("wardrobe.QInputDialog.getText",return_value=("取消",True)):w.save_as()
        w.reject();w.deleteLater()
        self.assertEqual(initial,(c.look,a.look))
        self.assertFalse(cfg.contains("codex/savedLooks"))
        w=Wardrobe(c);w.show();QTest.qWait(40)
        self.assertEqual(w.saved,{})
        for mode in MODES:
            w.tabs[mode].click()
            self.assertEqual(w.look.mode,mode)
            self.assertEqual(set(k for k,tile in w.tiles.items() if tile.isVisible()),set(catalog(True,mode)))
        w.tabs["lace"].click()
        w.tiles["mage"].click()
        def dye(yes):
            picker=QApplication.activeModalWidget()
            if isinstance(picker,QColorDialog):
                picker.setCurrentColor(QColor("#314159"))
                if yes:picker.accept()
                else:picker.reject()
        saved=w.look
        QTimer.singleShot(80,lambda:dye(False));w.color_dialog("main")
        self.assertEqual(w.look,saved)
        QTimer.singleShot(80,lambda:dye(True));w.color_dialog("main")
        self.assertEqual(w.look.main,"#314159")
        w.fields["aura"].setCurrentIndex(w.fields["aura"].findData("snow"))
        new=w.look
        with patch("wardrobe.QInputDialog.getText",return_value=(" 冬  夜 ",True)):w.save_as()
        self.assertIn("冬 夜",w.saved)
        w.tabs["chibi"].click()
        w.tiles["uniform"].click()
        for k,v in (("hat","moon"),("sides","phones"),("prop","cup")):
            w.fields[k].setCurrentIndex(w.fields[k].findData(v))
            self.assertEqual(getattr(w.look,k),v)
        mixed=w.look
        with patch("wardrobe.QInputDialog.getText",return_value=("凌晨",True)):w.save_as()
        w.tabs["lace"].click()
        self.assertEqual(w.look,new)
        w.classic.click();self.assertEqual(w.look.style,"classic")
        self.assertTrue(all(not btn.isEnabled() for btn in w.colors.values()))
        w.load_saved(w.collection.findData("冬 夜"))
        self.assertEqual(w.look,new);w.apply_btn.click();w.deleteLater()
        self.assertEqual(c.look,new);self.assertEqual(a.look,initial[1])
        self.assertFalse(cfg.contains("agy/look"))
        visited=[]
        def classic():
            win=QApplication.activeModalWidget()
            if isinstance(win,Wardrobe):
                visited.append(win.pet.name)
                win.classic.click();win.apply_btn.click()
        host.popup(a,a.geometry().center())
        menu=host.popup_menu
        action=next(i for i in menu.actions() if i.text()=="衣櫃 · 換裝…")
        menu.close()
        QTimer.singleShot(150,classic);action.trigger()
        self.assertEqual(visited,["agy"])
        self.assertEqual(a.look.style,"classic")
        for pet in (c,a):pet.hide()
        again=Host(self.app,QSettings(path,QSettings.Format.IniFormat),False)
        c,a=again.pets.values()
        self.assertEqual(c.look,new);self.assertEqual(a.look.style,"classic")
        w=Wardrobe(c);self.assertEqual(w.saved,{"冬 夜":new,"凌晨":mixed})
        w.collection.setCurrentIndex(w.collection.findData("凌晨"))
        w.load_saved(w.collection.currentIndex())
        self.assertEqual(w.look,mixed)
        w.remove_btn.click();self.assertEqual(w.saved,{"冬 夜":new})
        w.reject();w.deleteLater()
        restored=Wardrobe(c)
        self.assertIn("凌晨",restored.saved)
        restored.reject();restored.deleteLater()
        for pet in (c,a):pet.hide()

    def test_outfit_values(self):
        from looks import Look,catalog,MODES
        for cat in (True,False):
            for bad in ("[]","",None,"1","null",'{"style":"??"}',Look.default(cat).changed(main="invalid").dump(),
                        Look.default(cat).changed(hat=["moon"]).dump(),Look.default(cat).changed(mode="unknown").dump()):
                self.assertEqual(Look.load(bad,cat),Look.default(cat))
            for mode in MODES:
                for key in catalog(cat,mode):
                    item=Look.outfit(key,cat,mode)
                    self.assertEqual(item,Look.load(item.dump(),cat))
            raw=json.loads(Look.default(cat,"chibi").dump())
            raw.pop("mode");raw.pop("aura")
            self.assertEqual(Look.load(json.dumps(raw),cat).mode,"chibi")
    def test_preserve_palettes(self):
        from looks import Look,HAIR,MODES,catalog
        for cat in (True,False):
            first=Look.default(cat)
            self.assertEqual(first.hair,"signature")
            legacy="silver" if cat else "violet"
            previous=Look.default(cat,hair=legacy)
            data=json.loads(previous.dump())
            data.pop("hair")
            self.assertEqual(Look.load(json.dumps(data),cat),previous)
            self.assertEqual(Look.load(first.changed(hair="wrong").dump(),cat),first)
            for mode in MODES:
                for key in set(catalog(cat,mode)+[Look.default(cat,mode).style]):
                    new=Look.outfit(key,cat,mode)
                    for hair in HAIR[cat]:
                        alt=new.with_hair(cat,hair)
                        self.assertEqual(alt,Look.outfit(key,cat,mode,hair))
                        self.assertEqual(alt,Look.load(alt.dump(),cat))
                        self.assertEqual(alt.with_hair(cat,"signature"),new)
                        custom=new.changed(main="#062439",trim="#553377",aura="snow")
                        self.assertEqual(custom.with_hair(cat,hair),custom.changed(hair=hair))

    def test_wardrobe_palette_switch(self):
        from looks import Look,HAIR
        from wardrobe import Wardrobe
        from portrait import source
        cfg=QSettings(str(Path(self.tmp.name)/"palette.ini"),QSettings.Format.IniFormat)
        h=Host(self.app,cfg,False)
        for pet in h.pets.values():
            pet.hide()
            w=Wardrobe(pet)
            box=w.fields["hair"]
            self.assertEqual(box.count(),len(HAIR[pet.cat]))
            seen=set()
            for i in range(box.count()):
                box.setCurrentIndex(i)
                expected=Look.default(pet.cat,hair=box.currentData())
                self.assertEqual(w.look,expected)
                sp,img=source(pet.cat,w.look)
                self.assertFalse(img.isNull())
                seen.add(hash(bytes(img.constBits())))
                w.tiles["mage"].click()
                self.assertEqual(w.look.hair,expected.hair)
                w.signature.click()
                self.assertEqual(w.look,expected)
            self.assertEqual(len(seen),box.count())
            w.apply_btn.click()
            self.assertEqual(Look.load(cfg.value(pet.name+"/look"),pet.cat),expected)
            w.deleteLater()
        self.assertNotEqual(h.pets["codex"].look.hair,h.pets["agy"].look.hair)

    def test_neutral_blouse(self):
        from looks import Look
        from portrait import source
        sp,img=source(True,Look.default(True,"lace"))
        def average(x,y,w,h):
            pixels=[img.pixelColor(i-sp.rect[0],j-sp.rect[1]).getRgb()[:3]
                    for i in range(x,x+w,4) for j in range(y,y+h,4)]
            return [sum(channel)/len(channel) for channel in zip(*pixels)]
        for box in ((464,932,90,74),(1075,975,110,140),(519,700,126,35),(695,687,41,32)):
            rgb=average(*box)
            self.assertLess(max(rgb)-min(rgb),6)
            self.assertGreater(min(rgb),190)
        r,g,b=average(713,768,37,38)
        self.assertGreater(b-r,33)
        self.assertGreater(r-g,15)
        for box in ((700,550,42,24),(598,1072,120,25)):
            r,g,b=average(*box)
            self.assertGreater(b,g+4)
            self.assertLess(r-b,4)
        rb,gb,bb=average(1066,1006,125,107)
        self.assertLess(max(rb,gb,bb)-min(rb,gb,bb),5)

    def test_wardrobe_render(self):
        from art import draw_zoom
        from PySide6.QtGui import QImage,QPainter
        from looks import Look,catalog,MODES
        from sprites import REGISTRY,ROOT
        from portrait import source
        for cat in (True,False):
            looks=[Look.preset("classic")]
            for mode in MODES:
                items=[Look.outfit(key,cat,mode) for key in catalog(cat,mode)]
                if Look.default(cat,mode) not in items:items.append(Look.default(cat,mode))
                looks+=items
            for look in looks:
                if look.mode!="chibi":
                    sp,im=source(cat,look)
                    self.assertFalse(im.isNull())
                    self.assertEqual((im.width(),im.height()),(sp.width,sp.height))
                    for i in (0,2):
                        self.assertEqual(im.pixelColor(sp.eyes[i]-sp.rect[0],sp.eyes[i+1]-sp.rect[1]).alpha(),255)
                for scale in (1.,25.,1e6):
                    im=QImage(240,194,QImage.Format.Format_ARGB32_Premultiplied)
                    im.fill(Qt.GlobalColor.transparent)
                    with QPainter(im) as p:
                        draw_zoom(p,cat,1.3,240,194,1.,scale,.5,.12 if scale==1 else 30,
                                  4,(.3,.2),False,False,scale>1,(120,107),look)
                    self.assertGreater(im.pixelColor(120,107).alpha(),249,(cat,look,scale))
                    if scale==1:self.assertEqual(im.pixelColor(0,0).alpha(),0)
            look=Look.default(cat,"lace")
            sp,original=source(cat,look)
            _,dyed=source(cat,look.changed(main="#0088CC"))
            self.assertNotEqual(original,dyed)
            # Keep changes out of the eyes, hands and tail, even with a saturated dye.
            checks=[(605,524),(700,546),(565,606),(669,1090),(1216,611)] if cat else [(604,496),(738,535),(927,995),(907,835),(255,802)]
            for x,y in checks:
                u,v=x-sp.rect[0],y-sp.rect[1]
                self.assertEqual(original.pixel(u,v),dyed.pixel(u,v))

    def test_junior_palette_and_dyes(self):
        from looks import Look,HAIR
        from sprites import REGISTRY,original
        from portrait import source
        for (mode,key,cat),sp in REGISTRY.items():
            if mode not in ("story","fierce"):continue
            with self.subTest(mode=mode,key=key,cat=cat):
                look=Look.outfit(key,cat,mode)
                self.assertTrue(sp.junior)
                _,base=source(cat,look)
                _,dyed=source(cat,look.changed(main="#228655"))
                self.assertNotEqual(base,dyed)
                pts=[(x-sp.rect[0],y-sp.rect[1]) for x,y in zip(sp.eyes[::2],sp.eyes[1::2])]
                if key=="jirai" and mode=="story":
                    pts.extend([(466,805),(659,710)])
                    pts.extend([(636,1153),(1184,780)] if cat else [(801,1086),(860,959)])
                for x,y in pts:
                    self.assertEqual(base.pixel(x,y),dyed.pixel(x,y))
                # None of the hair themes may switch back to a different model.
                for color in HAIR[cat]:
                    alternative,img=source(cat,look.with_hair(cat,color))
                    self.assertEqual(sp,alternative)
                    for x,y in pts[:2]:
                        self.assertEqual(original(sp).pixel(x,y),img.pixel(x,y))
        _,image=source(True,Look.default(True))
        for x0,y0 in ((270,1050),(950,1060)):
            pixels=[image.pixelColor(x,y).getRgb()[:3] for x in range(x0,x0+79,5)
                    for y in range(y0,y0+60,5)]
            rgb=[sum(channel)/len(channel) for channel in zip(*pixels)]
            self.assertLess(max(rgb)-min(rgb),4.)
            self.assertGreater(min(rgb),190.)
        r,g,b,_=image.pixelColor(515,666).getRgb()
        self.assertGreater(b,max(r,g))


if __name__=="__main__":unittest.main()



from unittest.mock import patch, Mock
import unittest
import types
import engine
import studio
import background


class V2(unittest.TestCase):
    def setUp(self):
        self.cfg = engine.normalize({})

    def test_extreme_timestamp(self):
        self.assertEqual(engine.normalize({"update_checked": 10**310})["update_checked"], 0)

    def test_disabled(self):
        xml = b'<Task xmlns="test"><Settings><Enabled>false</Enabled></Settings><Exec><Command>Hub</Command></Exec></Task>'
        with patch("subprocess.run", return_value=Mock(stdout=xml, returncode=0)):
            self.assertIsNone(engine.autostart_command())

    def test_denied_is_not_disabled(self):
        with patch("subprocess.run", return_value=Mock(returncode=1)):
            self.assertIs(engine.autostart_command(), False)

    def test_startup_without_a_prompt_at_every_logon(self):
        self.assertIn("RunLevel Highest", engine.autostart_script(True,"app","args","dir"))

    def test_withdrawn(self):
        self.cfg["update_seen"] = "99.0.0"
        with patch.object(engine, "load_config", return_value=self.cfg), patch.object(engine, "save_config"):
            bg = background.Background(Mock)
            bg._update_answer(engine.APP_VERSION)
            self.assertIsNone(background.Background(Mock).update)

    def test_browser_failure(self):
        with patch.object(engine, "load_config", return_value=self.cfg), patch("updates.open_page", side_effect=OSError):
            bg = background.Background(Mock)
            bg.tray = Mock()
            bg.events.put(("update_page", None))
            bg.events.put(("show", None))
            self.assertTrue(bg.run_until_shown())
            bg.tray.notify.assert_called_once()

    def test_priority_and_recovery(self):
        self.cfg.update(profiles={"game":{"global":{}}, "night":{"global":{}}},
                        rules=[dict(start="23:00",end="07:00",profile="night"),dict(exe="C:/game.exe",profile="game")])
        self.assertEqual(studio.select(self.cfg,"23:00",""), "night")
        self.assertEqual(studio.select(self.cfg,"02:00","C:/Game.exe"), "game")
        self.assertEqual(studio.select(self.cfg,"02:00",""), "night")
        self.assertIsNone(studio.select(self.cfg,"07:00",""))
        ctrl = studio.Controller()
        with patch("studio.foreground", return_value="C:/game.exe"):
            ctrl.changed(self.cfg)
            self.assertEqual(ctrl.active, "game")
            self.cfg["paused"] = True
            ctrl.changed(self.cfg)
            self.assertIsNone(ctrl.active)

    def test_portable(self):
        self.cfg["fps"] = 15
        self.cfg["profiles"]["A"] = dict(global_dummy=True)
        with self.assertRaises(ValueError):
            studio.restore(studio.export(self.cfg), self.cfg, engine.normalize)
        self.cfg["profiles"]["A"] = {k:self.cfg[k] for k in ("global","overrides","zones")}
        new = studio.restore(studio.export(self.cfg), engine.normalize({"theme":"dark"}), engine.normalize)
        self.assertEqual(new["theme"], "dark")
        self.assertEqual(new["fps"], 15)
        self.assertEqual(new["profiles"], self.cfg["profiles"])

    def test_zone(self):
        z = types.SimpleNamespace(name="Fan", start_idx=1, num_leds=2)
        d = types.SimpleNamespace(data=types.SimpleNamespace(zones=[z]), leds=[0]*4)
        col = [(0,0,0)]*4
        studio.apply_parts({"MB|0:Fan":engine.clean_fx({"color1":"#ff0000"})},"MB",d,col,0)
        self.assertEqual(col, [(0,0,0),(255,0,0),(255,0,0),(0,0,0)])
        z.start_idx = 3
        self.assertFalse(studio.parts(d))

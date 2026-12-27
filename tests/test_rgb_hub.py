"""Run with: py -m unittest discover tests   (no hardware or OpenRGB needed)"""
import json
import os
import queue
import socket
import string
import sys
import tempfile
import threading
import time
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asus_keyboard  # noqa: E402
import background  # noqa: E402
import engine  # noqa: E402
import i18n  # noqa: E402
import lights  # noqa: E402
import updates  # noqa: E402
from effects import CATEGORIES, DEFAULT_FX, EFFECTS, RANDOM_EXCLUDE, compute_colors, is_animated, random_fx  # noqa: E402


class FakeDevice:
    def __init__(self, name, leds):
        self.name, self.leds, self.frames = name, [None] * leds, []

    def set_colors(self, colors, fast):
        self.frames.append(colors)


class Effects(unittest.TestCase):
    def test_every_effect_gives_valid_colors(self):
        for effect in EFFECTS:
            for n in (0, 1, 2, 60):
                for speed in (0, 50, 100):
                    for mode in ("fixed", "cycle", "random"):
                        for t in (0, 0.37, 12.9, 98765.4):
                            fx = {**DEFAULT_FX, "effect": effect, "speed": speed, "reverse": n == 2,
                                  "color1_mode": mode, "color2_mode": mode}
                            colors = compute_colors(fx, n, t, seed=3)
                            self.assertEqual(len(colors), n)
                            self.assertTrue(all(isinstance(v, int) and 0 <= v <= 255 for c in colors for v in c), effect)

    def test_zero_brightness_is_dark(self):
        for effect in EFFECTS:
            self.assertEqual(set(compute_colors({**DEFAULT_FX, "effect": effect, "brightness": 0}, 8, 5.0)), {(0, 0, 0)})

    def test_still_effects(self):
        self.assertFalse(is_animated(DEFAULT_FX))
        self.assertTrue(is_animated({**DEFAULT_FX, "color1_mode": "cycle"}))
        self.assertFalse(is_animated({**DEFAULT_FX, "color2_mode": "cycle"}))  # static does not use color 2

    def test_every_effect_has_one_tab(self):
        self.assertEqual(sorted(k for keys in CATEGORIES.values() for k in keys), sorted(EFFECTS))

    def test_random(self):
        for _ in range(300):
            self.assertNotIn(random_fx("fire")["effect"], RANDOM_EXCLUDE | {"fire"})


class Keyboard(unittest.TestCase):
    def test_packets(self):
        packet = asus_keyboard.color_packet(1, 2, 3)
        self.assertEqual((len(packet), packet[6], packet[10:13]), (65, 100, b"\1\2\3"))
        self.assertEqual(asus_keyboard.color_packet(0, 0, 0)[6], 0)  # black must not mean "random color"


class Translations(unittest.TestCase):
    def test_both_languages_complete(self):
        def fields(text):
            return {f for _, f, _, _ in string.Formatter().parse(text) if f}
        for key, (zh, en) in i18n.STRINGS.items():
            self.assertTrue(zh and en, key)
            self.assertEqual(fields(zh), fields(en), key)
            self.assertTrue(all(ord(c) < 0x3000 or ord(c) > 0xFFFF for c in en), key)
        self.assertEqual(set(i18n.EFFECT_TEXT), set(EFFECTS))

    def test_simplified_chinese(self):
        self.addCleanup(i18n.set_language, "en")
        i18n.set_language("cn")
        self.assertEqual((i18n.t("power_on"), i18n.t("type.DRAM")), ("已开灯", "内存"))
        texts = [zh for zh, _ in i18n.STRINGS.values()] + [s for zh, _ in i18n.EFFECT_TEXT.values() for s in zh]
        for text in map(i18n.simplify, texts):
            for c in text:
                if 0x4E00 <= ord(c) <= 0x9FFF:
                    c.encode("gb2312")  # raises for a character that is only used in Traditional Chinese


class Settings(unittest.TestCase):
    def load(self, content):
        with tempfile.TemporaryDirectory() as folder:
            original, engine.CONFIG_PATH = engine.CONFIG_PATH, os.path.join(folder, "config.json")
            try:
                with open(engine.CONFIG_PATH, "wb") as f:
                    f.write(content if isinstance(content, bytes) else json.dumps(content).encode())
                return engine.load_config(), os.listdir(folder)
            finally:
                engine.CONFIG_PATH = original

    def test_damaged_settings_fall_back_to_defaults(self):
        for bad in (None, 5, "x", [1], {}, {"interval": []}, {"a": None}, {"global": 1}):
            for key in ("global", "overrides", "disabled", "power", "zone_sizes", "profiles", "shuffle", "theme",
                        "language", "close_to_tray", "ignore_nzxt"):
                cfg, _ = self.load({key: bad})
                compute_colors(cfg["global"], 3, 1.0)
                self.assertIn(cfg["shuffle"]["interval"], engine.SHUFFLE_INTERVALS)
        for key in DEFAULT_FX:
            for bad in (None, [], {}, "x", -1, 1e9):
                self.assertEqual(self.load({"global": {key: bad}})[0]["global"], DEFAULT_FX)

    def test_nzxt_detectors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "OpenRGB.json")

            def detectors():
                with open(path, encoding="utf-8") as f:
                    return json.load(f)["Detectors"]["detectors"]
            engine.set_nzxt_detection(folder, False)  # first start: no file yet
            self.assertEqual(detectors(), dict.fromkeys(engine.NZXT_DETECTORS, False))
            engine.write_json(path, {"Detectors": {"detectors": {"Razer": True, "NZXT New": True}}}, 4)
            engine.set_nzxt_detection(folder, False)
            self.assertEqual((detectors()["Razer"], detectors()["NZXT New"], detectors()["NZXT Lift"]), (True, False, False))
            engine.set_nzxt_detection(folder, True)
            self.assertTrue(all(detectors().values()))

    def test_elevated_server_uses_the_protected_folder(self):
        started = []
        saved = engine.FROZEN, engine.subprocess.Popen, engine.OPENRGB_PROTECTED_DIR, engine.OPENRGB_USER_DIR, engine.find_openrgb_exe
        with tempfile.TemporaryDirectory() as folder:
            try:
                engine.FROZEN, engine.subprocess.Popen = True, lambda args, **kw: started.append(args)
                engine.OPENRGB_PROTECTED_DIR, engine.OPENRGB_USER_DIR = os.path.join(folder, "p"), os.path.join(folder, "u")
                engine.find_openrgb_exe = lambda: os.path.join(folder, "OpenRGB.exe")
                engine.start_openrgb(False, elevated=True)
                engine.start_openrgb(False, elevated=False)
                self.assertEqual(started[0][-2:], ["--config", engine.OPENRGB_PROTECTED_DIR])
                self.assertNotIn("--config", started[1])
                self.assertNotIn("--startminimized", started[0] + started[1])  # would create a window: 140 MB
            finally:
                (engine.FROZEN, engine.subprocess.Popen, engine.OPENRGB_PROTECTED_DIR, engine.OPENRGB_USER_DIR,
                 engine.find_openrgb_exe) = saved

    def test_unreadable_file_is_kept(self):
        self.assertEqual(self.load(b"{broken")[1], ["config.json.bad"])

    def test_good_settings_survive(self):
        fx = {**DEFAULT_FX, "effect": "fire", "speed": 7}
        good = {"global": fx, "overrides": {"GPU": fx}, "disabled": ["RAM"], "power": False, "zone_sizes": {"A|B": 60},
                "profiles": {"p": {"global": fx, "overrides": {}}}, "shuffle": {"enabled": True, "interval": 300},
                "language": "en", "theme": "light", "close_to_tray": False, "ignore_nzxt": False, "lock_off": True,
                "update_check": False, "update_seen": "1.4.0", "update_checked": 1700000000}
        self.assertEqual(self.load(good)[0], {**good, "fps": 30, "zones": {}, "rules": [], "paused": False})


class Security(unittest.TestCase):
    def test_variables_that_load_code_are_dropped(self):
        original = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(original)))
        bad = ("TCLLIBPATH", "TCL8_6_TM_PATH", "TK_LIBRARY", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH")
        os.environ.update(dict.fromkeys(bad, "C:\\somewhere"))
        engine.clean_environment()
        self.assertFalse(set(bad) & set(os.environ))
        self.assertIn("PATH", os.environ)

    def test_only_our_own_request_shows_the_window(self):
        import importlib.machinery
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rgb_hub.pyw")
        loader = importlib.machinery.SourceFileLoader("rgb_hub", path)
        hub = importlib.util.module_from_spec(importlib.util.spec_from_loader("rgb_hub", loader))
        loader.exec_module(hub)
        self.assertNotIn("customtkinter", sys.modules)  # the background must not load the window's libraries
        listener, events = socket.create_server(("127.0.0.1", 0)), queue.Queue()
        self.addCleanup(listener.close)
        threading.Thread(target=hub.accept_show_requests, args=(listener, events), daemon=True).start()
        for data in (b"", b"GET / HTTP/1.1\r\n\r\n", hub.SHOW_REQUEST):
            with socket.create_connection(listener.getsockname()) as s:
                s.sendall(data)
        self.assertEqual(events.get(timeout=5), ("show", None))
        time.sleep(0.2)
        self.assertTrue(events.empty())


class BackgroundTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(setattr, engine, "CONFIG_PATH", engine.CONFIG_PATH)
        engine.CONFIG_PATH = os.path.join(folder.name, "config.json")
        self.engine = types.SimpleNamespace(states=[], dark=False, resumes=0, stop=lambda: None)
        self.engine.set_state = self.engine.states.append
        self.engine.resumed = lambda: setattr(self.engine, "resumes", self.engine.resumes + 1)
        self.bg = background.Background(lambda state, events: self.engine)

    def run_with(self, *kinds):
        for kind in kinds:
            self.bg.events.put(kind if isinstance(kind, tuple) else (kind, None))
        return self.bg.run_until_shown()

    def test_tray_works_without_a_window(self):
        self.assertFalse(self.run_with("power", "quit"))
        self.assertFalse(self.engine.states[-1]["power"])
        self.assertFalse(engine.load_config()["power"])  # saved
        self.assertFalse(self.run_with("random", "quit"))
        self.assertTrue(self.engine.states[-1]["power"])

    def test_window_starts_with_what_is_known(self):
        devices = [{"key": "A", "name": "A", "type": "GPU", "leds": 60, "zones": [("Header", 60, 300)]}]
        self.assertTrue(self.run_with(("devices", devices), ("status", ("ok", "st.connected", {"count": 1})), "show"))
        self.assertEqual({self.bg.events.get()[0] for _ in range(2)}, {"devices", "status"})
        self.assertEqual(self.bg.cfg["zone_sizes"], {"A|Header": 60})

    def test_lock_and_resume(self):
        self.run_with("lock", "quit")
        self.assertFalse(self.engine.dark)  # off by default
        self.bg.cfg["lock_off"] = True
        self.run_with("lock", "quit")
        self.assertTrue(self.engine.dark)
        self.run_with("unlock", "resume", "quit")
        self.assertEqual((self.engine.dark, self.engine.resumes), (False, 1))

    def test_tells_about_a_new_version_once(self):
        shown = []
        self.bg.tray.notify = lambda title, text: shown.append(title) or True
        self.run_with(("update", "1.0.0"), ("update", None), "quit")  # older; GitHub could not be reached
        self.assertEqual((self.bg.update, shown), (None, []))
        self.run_with(("update", "99.0.0"), ("update", "99.0.0"), "quit")
        self.assertEqual((self.bg.update, len(shown)), ("99.0.0", 1))
        self.assertEqual(engine.load_config()["update_seen"], "99.0.0")
        self.assertEqual(self.bg._tray_menu()[0][0], "update_page")

    def test_does_not_ask_for_versions_when_turned_off(self):
        self.addCleanup(setattr, updates, "latest_version", updates.latest_version)
        asked = threading.Event()
        updates.latest_version = lambda: asked.set() or "1.0.0"
        self.bg.update_next = 0
        self.bg.cfg["update_check"] = False
        self.bg.check_update_if_due()
        self.assertFalse(asked.wait(0.2))
        self.bg.cfg["update_check"] = True
        self.bg.check_update_if_due()
        self.assertTrue(asked.wait(2))
        self.assertGreater(self.bg.update_next, time.monotonic() + 3600)

    def test_asks_once_a_day_across_restarts(self):
        def wait_after_restart():
            return background.Background(lambda state, events: self.engine).update_next - time.monotonic()

        self.assertLess(wait_after_restart(), 60)
        self.run_with(("update", None), "quit")  # a failed attempt does not count
        self.assertLess(wait_after_restart(), 60)
        self.run_with(("update", "1.0.0"), "quit")
        self.assertGreater(wait_after_restart(), 23 * 3600)
        self.bg.cfg["update_checked"] += 10 ** 7  # the clock was set back since
        self.bg._save()
        self.assertLess(wait_after_restart(), 60)

    def test_remembers_a_new_version_after_a_restart(self):
        self.bg.tray.notify = lambda title, text: True
        self.run_with(("update", "99.0.0"), "quit")
        self.assertEqual(background.Background(lambda state, events: self.engine).update, "99.0.0")

    def test_only_real_version_numbers_count(self):
        self.assertEqual(updates.parse("v1.10.2"), (1, 10, 2))
        for text in (None, 5, "", "1.3", "1.3.0-beta", "99.0.0; calc", "1.3.0\n", "99999.0.0"):
            self.assertIsNone(updates.parse(text), text)
            self.assertFalse(updates.is_newer(text), text)
        self.assertFalse(updates.is_newer(engine.APP_VERSION))

    def test_shuffle_is_not_written_to_disk(self):
        self.bg.cfg["shuffle"]["enabled"] = True
        self.assertIsNone(self.bg.shuffle_if_due())
        self.bg.shuffle_next = 0
        self.assertTrue(self.bg.shuffle_if_due())
        self.assertEqual(len(self.engine.states), 1)
        self.assertFalse(os.path.exists(engine.CONFIG_PATH))


class EngineTest(unittest.TestCase):
    def setUp(self):  # never open a real keyboard
        original, engine.find_keyboards = engine.find_keyboards, lambda known: []
        self.addCleanup(setattr, engine, "find_keyboards", original)

    def make(self, **state):
        e = engine.Engine({"global": dict(DEFAULT_FX), "overrides": {}, "disabled": [], "power": True,
                           "zone_sizes": {}, "ignore_nzxt": True, **state}, queue.Queue())
        self.a, self.b = FakeDevice("A", 4), FakeDevice("B", 4)
        e.controlled = [("A", self.a), ("B", self.b)]
        return e

    def test_unchanged_frames_are_not_sent_again(self):
        e = self.make()
        self.assertFalse(e.render())
        e.render()
        self.assertEqual(len(self.a.frames), 1)
        e.sent["A"] = (e.sent["A"][0], e.sent["A"][1] - engine.RESEND_SEC)
        e.render()
        self.assertEqual((len(self.a.frames), len(self.b.frames)), (2, 1))

    def test_disabled_device_is_left_alone(self):
        e = self.make(disabled=["B"])
        e.render()
        self.assertEqual((len(self.a.frames), len(self.b.frames)), (1, 0))

    def test_override_and_power(self):
        e = self.make(overrides={"B": {**DEFAULT_FX, "color1": "#ff0000"}})
        e.render()
        self.assertEqual((self.b.frames[0][0].red, self.b.frames[0][0].blue), (255, 0))
        e.set_state({**e.state, "power": False})
        e.render()
        self.assertEqual(self.b.frames[-1][0].red, 0)

    def test_locked_pc_is_dark_and_comes_back(self):
        e = self.make()
        e.render()
        e.dark = True
        self.assertFalse(e.render())
        self.assertEqual(self.a.frames[-1][0].blue, 0)
        e.dark = False
        e.render()
        self.assertEqual(self.a.frames[-1][0].blue, 255)

    def test_devices_are_set_up_again_after_sleep(self):
        e, calls = self.make(), []
        e.client = types.SimpleNamespace(devices=[None])
        e._prepare_devices = lambda: calls.append(1)
        e._reapply_after_sleep()
        e.resumed()
        e._reapply_after_sleep()
        self.assertEqual(calls, [])  # not immediately
        e.reapply_at = [0, 0]
        e._reapply_after_sleep()
        self.assertEqual(calls, [])  # OpenRGB is still listing its devices
        e.client.devices = [self.a]
        for _ in range(4):
            e._reapply_after_sleep()
        self.assertEqual(len(calls), 2)

    def test_no_endless_administrator_prompts(self):
        e, prompts = self.make(), []
        for name, value in (("OpenRGBClient", None), ("find_openrgb_exe", lambda: "x"), ("is_admin", lambda: False)):
            self.addCleanup(setattr, engine, name, getattr(engine, name))
            setattr(engine, name, value)  # None: connecting raises
        self.addCleanup(setattr, engine, "ctypes", engine.ctypes)
        shell = types.SimpleNamespace(ShellExecuteW=lambda *args: prompts.append(args) or 42)
        engine.ctypes = types.SimpleNamespace(windll=types.SimpleNamespace(shell32=shell))
        e._server_is_running = lambda: False
        e._wait_for_server = lambda: (_ for _ in ()).throw(engine.EngineError("err.no_reply"))

        def attempt():
            with self.assertRaises(engine.EngineError):
                e._open_client()
        for _ in range(4):
            attempt()
        self.assertEqual(len(prompts), 1)
        e.rescan()  # the user asks for it
        attempt()
        self.assertEqual(len(prompts), 2)

    def test_devices_found_late_are_picked_up(self):
        e = self.make()
        kind = types.SimpleNamespace(name="GPU")
        for d in (self.a, self.b):
            d.type, d.zones, d.data, d.set_custom_mode = kind, [], types.SimpleNamespace(zones=[]), lambda: None
        e.client = types.SimpleNamespace(devices=[self.a], comms=types.SimpleNamespace(requestDeviceNum=lambda: None))
        e._check_devices()
        self.assertEqual([k for k, _ in e.controlled], ["A"])
        e.client.devices = [self.a, self.b]
        e._check_devices()
        self.assertEqual([k for k, _ in e.controlled], ["A", "B"])
        announced = e.events.qsize()
        e._check_devices()
        self.assertEqual(e.events.qsize(), announced)  # no change, no update

    def test_unplugged_keyboard_does_not_stop_the_rest(self):
        e = self.make()
        kb = asus_keyboard.AsusKeyboard("KB", "path", None)  # no handle: every write fails
        for d in (self.a, self.b):
            d.type, d.zones, d.data, d.set_custom_mode = kb.type, [], kb.data, lambda: None
        e.client = types.SimpleNamespace(devices=[self.a, self.b])
        e.keyboards = [kb]
        e._prepare_devices()
        self.assertEqual([k for k, _ in e.controlled], ["A", "B", "KB"])
        e.render()
        self.assertEqual([k for k, _ in e.controlled], ["A", "B"])
        self.assertEqual(len(self.a.frames), 1)

    def test_refusing_keyboard_is_not_reopened_for_every_frame(self):
        e, opened = self.make(), []

        def find(known):
            if "path" in known:
                return []
            opened.append(1)
            return [asus_keyboard.AsusKeyboard("KB", "path", None)]
        engine.find_keyboards = find
        e.client = types.SimpleNamespace(devices=[])
        e._prepare_devices()
        for _ in range(20):
            e.render()
        self.assertEqual((len(opened), e.controlled), (1, []))

    def test_nzxt(self):
        self.assertTrue(self.make()._is_ignored("NZXT RGB Controller"))
        self.assertFalse(self.make(ignore_nzxt=False)._is_ignored("NZXT RGB Controller"))

    def test_same_names_get_numbers(self):
        devices = [types.SimpleNamespace(name=n) for n in ("RAM", "GPU", "RAM")]
        self.assertEqual(engine.device_keys(devices), ["RAM #1", "GPU", "RAM #2"])

    def test_unknown_effect_falls_back(self):
        self.assertEqual(engine.clean_fx({"effect": "gone", "speed": 7})["effect"], "static")


class StartWithWindowsTest(unittest.TestCase):
    def test_folder_names_cannot_end_the_quoted_text(self):
        for quote in "'\u2018\u2019\u201a\u201b":
            script = engine.autostart_script(True, f"D:\\a{quote}b\\RGB Hub.exe", "--minimized", "D:\\")
            self.assertIn(f"'D:\\a{quote}{quote}b\\RGB Hub.exe'", script)

    def test_reads_a_folder_name_with_an_ampersand(self):
        xml = "<Exec><Command>D:\\R&amp;B\\RGB Hub.exe</Command></Exec>".encode("utf-16")
        run, engine.subprocess.run = engine.subprocess.run, lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=xml)
        try:
            self.assertEqual(engine.autostart_command(), "D:\\R&B\\RGB Hub.exe")
        finally:
            engine.subprocess.run = run


class LedCountTest(unittest.TestCase):
    """Two devices with the same name."""

    class Device:
        name, type = "Hub", types.SimpleNamespace(name="LEDSTRIP")

        def __init__(self):
            self.zones = [types.SimpleNamespace(name="Header", leds=[0] * 10)]
            self.zones[0].resize = lambda n: setattr(self.zones[0], "leds", [0] * n)

        def update(self):
            pass

        set_custom_mode = update

    def counts(self, sizes, resize=None):
        state = {"global": dict(DEFAULT_FX), "overrides": {}, "disabled": [], "power": True, "zone_sizes": sizes,
                 "ignore_nzxt": True}
        eng = engine.Engine(state, queue.Queue())
        devices = [self.Device(), self.Device()]
        eng.client = types.SimpleNamespace(devices=devices)
        eng._find_keyboards = lambda: False
        eng._announce = lambda: None
        eng._prepare_devices()
        if resize:
            eng.resize_zones(*resize)
        return [len(d.zones[0].leds) for d in devices]

    def test_each_keeps_its_own_count(self):
        self.assertEqual(self.counts({}, ("Hub #2", {"Header": 30})), [10, 30])
        self.assertEqual(self.counts({"Hub #1|Header": 20, "Hub #2|Header": 30}), [20, 30])

    def test_counts_saved_by_older_versions_still_work(self):
        self.assertEqual(self.counts({"Hub|Header": 60}), [60, 60])


class LightsTest(unittest.TestCase):
    def test_every_effect_has_a_sample(self):
        for effect in EFFECTS:
            png = lights.sample({"effect": effect}, 30, 6)
            self.assertTrue(png.startswith(b"\x89PNG"), effect)

    def test_bar_has_the_right_size_at_any_width(self):
        for width, height in ((50, 32), (51, 33), (853, 47)):
            for color in ((0, 0, 0), (255, 255, 255), (255, 0, 0)):
                ppm = lights.bar([color] * lights.BAR_LEDS, width, height, (19, 19, 21), (39, 39, 43))
                self.assertEqual(len(ppm), len(b"P6 %d %d 255\n" % (width, height)) + width * height * 3)


class WindowTest(unittest.TestCase):
    """The real window with a simulated engine. Must stay the last class: Security checks that the
    window's libraries are not loaded before."""

    @classmethod
    def setUpClass(cls):
        import window
        cls.window = window
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.addClassCleanup(setattr, engine, "CONFIG_PATH", engine.CONFIG_PATH)
        engine.CONFIG_PATH = os.path.join(folder.name, "config.json")
        cls.engine = types.SimpleNamespace(set_state=lambda state: None, stop=lambda: None, resizes=[])
        cls.engine.resize_zones = lambda *args: cls.engine.resizes.append(args)
        bg = background.Background(lambda state, events: cls.engine)
        bg.cfg.update(theme="light", language="en")
        i18n.set_language("en")
        bg.tray = types.SimpleNamespace(visible=True, stop=lambda: None)
        cls.app = window.App(bg)
        cls.addClassCleanup(cls.app.destroy)
        cls.devices = [{"key": "Board", "name": "Board", "type": "MOTHERBOARD", "leds": 60, "zones": [("Header", 60, 300)]}]
        bg.events.put(("devices", cls.devices))
        cls.wait()

    @classmethod
    def wait(cls, seconds=0.5):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            cls.app.update()
            time.sleep(0.01)

    def test_control_center(self):
        import studio_ui
        self.app.devices[0]["parts"] = [("0:Header", 0, 60)]
        win, switch, pages = studio_ui.center(self.app)
        try:
            self.wait(0.6)
            self.assertTrue(win.winfo_viewable())
            for page in pages:
                switch(page)
                self.wait(0.2)
        finally:
            win.destroy()
            del self.app.devices[0]["parts"]

    def test_scene_asks_about_zones_too(self):
        zone, ask = "Board|0:Header", self.window.messagebox.askyesnocancel
        self.addCleanup(setattr, self.window.messagebox, "askyesnocancel", ask)
        for answer, kept in ((None, True), (False, True), (True, False)):
            self.app.cfg["zones"] = {zone: dict(DEFAULT_FX)}
            self.window.messagebox.askyesnocancel = lambda *args, **kwargs: answer
            self.app._apply_scene(next(iter(self.window.SCENES)))
            self.assertEqual(zone in self.app.cfg["zones"], kept)
        self.app.cfg["zones"] = {}

    def test_tells_that_automation_hides_a_change(self):
        self.app.background.automation.active = "Night"
        self.addCleanup(setattr, self.app.background.automation, "active", None)
        self.app._push()
        self.app.update_idletasks()
        self.assertIn("Night", self.app.status_text.cget("text"))

    def test_theme_changes_without_hiding_the_window(self):
        hidden = []
        self.app.bind("<Unmap>", lambda e: hidden.append(e.widget) if e.widget is self.app else None)
        for _ in range(2):
            self.app._toggle_theme()
            self.assertTrue(self.app.curtain.covers)
            self.wait()
            self.assertFalse(self.app.curtain.covers)
        self.assertEqual(hidden, [])

    def test_maximized_window_stays_maximized(self):
        self.app.state("zoomed")
        self.app._on_close()
        self.assertEqual(self.app.state(), "withdrawn")
        self.app._bring_to_front()
        self.assertEqual(self.app.state(), "zoomed")
        self.app.state("normal")

    def test_choosing_the_same_effect_keeps_following(self):
        self.app._select_target("Board")
        self.app._edit(effect=self.app.cfg["global"]["effect"])
        self.assertNotIn("Board", self.app.cfg["overrides"])
        self.app._select_target(None)

    def test_long_profile_name_keeps_the_buttons(self):
        self.app.cfg["profiles"] = {name: {"global": dict(DEFAULT_FX), "overrides": {}} for name in ("A", "\u71c8" * 300)}
        self.app._refresh_profiles("\u71c8" * 300)
        self.wait(0.2)
        buttons = [b for b in self.app.profile_menu.master.winfo_children() if isinstance(b, self.window.ctk.CTkButton)]
        self.assertEqual([b.winfo_ismapped() for b in buttons], [True] * 3)
        self.app._rebuild()  # as after a language change
        self.assertEqual(self.app.profile_var.get(), "\u71c8" * 300)
        self.app.cfg["profiles"] = {}
        self.app._refresh_profiles()

    def test_own_effect_does_not_move_the_layout(self):
        self.wait()
        before = self.app.dev_scroll.winfo_rooty()
        self.app._select_target("Board")
        self.app._edit(effect="rainbow")
        self.wait(0.2)
        self.assertTrue(self.app.follow_btn.winfo_ismapped())
        self.assertEqual(self.app.dev_scroll.winfo_rooty(), before)
        self.app._reset_override()
        self.app._select_target(None)

    def test_switch_follows_its_setting_and_can_be_disabled(self):
        switch, calls = self.app.reverse_sw, []
        before, command, switch.command = switch.variable.get(), switch.command, lambda: calls.append(1)
        try:
            switch.enable(False)
            switch.toggle()
            self.assertEqual((switch.variable.get(), calls), (before, []))
            switch.enable(True)
            switch.toggle()
            self.assertEqual((switch.variable.get(), calls), (not before, [1]))
        finally:
            switch.command = command
            switch.variable.set(before)

    def test_long_names_do_not_widen_the_window(self):
        before = self.app.winfo_reqwidth()
        self.app._set_status("ok", "st.profile_saved", name="X" * 200)
        self.app.update_idletasks()
        self.assertLessEqual(self.app.winfo_reqwidth(), max(before, self.app.winfo_width()))

    def test_wrong_led_counts_are_refused(self):
        def find(widget, kind):
            for child in widget.winfo_children():
                if isinstance(child, kind):
                    yield child
                yield from find(child, kind)

        ctk = self.window.ctk
        self.app._zone_dialog(self.devices[0])
        dialog = next(c for c in self.app.winfo_children() if isinstance(c, self.window.Dialog))
        self.wait()
        entry = next(find(dialog, ctk.CTkEntry))
        apply = next(b for b in find(dialog, ctk.CTkButton) if b.cget("text") == "Apply")
        for text in ("", "abc", "-5", "301", "1.5"):
            entry.delete(0, "end")
            entry.insert(0, text)
            apply.invoke()
            self.assertTrue(dialog.winfo_exists(), text)
        entry.delete(0, "end")
        entry.insert(0, "120")
        apply.invoke()
        self.assertFalse(dialog.winfo_exists())
        self.wait(0.2)
        self.assertEqual(self.engine.resizes, [("Board", {"Header": 120})])


if __name__ == "__main__":
    unittest.main()

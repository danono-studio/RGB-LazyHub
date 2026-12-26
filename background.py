"""Everything that keeps running without a window: settings, engine, tray icon and shuffle."""
import subprocess
import collections
import os
import queue
import threading
import time

import engine as eng
import i18n
import updates
import studio
from effects import random_fx
from i18n import t
from tray import TrayIcon

ICON_PATH = os.path.join(eng.APP_DIR, "rgbhub.ico")


class Background:
    def __init__(self, engine_class=eng.Engine):
        self.cfg = eng.load_config()
        i18n.set_language(self.cfg["language"] or i18n.system_language())
        self.events = queue.Queue()
        self.engine = engine_class(eng.engine_state(self.cfg), self.events)
        self.tray = TrayIcon(ICON_PATH, "RGB Hub", self._tray_menu, lambda action: self.events.put((action, None)))
        self.shuffle_next = 0
        self.restart_shuffle()
        seen, age = self.cfg["update_seen"], time.time() - self.cfg["update_checked"]
        self.update = seen if self.cfg["update_check"] and updates.is_newer(seen) else None  # newer version
        wait = updates.EVERY_SEC - age if age >= 0 else 0  # below 0: the clock was set back
        self.update_next = time.monotonic() + max(updates.FIRST_SEC, wait)  # once a day, also across restarts
        self.automation = studio.Controller()
        self.latest = {}  # last "status" and "devices" events, for a window that opens later
        self.history = collections.deque(maxlen=40)  # (time, text) of recent events, for the diagnostics

    def start(self, accept=None, listener=None):
        self.engine.start()
        self.tray.start()
        if listener:
            threading.Thread(target=accept, args=(listener, self.events), daemon=True).start()

    def _tray_menu(self):
        update = [("update_page", t("tray.update", version=self.update))] if self.update else []
        return update + [("show", t("tray.show")), ("power", t("tray.power")), ("random", t("tray.random")), None,
                ("quit", t("tray.quit"))]

    def log(self, text):
        self.history.append((time.strftime("%m-%d %H:%M:%S"), text))

    # --- Shuffle ---
    def restart_shuffle(self):
        self.shuffle_next = time.monotonic() + self.cfg["shuffle"]["interval"]

    def shuffle_if_due(self):
        """Returns the new effect settings, or None. They are not saved: that would write to the disk
        for every change, and they are random anyway."""
        if self.automation.active or not (self.cfg["shuffle"]["enabled"] and self.cfg["power"] and time.monotonic() >= self.shuffle_next):
            return None
        fx = random_fx(self.cfg["global"]["effect"])
        self.cfg["global"].update(fx)
        self.restart_shuffle()
        self.push()
        return fx

    # --- New versions ---
    def check_update_if_due(self):
        if self.automation.changed(self.cfg):
            self.push()
        if self.cfg["update_check"] and time.monotonic() >= self.update_next:
            self.update_next = time.monotonic() + updates.EVERY_SEC
            threading.Thread(target=lambda: self.events.put(("update", updates.latest_version())), daemon=True).start()

    def _update_answer(self, version):
        if version is None:
            self.log("update check failed")
            self.update_next = time.monotonic() + updates.RETRY_SEC
            return
        self.update = version if updates.is_newer(version) and self.cfg["update_check"] else None
        if not self.update and self.cfg["update_check"]:
            self.cfg["update_seen"] = ""
        if self.update and self.cfg["update_seen"] != version and self.tray.notify(
                t("update.title", version=version), t("update.text")):
            self.cfg["update_seen"] = version  # one notification per version; the button in the window stays
        if not self.update or self.cfg["update_seen"] == version:  # else ask again after the next start
            self.cfg["update_checked"] = int(time.time())
        self._save()

    def push(self):
        self.engine.set_state(self.automation.resolve(self.cfg, eng.engine_state(self.cfg)))

    # --- Events ---
    def note(self, kind, payload):
        """Handles what does not depend on a window. Returns True when nothing else is needed."""
        if kind in ("status", "devices"):
            self.latest[kind] = payload
        if kind == "status":
            level, key, values = payload
            self.log(f"{level} {key} {values or ''}".strip())
        elif kind == "devices" and eng.remember_zone_sizes(self.cfg, payload):
            self.push()
            self._save()
        elif kind == "update":
            self._update_answer(payload)
        elif kind == "update_page":
            try:
                updates.open_page()
            except (OSError, subprocess.SubprocessError):
                self.log("Cannot open " + updates.PAGE)
                self.tray.notify("RGB Hub", updates.PAGE)
                self.events.put(("status", ("error", "st.page_failed", {})))
            return True
        elif kind in ("resume", "lock", "unlock"):
            self.log(kind)
            if kind == "resume":
                self.engine.resumed()
            else:
                self.engine.dark = kind == "lock" and self.cfg["lock_off"]
            return True
        return False

    def _save(self):
        try:
            eng.save_config(self.cfg)
        except OSError as e:
            self.log(f"error st.save_failed {e}")

    def run_until_shown(self):
        """The tray without a window. Returns True to open the window, False to quit."""
        while True:
            self.shuffle_if_due()
            self.check_update_if_due()
            try:
                kind, payload = self.events.get(timeout=1)
            except queue.Empty:
                continue
            if self.note(kind, payload):
                continue
            if kind == "power":
                self.cfg["power"] = not self.cfg["power"]
            elif kind == "random":
                self.cfg["global"].update(random_fx(self.cfg["global"]["effect"]))
                self.cfg["power"] = True
            elif kind == "show":
                for item in self.latest.items():  # the window starts with what is known already
                    self.events.put(item)
                return True
            elif kind == "quit":
                self.stop()
                return False
            else:
                continue
            self.push()
            self._save()

    def stop(self):
        self.tray.stop()
        self.engine.stop()

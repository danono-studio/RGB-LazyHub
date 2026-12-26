"""Local-only automation, portable lighting data and OpenRGB zones."""
import ctypes
import json
import os
import re
import time

from effects import compute_colors, is_animated


def clock(s):
    return isinstance(s, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", s, re.ASCII)


def valid_rule(r):
    if not isinstance(r, dict) or not isinstance(r.get("profile"), str) or not r["profile"]:
        return False
    if "exe" in r:
        return set(r) == {"profile","exe"} and isinstance(r["exe"], str) and os.path.isabs(r["exe"]) and r["exe"].lower().endswith(".exe")
    return set(r) == {"profile","start","end"} and bool(clock(r.get("start")) and clock(r.get("end")) and r["start"] != r["end"])


def options(saved, clean):
    fps = saved.get("fps")
    zones = saved.get("zones")
    rules = saved.get("rules")
    return dict(fps=fps if fps in (15, 30, 60) else 30,
                zones={k: clean(v) for k, v in zones.items()} if isinstance(zones, dict) else {},
                rules=[r for r in rules[:100] if valid_rule(r)] if isinstance(rules, list) else [],
                paused=saved.get("paused") is True)


def foreground():
    """Query only the current foreground executable, with limited query rights."""
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    pid = ctypes.c_ulong()
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindowThreadProcessId(ctypes.c_void_p(u.GetForegroundWindow()), ctypes.byref(pid))
    k.OpenProcess.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(k.OpenProcess(0x1000, False, pid.value))
    if handle:
        try:
            buf = ctypes.create_unicode_buffer(32768)
            size = ctypes.c_ulong(len(buf))
            if k.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return buf.value
        finally:
            k.CloseHandle(handle)
    return ""


def select(cfg, now, exe):
    rules = cfg.get("rules", [])
    for r in rules:
        if r["profile"] in cfg["profiles"] and r.get("exe") and os.path.normcase(r["exe"]) == os.path.normcase(exe):
            return r["profile"]
    for r in rules:
        if "exe" in r or r["profile"] not in cfg["profiles"]:
            continue
        a, b = r["start"], r["end"]
        if (a <= now < b if a < b else now >= a or now < b):
            return r["profile"]


class Controller:
    active = None

    def changed(self, cfg):
        old = self.active
        self.active = None
        if cfg.get("rules") and not cfg.get("paused"):
            exe = foreground() if any("exe" in r for r in cfg["rules"]) else ""
            self.active = select(cfg, time.strftime("%H:%M"), exe)
        return old != self.active

    def resolve(self, cfg, state):
        profile = cfg.get("profiles", {}).get(self.active)
        if profile and not cfg.get("paused"):
            state.update(profile)
            state["zones"] = profile.get("zones", {})
        return state


def parts(d):
    result = []
    for i, z in enumerate(getattr(getattr(d, "data", None), "zones", ())):
        start = getattr(z, "start_idx", None)
        n = getattr(z, "num_leds", 0)
        if isinstance(start, int) and start >= 0 and n > 0 and start+n <= len(d.leds):
            result.append((f"{i}:{z.name}", start, n))
    return result


def apply_parts(zones, key, d, colors, now):
    animated = False
    for name, start, count in parts(d):
        fx = zones.get(key + "|" + name)
        if fx:
            colors[start:start+count] = compute_colors(fx, count, now, seed=start)
            animated |= is_animated(fx)
    return animated


PORTABLE = ("global", "overrides", "profiles", "zones", "shuffle", "fps", "rules", "disabled", "power", "paused")


def export(cfg):
    return json.dumps({"rgb_hub": 2, "lighting": {k: cfg[k] for k in PORTABLE}},
                      ensure_ascii=False, indent=2, allow_nan=False)


def restore(text, cfg, normalize):
    data = json.loads(text)
    if not isinstance(data, dict) or data.get("rgb_hub") != 2 or not isinstance(data.get("lighting"), dict):
        raise ValueError("RGB Hub v2")
    raw = data["lighting"]
    if set(raw) != set(PORTABLE) or not isinstance(raw["profiles"], dict):
        raise ValueError("Incomplete backup")
    clean = normalize(raw)
    if any(clean[k] != raw[k] for k in PORTABLE) or any(not name.strip() for name in raw["profiles"]):
        raise ValueError("Invalid lighting values")
    return {**cfg, **{k: clean[k] for k in PORTABLE}}


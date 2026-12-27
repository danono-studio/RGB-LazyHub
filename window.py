"""The RGB Hub window. Loaded only when it is first shown, see rgb_hub.pyw."""
import copy
import ctypes
import os
import platform
import queue
import random
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback
import warnings
from tkinter import colorchooser, messagebox

import customtkinter as ctk

import engine as eng
import i18n
import lights
from background import ICON_PATH
from curtain import Curtain, set_title_bar
from effects import CATEGORIES, COLOR_MODES, EFFECTS, compute_colors, hex_to_rgb, hsv, random_fx, resolve_color, rgb_to_hex
from engine import APP_VERSION, SHUFFLE_INTERVALS, THEMES
from i18n import effect_desc, effect_name, t

WINDOW_SIZE = (1200, 880)
warnings.filterwarnings("ignore", message=".*CTkImage.*")  # that needs the Pillow library; pictures are made at the right size
MAX_PROFILE_NAME = 40
MAX_STATUS_TEXT = 40  # a longer name or error would push the buttons next to it out of the window


# A scene replaces the effect of all devices
SCENES = {
    "game": {"effect": "rainbow", "brightness": 100, "speed": 60},
    "work": {"effect": "static", "color1": "#fff1e0", "brightness": 70},
    "relax": {"effect": "aurora", "brightness": 75, "speed": 25},
    "night": {"effect": "breathing", "color1": "#ff6a00", "brightness": 25, "speed": 20},
    "party": {"effect": "sparkle", "color1": "#ff00c8", "color2": "#00ffd0", "brightness": 100, "speed": 75},
}

SWATCHES = ["#ffffff", "#ff0000", "#ff6a00", "#ffd000", "#00ff40", "#00aaff", "#8a00ff", "#ff00c8"]

DEVICE_TYPES = {"GPU", "MOTHERBOARD", "DRAM", "LEDSTRIP", "COOLER", "KEYBOARD", "MOUSE", "MOUSEMAT", "HEADSET", "LIGHT"}

# (light, dark); customtkinter picks the right one when the appearance changes.
# Neutral on purpose: the light itself is the only color in the window.
C = {
    "bg": ("#f1f1f4", "#0a0a0b"),
    "card": ("#ffffff", "#131315"),
    "edge": ("#e4e4e9", "#212125"),
    "row": ("#f4f4f7", "#1b1b1e"),
    "row_hover": ("#e8e8ed", "#27272b"),
    "border": ("#d6d6dd", "#34343a"),
    "text": ("#121214", "#f3f3f5"),
    "muted": ("#62626b", "#9d9da6"),
    "faint": ("#a4a4ad", "#5a5a63"),
    "accent": ("#121214", "#f3f3f5"),
    "accent_hover": ("#3a3a41", "#d0d0d7"),
    "on_accent": ("#ffffff", "#121214"),
    "tabs": ("#ebebef", "#1b1b1e"),
    "selected": ("#ffffff", "#3b3b42"),
    "switch_on": ("#121214", "#f3f3f5"),
    "switch_off": ("#cdcdd5", "#3b3b42"),
    "switch": ("#ffffff", "#131315"),
    "switch_disabled": ("#ffffff", "#3b3b42"),
    "danger_hover": ("#fde8e8", "#33191c"),
    "ok": ("#0a8f5b", "#3ecf8e"),
    "busy": ("#b45309", "#f5b84b"),
    "error": ("#d92d20", "#ff6b61"),
}

# Icons from the font that Windows uses for its own settings
ICONS = {"settings": "\ue713", "rescan": "\ue72c", "moon": "\ue708", "sun": "\ue706", "shuffle": "\ue8b1"}
ICON_FONTS = ("Segoe Fluent Icons", "Segoe MDL2 Assets")  # Windows 11, Windows 10


def update_widget(widget, **options):
    """configure(), but only for values that changed. Redrawing customtkinter widgets is slow,
    and dragging a slider would otherwise redraw about 70 of them for every step."""
    last = widget.__dict__.setdefault("_last_options", {})
    changed = {k: v for k, v in options.items() if last.get(k) != v}
    if changed:
        widget.configure(**changed)
        last.update(changed)


class Tabs(ctk.CTkSegmentedButton):
    """Segmented button that works with ids instead of the translated labels."""

    def __init__(self, parent, options, command, font, **kw):
        self.labels = dict(options)
        ids = {label: key for key, label in self.labels.items()}
        super().__init__(parent, values=list(ids), command=lambda label: command(ids[label]), font=font,
                         fg_color=C["tabs"], unselected_color=C["tabs"], unselected_hover_color=C["row_hover"],
                         selected_color=C["selected"], selected_hover_color=C["selected"], corner_radius=9, border_width=3,
                         text_color=C["text"], text_color_disabled=C["faint"], **kw)

    def select(self, key):
        if self.get() != self.labels[key]:
            self.set(self.labels[key])


class Switch(ctk.CTkFrame):
    """customtkinter draws the knob larger than its track, so a white one disappears on a white card."""

    def __init__(self, app, parent, text, variable, command, font):
        super().__init__(parent, fg_color="transparent", cursor="hand2")
        self.app, self.variable, self.command, self.enabled = app, variable, command, True
        self.picture = ctk.CTkLabel(self, text="")
        self.picture.pack(side="left")
        self.label = ctk.CTkLabel(self, text=text, font=font, text_color=C["text"])
        if text:
            self.label.pack(side="left", padx=(10, 0))
        for part in (self, self.picture, self.label):
            part.bind("<Button-1>", lambda e: self.toggle())
        self.trace = variable.trace_add("write", lambda *args: self.paint())
        self.paint()

    def paint(self):
        update_widget(self.picture, image=self.app.switch_picture(self.variable.get(), self.enabled))

    def toggle(self):
        if self.enabled:
            self.variable.set(not self.variable.get())
            self.command()

    def enable(self, enabled):
        if enabled != self.enabled:
            self.enabled = enabled
            super().configure(cursor="hand2" if enabled else "")
            self.label.configure(text_color=C["text" if enabled else "faint"])
            self.paint()

    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        self.paint()

    def destroy(self):
        self.variable.trace_remove("write", self.trace)
        super().destroy()


class Dialog(ctk.CTkToplevel):
    _shown = False  # customtkinter colors the title bar of a new window itself

    def focus(self):
        """customtkinter calls this a moment later, when the dialog may already be closed."""
        if self.winfo_exists():
            self.focus_set()

    def _windows_set_titlebar_color(self, color_mode):
        if self._shown:
            set_title_bar(self, color_mode.lower() == "dark")
        else:
            super()._windows_set_titlebar_color(color_mode)


class App(ctk.CTk):
    def __init__(self, background, start_hidden=False):
        self.background, self.cfg = background, background.cfg
        self.events, self.engine, self.tray = background.events, background.engine, background.tray
        ctk.set_appearance_mode(self.cfg["theme"])
        super().__init__(fg_color=C["bg"])
        self.curtain = Curtain(self)
        families = set(tkfont.families(self))
        self.icon_font = next((f for f in ICON_FONTS if f in families), ICON_FONTS[-1])
        self.title("RGB Hub")
        if os.path.exists(ICON_PATH):
            self.iconbitmap(ICON_PATH)
        self._fit_to_screen()

        self.target = None  # device being edited; None = all devices
        self.devices = None  # None until OpenRGB has answered
        self.device_vars = {}
        self.dev_rows = {}
        self.autostart = None  # program the startup task runs
        self._status = ("busy", "st.starting", {})
        self._scanning = False
        self._category = "basic"
        self._save_job = None
        self._maximized = False  # before it was hidden in the tray

        self._build()
        self._query_autostart()
        self.after(100, self._poll_events)
        self.after(50, self._draw_preview)
        self.after(1000, self._shuffle_tick)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        if start_hidden:
            self.after(300, self._hide)

    def readprofile(self, baseName, className):
        """Tkinter would run scripts from the user's home folder here, possibly as administrator."""

    def report_callback_exception(self, *error):
        """Tkinter would print this to a console that does not exist. Kept for the diagnostics."""
        self.background.log("error " + " | ".join(traceback.format_exception(*error)[-3:]).replace("\n", " "))

    def _fit_to_screen(self):
        """On small or strongly scaled screens, shrink everything so the window still fits."""
        dpi = ctypes.windll.user32.GetDpiForSystem() / 96
        width, height = WINDOW_SIZE
        k = min(1.0, (self.winfo_screenwidth() / dpi - 20) / width, (self.winfo_screenheight() / dpi - 90) / height)
        if k < 1:
            ctk.set_widget_scaling(k)
            ctk.set_window_scaling(k)
        self.geometry(f"{width}x{height}")
        self.minsize(1100, 850)

    # --- Helpers ---
    def font(self, size=13, weight="normal"):
        return ctk.CTkFont(family=i18n.ui_font(), size=size, weight=weight)

    def _px(self, size):
        """Plain Tk canvases are not scaled by customtkinter."""
        return round(size * self._get_widget_scaling())

    def _label(self, parent, text="", size=13, color="text", weight="normal", **kw):
        return ctk.CTkLabel(parent, text=text, font=self.font(size, weight), text_color=C[color], **kw)

    def _button(self, parent, text, command, style="plain", size=13, **kw):
        fg, hover, color = {
            "plain": (C["row"], C["row_hover"], C["text"]),
            "accent": (C["accent"], C["accent_hover"], C["on_accent"]),
            "bare": ("transparent", C["row_hover"], C["muted"]),
            "danger": (C["row"], C["danger_hover"], C["error"]),
        }[style]
        options = {"width": 72, "height": 32, "corner_radius": 8, "fg_color": fg, "hover_color": hover,
                   "text_color": color, "font": self.font(size)}
        return ctk.CTkButton(parent, text=text, command=command, **{**options, **kw})

    def _icon_button(self, parent, icon, command, size=17, **kw):
        button = self._button(parent, ICONS.get(icon, ""), command, "bare", **{"width": 40, "height": 40, "corner_radius": 10, **kw})
        button.configure(font=ctk.CTkFont(self.icon_font, size))
        return button

    def _picture(self, png):
        """Keeps a reference, or Tk would lose the picture. Forgotten when the window is built again."""
        self.pictures.append(tk.PhotoImage(data=png, master=self))
        return self.pictures[-1]

    def _switch(self, parent, text, variable, command):
        return Switch(self, parent, text, variable, command, self.font(13))

    def switch_picture(self, on, enabled):
        colors = tuple(self._apply_appearance_mode(C[c]) for c in (
            ("switch_on" if on else "switch_off", "switch") if enabled else ("row_hover", "switch_disabled")))
        if (on, colors) not in self.switch_pictures:
            self.switch_pictures[on, colors] = tk.PhotoImage(master=self, data=lights.switch(
                on, *map(hex_to_rgb, colors), self._px(36), self._px(20)))
        return self.switch_pictures[on, colors]

    def _card(self, parent, title=None):
        card = ctk.CTkFrame(parent, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["edge"])
        if title:
            card.head = ctk.CTkFrame(card, fg_color="transparent")
            card.head.pack(fill="x", padx=20, pady=(16, 8))
            self._label(card.head, title, 14, weight="bold").pack(side="left")
        return card

    def _dialog(self, title, resizable=False):
        win = Dialog(self, fg_color=C["card"])
        win.title(title)
        win.resizable(resizable, resizable)  # once: a second call soon after leaves the window hidden
        win.transient(self)
        if os.path.exists(ICON_PATH):
            win.after(250, lambda: win.winfo_exists() and win.iconbitmap(ICON_PATH))  # customtkinter sets its own at 200 ms
        win.bind("<Escape>", lambda e: win.destroy())

        def focus():
            if win.winfo_exists():
                win._shown = True
                if win.state() == "withdrawn":
                    win.deiconify()
                win.lift()
                win.focus_force()
                win.grab_set()
        win.after(150, focus)
        x, y = self.winfo_rootx() + self.winfo_width() // 3, self.winfo_rooty() + self.winfo_height() // 5
        win.geometry(f"+{x}+{y}")
        return win

    def _fx(self):
        """Settings in use by the target being edited."""
        return self.cfg["overrides"].get(self.target, self.cfg["global"])

    # --- Layout ---
    def _build(self):
        self.pictures, self.switch_pictures = [], {}
        # Fixed 2:3 columns, so that long text cannot push one of them wider
        self.grid_columnconfigure(0, weight=2, uniform="cols")
        self.grid_columnconfigure(1, weight=3, uniform="cols")
        self.grid_rowconfigure(2, weight=1)
        self._build_header()
        self._build_light_bar()
        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=2, column=0, sticky="nsew", padx=(24, 7), pady=(14, 22))
        self._build_scenes(left)
        self._build_devices(left)
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=2, column=1, sticky="nsew", padx=(7, 24), pady=(14, 22))
        self._build_effects(right)
        self._build_profiles(right)
        self._render_devices()
        self._show_status()
        self._update_shuffle_info()

    def _rebuild(self):
        """Draw the whole window again, after a language change."""
        profile = self.profile_var.get()
        for child in self.winfo_children():
            child.destroy()
        self._build()
        if profile in self.cfg["profiles"]:
            self.profile_var.set(profile)

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=24, pady=(16, 12))
        ctk.CTkLabel(header, text="", image=self._picture(lights.ring(self._px(34)))).pack(side="left")
        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left", padx=(14, 0))
        name = ctk.CTkFrame(titles, fg_color="transparent")
        name.pack(anchor="w")
        self._label(name, "RGB Hub", 19, weight="bold", height=24).pack(side="left")
        self._label(name, APP_VERSION, 11, "faint", height=24).pack(side="left", padx=(8, 0), pady=(4, 0))
        self.update_btn = self._button(name, "", lambda: self.events.put(("update_page", None)), "accent", 11, width=60,
                                       height=22, corner_radius=11)
        self._paint_update()
        status = ctk.CTkFrame(titles, fg_color="transparent")
        status.pack(anchor="w")
        self.status_dot = self._label(status, "●", 9, height=18)
        self.status_dot.pack(side="left", padx=(0, 6))
        self.status_text = self._label(status, "", 12, "muted", height=18)
        self.status_text.pack(side="left")

        self._icon_button(header, "settings", self._settings_dialog).pack(side="right")
        self.theme_btn = self._icon_button(header, "moon", self._toggle_theme)
        self.theme_btn.pack(side="right", padx=2)
        self._paint_theme()
        self.scan_btn = self._icon_button(header, "rescan", self._rescan)
        self.scan_btn.pack(side="right")
        self._paint_scan()
        self.power_btn = self._button(header, "", self._toggle_power, width=112, height=38, corner_radius=19)
        self.power_btn.pack(side="right", padx=(0, 12))
        from studio_ui import center
        self._button(header, t("studio"), lambda: center(self), width=112, height=36).pack(side="right", padx=8)
        self._paint_power()

    def _paint_update(self):
        if self.background.update:
            self.update_btn.configure(text=t("update.button", version=self.background.update))
            self.update_btn.pack(side="left", padx=(12, 0), pady=(3, 0))
        else:
            self.update_btn.pack_forget()

    def _build_light_bar(self):
        """The current light, across the whole window."""
        card = self._card(self)
        card.grid(row=1, column=0, columnspan=2, sticky="ew", padx=24)
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=22, pady=(16, 0))
        self._button(head, t("fx.random_once"), self._randomize, "accent", width=104, height=34,
                     corner_radius=17).pack(side="right")
        self.follow_btn = self._button(head, t("fx.follow_all"), self._reset_override, width=120, height=34, corner_radius=17)
        titles = ctk.CTkFrame(head, fg_color="transparent")  # of its own, or the second button would move below it
        titles.pack(side="left")
        self.target_label = self._label(titles, "", 20, weight="bold", height=28, anchor="w")
        self.target_label.pack(anchor="w")
        self.effect_desc = self._label(titles, "", 13, "muted", height=20, anchor="w")
        self.effect_desc.pack(anchor="w")
        self.preview = tk.Label(card, bd=0, highlightthickness=0, bg=self._apply_appearance_mode(C["card"]))
        self.preview.pack(fill="x", padx=self._px(10), pady=(0, self._px(8)))
        # Drawn at half the size: a glow has no fine detail, and this takes a quarter of the time
        self.preview_small, self.preview_image = tk.PhotoImage(master=self), tk.PhotoImage(master=self, height=self._px(64))
        self.preview.configure(image=self.preview_image)
        self.preview_shown = None

    def _build_scenes(self, parent):
        card = self._card(parent, t("scenes"))
        card.pack(fill="x")
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(0, 12))
        for i, (key, fx) in enumerate(SCENES.items()):
            self._button(row, t("scene." + key), lambda key=key: self._apply_scene(key), size=12, width=60, height=58,
                         corner_radius=10, compound="top", border_spacing=6,
                         image=self._picture(lights.sample(fx, self._px(44), self._px(12)))
                         ).grid(row=0, column=i, sticky="ew", padx=4)
            row.grid_columnconfigure(i, weight=1, uniform="scene")

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=20)
        self.shuffle_var = tk.BooleanVar(value=self.cfg["shuffle"]["enabled"])
        self._switch(top, t("shuffle"), self.shuffle_var, self._toggle_shuffle).pack(side="left")
        self.shuffle_info = self._label(top, "", 12, "muted")
        self.shuffle_info.pack(side="right")
        tabs = Tabs(card, [(s, t(f"interval.{s}")) for s in SHUFFLE_INTERVALS], self._set_shuffle_interval,
                    self.font(12), height=30)
        tabs.pack(fill="x", padx=20, pady=(6, 16))
        self.interval_tabs = tabs
        tabs.select(self.cfg["shuffle"]["interval"])

    def _build_devices(self, parent):
        card = self._card(parent, t("devices"))
        card.pack(fill="both", expand=True, pady=(14, 0))
        self.dev_count = self._label(card.head, "", 12, "muted")
        self.dev_count.pack(side="right")
        self.dev_scroll = ctk.CTkScrollableFrame(card, fg_color="transparent", scrollbar_button_color=C["border"],
                                                 scrollbar_button_hover_color=C["faint"])
        self.dev_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 10))

    def _build_effects(self, parent):
        card = self._card(parent, t("effects"))
        card.pack(fill="x")
        self.target_hint = self._label(card.head, "", 12, "muted")
        self.target_hint.pack(side="right")

        self.category_tabs = Tabs(card, [(c, t("cat." + c)) for c in CATEGORIES], self._show_category,
                                  self.font(13), height=34)
        self.category_tabs.pack(fill="x", padx=20, pady=(0, 8))

        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=16)
        for col in range(4):
            grid.grid_columnconfigure(col, weight=1, uniform="fx")
        self.effect_btns = {
            key: self._button(grid, effect_name(key), lambda key=key: self._edit(effect=key), width=60, height=56,
                              corner_radius=10, border_width=2, border_color=C["row"], compound="top", border_spacing=5,
                              image=self._picture(lights.sample({"effect": key}, self._px(84), self._px(10))))
            for key in EFFECTS}
        self._show_category(self._category)

        self.color_rows = {key: self._build_color_row(card, key) for key in ("color1", "color2")}

        self.sliders = {}
        for key in ("brightness", "speed", "color_speed"):
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=(6, 0))
            name = self._label(row, t(key), width=76, anchor="w")
            name.pack(side="left")
            slider = ctk.CTkSlider(row, from_=0, to=100, number_of_steps=100, height=16, fg_color=C["row_hover"],
                                   button_hover_color=C["accent_hover"],
                                   command=lambda v, key=key: self._edit(from_slider=True, **{key: round(v)}))
            slider.pack(side="left", fill="x", expand=True, padx=(4, 10))
            value = self._label(row, "", color="muted", width=46, anchor="e")
            value.pack(side="left")
            self.sliders[key] = (name, slider, value)

        self.reverse_var = tk.BooleanVar()
        self.reverse_sw = self._switch(card, t("reverse"), self.reverse_var,
                                       lambda: self._edit(reverse=self.reverse_var.get()))
        self.reverse_sw.pack(anchor="w", padx=20, pady=(10, 16))

    def _build_color_row(self, card, key):
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(10 if key == "color1" else 4, 0))
        name = self._label(row, t(key), width=50, anchor="w")
        name.pack(side="left")
        chip = ctk.CTkButton(row, text="", width=52, height=30, corner_radius=8, border_width=2,
                             border_color=C["border"], command=lambda: self._pick_color(key))
        chip.pack(side="left", padx=(4, 8))
        value = ctk.CTkLabel(row, text="", width=62, anchor="w", font=ctk.CTkFont("Consolas", 12))
        value.pack(side="left")
        dice = self._icon_button(row, "shuffle", lambda: self._random_color(key), 14, width=30, height=28, corner_radius=8)
        dice.pack(side="left", padx=(0, 6))
        swatches = []
        for c in SWATCHES:
            # A thin outline keeps the white swatch visible on a white card
            b = ctk.CTkButton(row, text="", width=22, height=22, corner_radius=11, border_width=1,
                              border_color=C["border"], command=lambda c=c: self._edit(**{key: c}))
            b.pack(side="left", padx=3)
            swatches.append(b)
        mode = Tabs(row, [(m, t("mode." + m)) for m in COLOR_MODES], lambda m: self._edit(**{f"{key}_mode": m}),
                    self.font(12), width=150, height=28)
        mode.pack(side="right")
        return name, chip, value, swatches, dice, mode

    def _show_category(self, cat):
        self._category = cat
        self.category_tabs.select(cat)
        for b in self.effect_btns.values():
            b.grid_forget()
        for i, key in enumerate(CATEGORIES[cat]):
            self.effect_btns[key].grid(row=i // 4, column=i % 4, sticky="ew", padx=4, pady=4)

    def _build_profiles(self, parent):
        card = self._card(parent, t("profiles"))
        card.pack(fill="both", expand=True, pady=(14, 0))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20)
        self.profile_var = tk.StringVar()
        self.profile_menu = ctk.CTkOptionMenu(
            row, variable=self.profile_var, values=[""], width=260, height=32, dynamic_resizing=False, corner_radius=8, fg_color=C["row"],
            button_color=C["row_hover"], button_hover_color=C["border"], text_color=C["text"],
            dropdown_fg_color=C["card"], dropdown_hover_color=C["row_hover"], dropdown_text_color=C["text"],
            font=self.font(13), dropdown_font=self.font(13))
        self.profile_menu.pack(side="left")
        self._button(row, t("profiles.delete"), self._delete_profile, "danger").pack(side="right")
        self._button(row, t("profiles.save"), self._save_profile, "accent").pack(side="right", padx=8)
        self._button(row, t("profiles.load"), self._load_profile).pack(side="right")
        self._refresh_profiles()

        self.autostart_var = tk.BooleanVar()
        self._switch(card, t("autostart"), self.autostart_var, self._toggle_autostart).pack(anchor="w", padx=20, pady=(14, 4))
        self.autostart_hint = self._label(card, "", 12, "busy", anchor="w")
        self.autostart_hint.pack(fill="x", padx=20, pady=(0, 10))
        self._paint_autostart()

    # --- Settings window ---
    def _settings_dialog(self):
        win = self._dialog(t("settings"))

        def section(title):
            self._label(win, title, 13, weight="bold").pack(anchor="w", padx=24, pady=(18, 6))

        section(t("settings.language"))
        lang = Tabs(win, list(i18n.LANGUAGES.items()), lambda k: self.after(10, self._set_language, k), self.font(13),
                    width=380, height=34)
        lang.pack(fill="x", padx=24)
        lang.select(self.cfg["language"] or i18n.system_language())

        section(t("settings.theme"))
        theme = Tabs(win, [(k, t("theme." + k)) for k in THEMES], self._set_theme, self.font(13), height=34)
        theme.pack(fill="x", padx=24)
        theme.select(self.cfg["theme"])

        for key, hint, command in (("close_to_tray", "settings.tray", self._persist_soon),
                                   ("lock_off", "settings.lock", self._persist_soon),
                                   ("update_check", "settings.update", self._update_check_changed),
                                   ("ignore_nzxt", "settings.nzxt", self._nzxt_changed)):
            var = tk.BooleanVar(value=self.cfg[key])

            def changed(key=key, var=var, command=command):
                self.cfg[key] = var.get()
                command()
            self._switch(win, t(hint), var, changed).pack(anchor="w", padx=24, pady=(18, 0))
            self._label(win, t(hint + "_hint"), 12, "muted", height=18).pack(anchor="w", padx=(70, 24))

        foot = ctk.CTkFrame(win, fg_color="transparent")
        foot.pack(fill="x", padx=24, pady=(24, 20))
        self._label(foot, t("settings.about", version=APP_VERSION), 11, "muted").pack(side="left")
        self._button(foot, t("close"), win.destroy, "accent", width=84).pack(side="right", padx=(8, 0))
        self._button(foot, t("diagnostics"), self._copy_diagnostics, size=12, width=110).pack(side="right", padx=(20, 0))

    def _copy_diagnostics(self):
        """For problem reports. Goes to the clipboard only; names of folders in the user's home are left out."""
        lines = [f"RGB Hub {APP_VERSION}, Windows {platform.version()}, administrator: {eng.is_admin()}, "
                 f"scaling: {self._get_widget_scaling():.2f}"]
        lines += [f"- {d['type']}: {d['name']}, {d['leds']} LEDs, zones {d['zones']}" for d in self.devices or []]
        lines += [f"{when} {text}" for when, text in self.background.history]
        self.clipboard_clear()
        self.clipboard_append("\n".join(lines).replace(os.path.expanduser("~"), "~"))
        self._set_status("ok", "st.diagnostics")

    def _set_language(self, lang):
        self.cfg["language"] = lang
        i18n.set_language(lang)
        self._persist_soon()
        self.curtain.close(self._windows())
        try:
            self._rebuild()
            self._settings_dialog()
        finally:
            self.after(300, self.curtain.open)  # customtkinter needs a moment to show the new settings window

    def _set_theme(self, theme):
        self.cfg["theme"] = theme
        ctk.set_appearance_mode(theme)
        self._persist_soon()

    def _toggle_theme(self):
        self._set_theme("light" if ctk.get_appearance_mode() == "Dark" else "dark")

    def _paint_theme(self):
        self.theme_btn.configure(text=ICONS["sun" if ctk.get_appearance_mode() == "Dark" else "moon"])

    def _set_appearance_mode(self, mode_string):
        """Called by customtkinter for every change, including when Windows itself switches. The window is
        the first to be told; its widgets follow before anything scheduled here runs."""
        self._close_curtain()
        super()._set_appearance_mode(mode_string)
        if hasattr(self, "preview"):
            self.preview.configure(bg=self._apply_appearance_mode(C["card"]))
            self._show_light()
            self._paint_theme()

    def _windows_set_titlebar_color(self, color_mode):
        if self._window_exists:
            set_title_bar(self, color_mode.lower() == "dark")
        else:
            super()._windows_set_titlebar_color(color_mode)

    def _close_curtain(self):
        """Hide the drawing until everything that is about to change has been drawn."""
        self.curtain.close(self._windows())
        self.after(1, self.curtain.open)

    def _windows(self):
        return [self] + [c for c in self.winfo_children() if isinstance(c, tk.Toplevel)]

    def _update_check_changed(self):
        self.background.update, self.background.update_next = None, 0  # asks at once when it was turned on
        self._paint_update()
        self._persist_soon()

    def _nzxt_changed(self):
        self._push()
        self._set_status("busy", "st.nzxt")
        self._rescan()

    # --- Device list ---
    def _render_devices(self):
        for w in self.dev_scroll.winfo_children():
            w.destroy()
        self.device_vars, self.dev_rows = {}, {}
        if self.devices is None:
            self._label(self.dev_scroll, t("devices.waiting"), color="muted").pack(pady=30)
            self._refresh()
            return
        if self.target not in {d["key"] for d in self.devices}:
            self.target = None

        rows = [{"key": None}] + self.devices  # None: all devices
        for d in rows:
            key = d["key"]
            row = ctk.CTkFrame(self.dev_scroll, fg_color=C["row"], corner_radius=10, border_width=2, border_color=C["row"])
            row.pack(fill="x", pady=2)
            row.grid_columnconfigure(0, weight=1)
            self._label(row, key or t("devices.all"), 13, weight="bold", anchor="w", justify="left", height=20,
                        wraplength=290).grid(row=0, column=0, sticky="w", padx=(14, 4), pady=(6, 0))
            sub = self._label(row, "", 11, "muted", anchor="w", height=16)
            sub.grid(row=1, column=0, sticky="w", padx=(14, 4), pady=(0, 7))
            if d.get("zones"):
                self._button(row, t("device.led_button"), lambda d=d: self._zone_dialog(d), "bare", 12, width=46,
                             height=28).grid(row=0, column=1, rowspan=2)
            if key:
                var = self.device_vars[key] = tk.BooleanVar(value=key not in self.cfg["disabled"])
                self._switch(row, "", var, self._on_device_toggle).grid(row=0, column=2, rowspan=2, padx=(8, 14))
            self._make_clickable(row, key)
            self.dev_rows[key] = (row, sub)
        self._refresh()

    def _make_clickable(self, row, key):
        for w in [row] + [c for c in row.winfo_children() if isinstance(c, ctk.CTkLabel)]:
            w.bind("<Button-1>", lambda e: self._select_target(key))
            try:
                w.configure(cursor="hand2")
            except (ValueError, tk.TclError):
                pass

    def _refresh_device_rows(self):
        devices = self.devices or []
        self.dev_count.configure(text=t("devices.count", count=len(devices), leds=sum(d["leds"] for d in devices))
                                 if devices else "")
        for key, (row, _) in self.dev_rows.items():
            update_widget(row, border_color=C["accent" if key == self.target else "row"])
        if None in self.dev_rows:
            update_widget(self.dev_rows[None][1], text=effect_name(self.cfg["global"]["effect"]))
        for d in devices:
            key = d["key"]
            if key in self.cfg["disabled"]:
                mode, color = t("device.ignored"), "faint"
            elif key in self.cfg["overrides"]:
                mode, color = t("device.own", name=effect_name(self.cfg["overrides"][key]["effect"])), "text"
            else:
                mode, color = t("device.follow"), "muted"
            update_widget(self.dev_rows[key][1], text=t("device.leds", leds=d["leds"], mode=mode,
                                                         type=t("type." + (d["type"] if d["type"] in DEVICE_TYPES else "other"))),
                          text_color=C[color])

    def _select_target(self, key):
        self.target = key
        self._refresh()

    def _on_device_toggle(self):
        absent = [k for k in self.cfg["disabled"] if k not in self.device_vars]  # unplugged devices stay remembered
        self.cfg["disabled"] = absent + [k for k, v in self.device_vars.items() if not v.get()]
        self._refresh_device_rows()
        self._push()

    def _zone_dialog(self, dev):
        win = self._dialog(t("zones.title"))
        self._label(win, dev["key"], 15, weight="bold").pack(anchor="w", padx=22, pady=(18, 2))
        hint = self._label(win, t("zones.hint"), 12, "muted")
        hint.pack(anchor="w", padx=22, pady=(0, 10))
        entries = {}
        for zone, n, most in dev["zones"]:
            row = ctk.CTkFrame(win, fg_color=C["row"], corner_radius=10)
            row.pack(fill="x", padx=22, pady=3)
            self._label(row, zone).pack(side="left", padx=12, pady=8)
            self._label(row, t("zones.max", max=most), 11, "muted").pack(side="right", padx=(6, 12))
            entry = ctk.CTkEntry(row, width=70, height=30, justify="center", fg_color=C["card"],
                                 border_color=C["border"], text_color=C["text"], font=self.font(13))
            entry.insert(0, str(n))
            entry.pack(side="right")
            entries[zone] = (entry, n, most)

        def apply():
            sizes, wrong = {}, []
            for zone, (entry, old, most) in entries.items():
                text = entry.get().strip()
                valid = text.isdecimal() and int(text) <= most
                entry.configure(border_color=C["border" if valid else "error"])
                if not valid:
                    wrong.append(entry)
                elif int(text) != old:
                    sizes[zone] = int(text)
            if wrong:
                hint.configure(text=t("zones.invalid"), text_color=C["error"])
                wrong[0].focus()
                return
            for zone, n in sizes.items():
                self.cfg["zone_sizes"][f"{dev['key']}|{zone}"] = n
            win.destroy()
            if sizes:
                self._push()
                threading.Thread(target=self.engine.resize_zones, args=(dev["key"], sizes), daemon=True).start()

        win.bind("<Return>", lambda e: apply())
        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=22, pady=(14, 18))
        self._button(btns, t("apply"), apply, "accent", width=90, height=34).pack(side="right")
        self._button(btns, t("cancel"), win.destroy, width=90, height=34).pack(side="right", padx=8)

    # --- Editing effects ---
    def _edit(self, from_slider=False, **changes):
        if any(self._fx().get(k) != v for k, v in changes.items()):
            if self.target is not None:  # only a real change gives a device its own effect
                self.cfg["overrides"].setdefault(self.target, dict(self.cfg["global"]))
            self._fx().update(changes)
        elif self.cfg["power"]:
            return
        if "effect" in changes:
            self.cfg["power"] = True  # choosing an effect means wanting light
            self._paint_power()
        self._refresh_fx_ui(sliders=not from_slider, jump=False)
        self._refresh_device_rows()
        self._push()

    def _replace_fx(self, fx, overrides):
        """Used by scenes and profiles."""
        self.cfg["global"], self.cfg["overrides"], self.cfg["power"] = fx, overrides, True
        self._paint_power()
        self._refresh()
        self._push()

    def _apply_scene(self, key):
        overrides, zones = {}, {}
        own = len(self.cfg["overrides"]) + len(self.cfg["zones"])
        if own:
            replace = messagebox.askyesnocancel(t("scene.own_title"), t("scene.own_ask", count=own),
                                                parent=self)
            if replace is None:
                return
            if not replace:
                overrides, zones = self.cfg["overrides"], self.cfg["zones"]
        self.target = None
        self.cfg["zones"] = zones
        self._replace_fx({**self.cfg["global"], "color1_mode": "fixed", "color2_mode": "fixed", **SCENES[key]}, overrides)
        self._set_status("ok", "st.scene", scene=key)

    def _random_color(self, key):
        """Picks one color. Leaves random mode, where the picked color would not be visible."""
        changes = {key: rgb_to_hex(hsv(random.random()))}
        if self._fx()[f"{key}_mode"] == "random":
            changes[f"{key}_mode"] = "fixed"
        self._edit(**changes)

    def _randomize(self):
        fx = random_fx(self._fx()["effect"])
        self._edit(**fx)
        self._refresh_fx_ui()  # jump to the tab of the new effect
        self._set_status("ok", "st.random", effect=fx["effect"])

    def _reset_override(self):
        self.cfg["overrides"].pop(self.target, None)
        self._refresh()
        self._push()

    def _pick_color(self, key):
        c = colorchooser.askcolor(color=self._fx()[key], title=t("color.pick"), parent=self)
        if c and c[1]:
            self._edit(**{key: c[1]})

    def _refresh(self):
        self._refresh_device_rows()
        self._refresh_fx_ui()

    def _refresh_fx_ui(self, sliders=True, jump=True):
        fx = self._fx()
        effect = fx["effect"]
        uses = EFFECTS[effect]
        own = self.target in self.cfg["overrides"]
        hint = "fx.hint_all" if self.target is None else "fx.hint_own" if own else "fx.hint_follow"
        update_widget(self.target_label, text=self.target or t("devices.all"))
        update_widget(self.target_hint, text=t(hint))
        if own:
            self.follow_btn.pack(side="right", padx=(0, 8))
        else:
            self.follow_btn.pack_forget()

        category = next(c for c, keys in CATEGORIES.items() if effect in keys)
        if jump and category != self._category:
            self._show_category(category)
        for key, b in self.effect_btns.items():
            on = key == effect
            update_widget(b, border_color=C["accent" if on else "row"], text_color=C["text" if on else "muted"])
        update_widget(self.effect_desc, text=t("fx.desc", name=effect_name(effect), desc=effect_desc(effect)))

        color_moves = False
        for key, flag in (("color1", "c1"), ("color2", "c2")):
            name, chip, value, swatches, dice, tabs = self.color_rows[key]
            used, mode = flag in uses, fx[f"{key}_mode"]
            color_moves |= used and mode != "fixed"
            pickable = used and mode != "random"  # a chosen color has no effect in random mode
            update_widget(name, text_color=C["text" if used else "faint"])
            chip_color = fx[key] if used else C["row"]
            update_widget(chip, state="normal" if pickable else "disabled", fg_color=chip_color, hover_color=chip_color)
            text = {"fixed": fx[key].upper(), "cycle": t("color.cycling"), "random": t("color.random")}[mode]
            update_widget(value, text=text if used else t("color.unused"), text_color=C["muted" if used else "faint"])
            update_widget(dice, state="normal" if used else "disabled")
            tabs.select(mode)
            update_widget(tabs, state="normal" if used else "disabled")
            for b, c in zip(swatches, SWATCHES):
                c = c if pickable else C["border"]
                update_widget(b, state="normal" if pickable else "disabled", fg_color=c, hover_color=c)

        for key, (name, slider, value) in self.sliders.items():
            used = {"brightness": True, "speed": "speed" in uses, "color_speed": color_moves}[key]
            update_widget(name, text_color=C["text" if used else "faint"])
            update_widget(slider, state="normal" if used else "disabled", button_color=C["accent" if used else "faint"],
                          progress_color=C["accent" if used else "border"])
            if sliders:
                slider.set(fx[key])
            update_widget(value, text=f"{fx[key]}%")

        self.reverse_var.set(fx["reverse"])
        self.reverse_sw.enable("dir" in uses)

    # --- Shuffle ---
    def _toggle_shuffle(self):
        self.cfg["shuffle"]["enabled"] = self.shuffle_var.get()
        self._restart_shuffle()

    def _set_shuffle_interval(self, seconds):
        self.cfg["shuffle"]["interval"] = seconds
        self._restart_shuffle()

    def _restart_shuffle(self):
        self.background.restart_shuffle()
        self._persist_soon()
        self._update_shuffle_info()

    def _shuffle_tick(self):
        """Only changes the effect of all devices; devices with their own effect keep it."""
        self.background.check_update_if_due()
        fx = self.background.shuffle_if_due()
        if fx:
            self._refresh_fx_ui(jump=self.target is None)
            self._refresh_device_rows()
            self._set_status("ok", "st.shuffled", effect=fx["effect"])
        self._update_shuffle_info()
        self.after(1000, self._shuffle_tick)

    def _update_shuffle_info(self):
        if not self.cfg["shuffle"]["enabled"]:
            text = t("shuffle.off")
        elif not self.cfg["power"]:
            text = t("shuffle.paused")
        else:
            left = max(0, int(self.background.shuffle_next - time.monotonic()))
            text = t("shuffle.next", time=f"{left // 60}:{left % 60:02d}")
        update_widget(self.shuffle_info, text=text)

    # --- Power, status, saving ---
    def _toggle_power(self):
        self.cfg["power"] = not self.cfg["power"]
        self._paint_power()
        self._push()

    def _paint_power(self):
        on = self.cfg["power"]
        update_widget(self.power_btn, text=t("power_on" if on else "power_off"), fg_color=C["accent" if on else "row_hover"],
                      hover_color=C["accent_hover" if on else "border"], text_color=C["on_accent" if on else "text"])

    def _set_status(self, level, key, **values):
        self._status = (level, key, values)
        self._show_status()

    def _show_status(self):
        level, key, values = self._status
        values = dict(values)
        if "effect" in values:
            values["name"] = effect_name(values["effect"])
        if "scene" in values:
            values["name"] = t("scene." + values["scene"])
        if "error" in values:
            error = str(values["error"])
            values["error"] = t(error) if error in i18n.STRINGS else error
        for k, v in values.items():
            if isinstance(v, str) and len(v) > MAX_STATUS_TEXT:
                values[k] = v[:MAX_STATUS_TEXT - 1] + "…"
        self.status_dot.configure(text_color=C[level])
        self.status_text.configure(text=t(key, **values))

    def _push(self):
        self.background.push()
        self._persist_soon()
        if self.background.automation.active:  # after the message of the action itself
            self.after_idle(self._show_automation)

    def _show_automation(self):
        if self.background.automation.active:
            self._set_status("busy", "st.auto_active", name=self.background.automation.active)

    def _persist_soon(self):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(400, self._persist)

    def _persist(self):
        if self._save_job:
            self.after_cancel(self._save_job)
            self._save_job = None
        try:
            eng.save_config(self.cfg)
        except OSError as e:
            self._set_status("error", "st.save_failed", error=e)

    def _rescan(self):
        if not self._scanning:
            self._scanning = True
            self._paint_scan()
            threading.Thread(target=self.engine.rescan, daemon=True).start()

    def _paint_scan(self):
        self.scan_btn.configure(state="disabled" if self._scanning else "normal")

    # --- Profiles ---
    def _refresh_profiles(self, selected=None):
        names = sorted(self.cfg["profiles"])
        self.profile_menu.configure(values=names or [t("profiles.none")])
        self.profile_var.set(selected or (names[0] if names else t("profiles.none")))

    def _save_profile(self):
        name = ctk.CTkInputDialog(text=t("profiles.name"), title=t("profiles.save_title"), fg_color=C["card"],
                                  text_color=C["text"], button_fg_color=C["accent"], button_text_color=C["on_accent"],
                                  button_hover_color=C["accent_hover"], font=self.font(13)).get_input()
        name = (name or "").strip()[:MAX_PROFILE_NAME].strip()
        if name and (name not in self.cfg["profiles"] or messagebox.askyesno(
                t("profiles.save_title"), t("profiles.overwrite_ask", name=name), parent=self)):
            self.cfg["profiles"][name] = copy.deepcopy({k: self.cfg[k] for k in ("global", "overrides", "zones")})
            self._persist()
            self._refresh_profiles(name)
            self._set_status("ok", "st.profile_saved", name=name)

    def _load_profile(self):
        name = self.profile_var.get()
        p = self.cfg["profiles"].get(name)
        if p:
            self.cfg["zones"] = copy.deepcopy(p.get("zones", {}))
            self._replace_fx(eng.clean_fx(p["global"]), {k: eng.clean_fx(v) for k, v in p["overrides"].items()})
            self._set_status("ok", "st.profile_loaded", name=name)

    def _delete_profile(self):
        name = self.profile_var.get()
        if name in self.cfg["profiles"] and messagebox.askyesno(
                t("profiles.delete_title"), t("profiles.delete_ask", name=name), parent=self):
            del self.cfg["profiles"][name]
            self._persist()
            self._refresh_profiles()

    # --- Start with Windows ---
    def _query_autostart(self, announce=False, desired=None):
        def work():
            answer = eng.autostart_command()
            if desired is not None:
                for delay in (0.5, 1, 2, 3):
                    if answer is not False and bool(answer) == desired:
                        break
                    time.sleep(delay)
                    answer = eng.autostart_command()
                if bool(answer) != desired:
                    answer = False
            if generation == self._task_generation:
                self.events.put(("autostart", (answer, announce)))
        generation = self._task_generation = getattr(self, "_task_generation", 0) + 1
        threading.Thread(target=work, daemon=True).start()

    def _paint_autostart(self):
        self.autostart_var.set(bool(self.autostart))
        if self.autostart is False:
            self.autostart_hint.configure(text=t("st.task_unknown"))
            return
        stale = self.autostart and os.path.normcase(self.autostart) != os.path.normcase(eng.launch_command()[0])
        self.autostart_hint.configure(text=t("autostart.stale") if stale else "")

    def _toggle_autostart(self):
        if eng.set_autostart(self.autostart_var.get()):
            self._set_status("busy", "st.autostart_busy")
            self._query_autostart(True, self.autostart_var.get())
        else:
            self._paint_autostart()
            messagebox.showwarning("RGB Hub", t("autostart.need_admin"), parent=self)

    # --- Events from other threads ---
    def _poll_events(self):
        try:
            while True:
                self._handle_event(*self.events.get_nowait())
        except queue.Empty:
            pass
        finally:  # also after an error, or the window would never hear from the engine again
            self.after(100, self._poll_events)

    def _handle_event(self, kind, payload):
        if self.background.note(kind, payload):
            return
        if kind == "status":
            level, key, values = payload
            self._set_status(level, key, **values)
        elif kind == "devices":
            if payload != self.devices:
                self.devices = payload
                self._close_curtain()
                self._render_devices()
        elif kind == "update":
            self._paint_update()
        elif kind == "scan_done":
            self._scanning = False
            self._paint_scan()
        elif kind == "autostart":
            self.autostart, announce = payload
            self._paint_autostart()
            if self.autostart is False:
                self._set_status("error", "st.task_unknown")
            elif announce:
                self._set_status("ok", "st.autostart_off" if self.autostart is None else "st.autostart_on")
        elif kind == "show":
            self._bring_to_front()
        elif kind == "power":
            self._toggle_power()
        elif kind == "random":
            self.target = None
            self._randomize()
            self._refresh_device_rows()
        elif kind == "quit":
            self.after_idle(self._quit)

    # --- Window and tray ---
    def _bring_to_front(self):
        if self.state() == "withdrawn":
            self.deiconify()
            if self._maximized:
                self.state("zoomed")
        elif self.state() == "iconic":
            self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(300, lambda: self.attributes("-topmost", False))
        self.focus_force()

    def _hide(self):
        if self.cfg["close_to_tray"] and self.tray.visible:
            self._maximized = self.state() == "zoomed"
            self.withdraw()
        else:
            self.iconify()

    def _on_close(self):
        if self.cfg["close_to_tray"]:
            self._hide()
        else:
            self._quit()

    def _quit(self):
        if self._save_job:
            self._persist()
        self.background.stop()
        self.destroy()

    # --- Preview ---
    def _show_light(self, now=None):
        fx, dark = self._fx(), [(0, 0, 0)] * lights.BAR_LEDS
        colors = compute_colors(fx, lights.BAR_LEDS, now or time.monotonic()) if self.cfg["power"] else dark
        width = self.preview.winfo_width() // 2
        look = (colors, width, ctk.get_appearance_mode())
        if look == self.preview_shown or width < 50:
            return
        self.preview_shown = look
        card, track = (hex_to_rgb(self._apply_appearance_mode(C[c])) for c in ("card", "row_hover"))
        self.preview_small.configure(format="ppm", data=lights.bar(colors, width, self._px(64) // 2, card, track))
        self.tk.call(self.preview_image, "copy", self.preview_small, "-zoom", 2, 2)

    def _draw_preview(self):
        if not self.winfo_viewable():  # hidden or minimized: nothing to draw
            self.after(300, self._draw_preview)
            return
        fx, now = self._fx(), time.monotonic()
        self._show_light(now)
        # A cycling or random color is shown live in its chip
        for key, flag in (("color1", "c1"), ("color2", "c2")):
            if flag in EFFECTS[fx["effect"]] and fx[f"{key}_mode"] != "fixed":
                c = rgb_to_hex(resolve_color(fx, key, now))
                update_widget(self.color_rows[key][1], fg_color=c, hover_color=c)
        self.after(50, self._draw_preview)

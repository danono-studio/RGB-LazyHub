"""RGB Hub control center. All Tk calls stay on the window thread."""
import datetime
import json
import time
import tkinter as tk
from tkinter import filedialog, messagebox, colorchooser
from pathlib import Path

import customtkinter as ctk
import engine as eng
import studio
from effects import EFFECTS, compute_colors
from i18n import _pick, effect_name, t


def center(app):
    from window import C, Tabs  # that module opens this one
    c, bg = app.cfg, app.background
    w = app._dialog(t("studio"), resizable=True)
    w.geometry("680x530")
    w.minsize(560, 400)

    def tr(zh, en):
        return _pick((zh, en))

    def label(parent, text, size=14, **kwargs):
        item = ctk.CTkLabel(parent, text=text, font=app.font(size), text_color=C["text"],
                            anchor="w", justify="left", **kwargs)
        item.pack(fill="x", padx=12, pady=5)
        return item

    def row(parent):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=8, pady=5)
        return f

    def btn(parent, text, action):
        b = app._button(parent, text, action, width=100)
        b.pack(side="left", padx=4)
        return b

    def menu(parent, values, action=None, width=200):
        m = ctk.CTkOptionMenu(parent, values=values or ["—"], font=app.font(13), dropdown_font=app.font(13),
                              width=width, height=32, corner_radius=8, dynamic_resizing=False, command=action,
                              fg_color=C["row"], button_color=C["row_hover"], button_hover_color=C["border"],
                              text_color=C["text"], dropdown_fg_color=C["card"], dropdown_hover_color=C["row_hover"],
                              dropdown_text_color=C["text"])
        m.pack(side="left", padx=4)
        return m

    def refresh():
        bg.automation.changed(c)
        app._push()
        app._refresh_profiles()
        app._refresh()
        app._paint_power()

    def warning(msg):
        messagebox.showwarning(t("studio"), msg, parent=w)

    def health(p):
        label(p, tr("背景服務與裝置", "Services and devices"), 19)
        info = label(p, "")
        devices = ctk.CTkTextbox(p, height=165, font=app.font(13), fg_color=C["row"], text_color=C["text"])
        devices.pack(fill="x", padx=12, pady=6)
        label(p, tr("時間代表最後一次成功送出指令，無法確認實際亮燈。", "Times show successful sends. Physical lighting is not verified."), 12)
        f = row(p)
        mode = menu(f, ["15 FPS", "30 FPS", "60 FPS"], lambda v: speed(v), 120)
        mode.set(str(c["fps"]) + " FPS")

        def speed(v):
            c["fps"] = int(v.split()[0])
            app._push()

        btn(f, tr("重新掃描", "Rescan"), app._rescan)
        btn(f, tr("開啟發行頁", "Releases"), lambda: bg.events.put(("update_page", None)))
        label(p, tr("動畫上限可調整，靜態燈效自動節能。", "Animation limit. Static lighting saves power automatically."), 12)

        def tick():
            e = bg.engine
            live = bool(getattr(e, "client", None))
            unknown = tr("未知", "Unknown")
            checked = c["update_checked"]
            stamp = time.strftime("%m/%d %H:%M", time.localtime(checked)) if checked else unknown
            if not c["update_check"]:
                stamp = tr("已停用", "Disabled")
            info.configure(text="OpenRGB   " + (tr("已連線", "Connected") if live else tr("未連線", "Disconnected"))
                           + "      " + tr("上次更新檢查   ", "Last update check   ") + stamp
                           + "\n" + tr("權限   ", "Access   ") + (tr("管理員", "Administrator") if eng.is_admin() else tr("一般", "Standard"))
                           + "      " + tr("自動場景   ", "Automatic profile   ") + (bg.automation.active or "—"))
            lines = []
            for d in app.devices or []:
                key = d["key"]
                at = getattr(e, "health", {}).get(key)
                state = time.strftime("%H:%M:%S", time.localtime(at)) if live and at else unknown
                if key in c["disabled"]:
                    state = tr("已停用", "Disabled")
                lines.append(f'{state}    {d["leds"]} LED    {key}')
            if c["ignore_nzxt"]:
                lines.append("NZXT    " + tr("已忽略", "Ignored"))
            devices.configure(state="normal")
            devices.delete("1.0", "end")
            devices.insert("1.0", "\n".join(lines))
            devices.configure(state="disabled")
            p.after(1000, tick)
        tick()

    def rules(p):
        label(p, tr("時段與前景遊戲", "Schedules and foreground games"), 19)
        label(p, tr("先在主畫面儲存設定檔。遊戲優先，同類依清單順序套用。\n結束後自動還原。手動編輯前可先暫停。", "Save a profile first. Games take priority, then the first matching rule.\nPrevious lighting returns automatically. Pause before editing."), 13)
        f = row(p)
        profile = menu(f, sorted(c["profiles"]), width=240)
        pause = tk.BooleanVar(w, c["paused"])

        def toggle():
            c["paused"] = pause.get()
            refresh()
        app._switch(f, tr("暫停自動化", "Pause automation"), pause, toggle).pack(side="left", padx=16)

        def add(game=False):
            name = profile.get()
            if name not in c["profiles"]:
                return warning(tr("請先儲存設定檔", "Save a profile first"))
            if len(c["rules"]) >= 100:
                return warning(tr("最多 100 條規則", "Maximum 100 rules"))
            if game:
                path = filedialog.askopenfilename(parent=w, filetypes=[("Application", "*.exe")])
                if not path:
                    return
                r = dict(exe=path, profile=name)
            else:
                r = dict(start=a.get().strip(), end=b.get().strip(), profile=name)
            if not studio.valid_rule(r):
                return warning(tr("請輸入兩個不同的 24 小時時間，例如 22:00 和 07:00", "Use two different 24-hour times, e.g. 22:00 and 07:00"))
            if r not in c["rules"]:
                c["rules"].append(r)
                refresh()
                draw()

        f = row(p)
        a, b = [ctk.CTkEntry(f, width=80, font=app.font(13), justify="center", fg_color=C["row"],
                             border_color=C["border"], text_color=C["text"]) for _ in range(2)]
        for box, value in [(a, "22:00"), (b, "07:00")]:
            box.insert(0, value)
            box.pack(side="left", padx=4)
        btn(f, tr("新增時段", "Add time"), add)
        btn(f, tr("選擇遊戲 EXE", "Add game EXE"), lambda: add(True))
        listing = ctk.CTkScrollableFrame(p, height=180, fg_color=C["bg"])
        listing.pack(fill="both", expand=True, padx=10, pady=8)

        def remove(r):
            c["rules"].remove(r)
            refresh()
            draw()

        def draw():
            for child in listing.winfo_children():
                child.destroy()
            for r in c["rules"]:
                line = row(listing)
                btn(line, tr("移除", "Remove"), lambda r=r: remove(r))
                title = Path(r["exe"]).name if "exe" in r else r["start"]+" – "+r["end"]
                label(line, title+"   →   "+r["profile"], 13, wraplength=340)
        draw()

    def backup(p):
        label(p, tr("燈效備份與還原", "Back up and restore lighting"), 19)
        label(p, tr("包含個別裝置、分區、設定檔、輪播、電源、效能與自動規則。\n備份含遊戲路徑，分享前請留意個人資訊。\n保留本機語言、開機選項、燈數與 NZXT 偏好。", "Includes per-device effects, zones, profiles, shuffle, power, FPS and rules.\nGame paths can contain personal information. Review before sharing.\nLocal language, startup, LED counts and NZXT preferences are preserved."), 13)
        result = label(p, "", 13, wraplength=480)

        def transfer(load):
            try:
                opts = dict(parent=w, filetypes=[("RGB Hub JSON", "*.json")])
                if not load:
                    target = filedialog.asksaveasfilename(**opts, defaultextension=".json", initialfile="RGB-Hub-2.json")
                    if target:
                        path = Path(target)
                        if path.resolve() == Path(eng.CONFIG_PATH).resolve():
                            return warning(tr("請另選檔案", "Choose a different file"))
                        eng.write_json(target, json.loads(studio.export(c)), 2)
                        result.configure(text=target)
                    return
                src = filedialog.askopenfilename(**opts)
                if not src:
                    return
                if Path(src).stat().st_size > 4_000_000:
                    raise ValueError("4 MB")
                new = studio.restore(Path(src).read_text(encoding="utf-8-sig"), c, eng.normalize)
                diff = [k for k in studio.PORTABLE if c[k] != new[k]]
                names = set(new["overrides"]) - {d["key"] for d in app.devices or []}
                msg = tr("將取代下列設定", "Replace these settings") + "\n" + ", ".join(diff)
                msg += "\n" + tr("未連線的個別裝置", "Unmatched devices") + "  " + ", ".join(sorted(names))[:160]
                msg += "\n" + tr("會先備份目前設定。立即套用？", "Save a recovery copy and apply now?")
                if not diff:
                    return result.configure(text=tr("設定相同", "No changes"))
                if not messagebox.askyesno(t("studio"), msg, parent=w):
                    return
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                recovery = Path(eng.DATA_DIR) / ("before-import-" + stamp + ".json")
                eng.write_json(str(recovery), json.loads(studio.export(c)), 2)
                eng.save_config(new)
                c.update(new)
                bg.restart_shuffle()
                app.shuffle_var.set(c["shuffle"]["enabled"])
                app.interval_tabs.select(c["shuffle"]["interval"])
                app.target = None
                app._render_devices()
                refresh()
                result.configure(text=tr("已還原。回復用備份 ", "Restored. Recovery file ") + str(recovery))
            except (OSError, ValueError, KeyError, TypeError, RecursionError) as err:
                warning(tr("讀寫失敗或格式錯誤 ", "Transfer failed or invalid file ") + str(err)[:140])

        f = row(p)
        btn(f, tr("匯出 JSON", "Export JSON"), lambda: transfer(False))
        btn(f, tr("匯入預覽", "Preview import"), lambda: transfer(True))

    def zones(p):
        label(p, tr("分區燈效", "Zone lighting"), 19)
        parts = {d["key"] + "|" + name: (d["key"] + " · " + name + f"   ({n} LED)", n)
                 for d in app.devices or [] for name, _, n in d.get("parts", [])}
        if not parts:
            label(p, tr("沒有可編輯的 LED 分區。請先掃描並確認燈數。", "No editable zones. Check LED counts and rescan."))
            return
        keys = list(parts)
        names = [parts[k][0] for k in keys]
        effects = {effect_name(k): k for k in EFFECTS}
        f = row(p)
        target = menu(f, names, lambda _: load(), 460)
        f = row(p)
        effect = menu(f, list(effects), width=160)
        colors = {}

        def pick(k):
            value = colorchooser.askcolor(colors[k], parent=w)[1]
            if value:
                colors[k] = value
                paint(k)

        def paint(k):
            light = sum(w * int(colors[k][i:i + 2], 16) for w, i in ((299, 1), (587, 3), (114, 5))) > 140000
            buttons[k].configure(fg_color=colors[k], hover_color=colors[k], text_color="#121214" if light else "#ffffff")
        buttons = {k: btn(f, title, lambda k=k: pick(k)) for k, title in
                   [("color1", tr("主色", "Primary")), ("color2", tr("副色", "Secondary"))]}
        sliders = {}
        for k, title in [("brightness", tr("亮度", "Brightness")), ("speed", tr("速度", "Speed"))]:
            f = row(p)
            ctk.CTkLabel(f, text=title, width=60, anchor="w", font=app.font(13), text_color=C["text"]).pack(side="left", padx=4)
            sliders[k] = ctk.CTkSlider(f, from_=0, to=100, number_of_steps=100, width=310, height=16, fg_color=C["row_hover"],
                                       progress_color=C["accent"], button_color=C["accent"],
                                       button_hover_color=C["accent_hover"])
            sliders[k].pack(side="left")
        reverse = tk.BooleanVar(w)
        app._switch(p, tr("反向", "Reverse"), reverse, lambda: None).pack(anchor="w", padx=15)
        canvas = tk.Canvas(p, height=38, highlightthickness=0, bg="#171b26")
        canvas.pack(fill="x", padx=14, pady=12)
        state = label(p, "", 12)

        def key():
            return keys[names.index(target.get())]

        def load():
            raw = key()
            device = raw.rsplit("|", 1)[0]
            fx = c["zones"].get(raw, c["overrides"].get(device, c["global"]))
            effect.set(effect_name(fx["effect"]))
            for k in buttons:
                colors[k] = fx[k]
                paint(k)
            for k, slider in sliders.items():
                slider.set(fx[k])
            reverse.set(fx["reverse"])
            state.configure(text=tr("獨立分區", "Custom zone") if raw in c["zones"] else tr("跟隨裝置", "Following device"))

        def value():
            return eng.clean_fx(dict(colors, effect=effects[effect.get()], reverse=reverse.get(),
                                     **{k: int(s.get()) for k, s in sliders.items()}))

        def preview():
            n = min(60, parts[key()][1])
            fx = value()
            canvas.delete("all")
            width = canvas.winfo_width() / n
            # Keep flashing patterns still in preview.
            when = 0 if fx["effect"] in ("strobe", "police", "lightning") else time.monotonic()
            for i, rgb in enumerate(compute_colors(fx, n, when, seed=0)):
                canvas.create_rectangle(i*width, 0, (i+1)*width, 38, fill="#%02x%02x%02x" % tuple(rgb), outline="")
            p.after(90, preview)

        def apply(reset):
            if reset:
                c["zones"].pop(key(), None)
            else:
                c["zones"][key()] = value()
            app._push()
            load()
        f = row(p)
        btn(f, tr("套用分區", "Apply zone"), lambda: apply(False))
        btn(f, tr("跟隨裝置", "Follow device"), lambda: apply(True))
        load()
        preview()

    pages = {tr("健康與效能", "Health"): health, tr("自動化", "Automation"): rules,
             tr("分區", "Zones"): zones, tr("備份", "Backup"): backup}
    main = ctk.CTkFrame(w, fg_color="transparent")

    def switch(tab):
        for child in main.winfo_children():
            child.destroy()
        panel = ctk.CTkFrame(main, fg_color="transparent")
        panel.pack(fill="both", expand=True)
        pages[tab](panel)

    tabs = Tabs(w, [(name, name) for name in pages], switch, app.font(14), height=36)
    tabs.pack(fill="x", padx=22, pady=(20, 8))
    main.pack(fill="both", expand=True, padx=15, pady=6)
    tabs.select(next(iter(pages)))
    switch(tabs.get())
    return w, switch, list(pages)



def check_ui():
    import i18n
    from background import Background
    from window import App
    eng.load_config = lambda: eng.normalize({"update_check": False})
    eng.save_config = lambda cfg: None
    eng.autostart_command = lambda: None
    bg = Background()
    app = App(bg, start_hidden=True)
    app.devices = [{"key":"Preview", "parts":[("0:Preview", 0, 12)], "leds":12}]
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)
    try:
        for lang in ("en", "zh", "cn"):
            i18n.set_language(lang)
            win, switch, pages = center(app)
            for page in pages:
                switch(page)
                app.update_idletasks()
            win.destroy()
    finally:
        app.destroy()
    if errors:
        raise RuntimeError(errors)

"""Interface text in Traditional Chinese, Simplified Chinese and English.

Every entry is key -> (zh, en). Simplified Chinese ("cn") is made from zh, see simplify(). Use t("key", name=value) to look one up.
"""
import ctypes
import functools

LANGUAGES = {"zh": "繁體中文", "cn": "简体中文", "en": "English"}
FONTS = {"zh": "Microsoft JhengHei UI", "cn": "Microsoft YaHei UI", "en": "Segoe UI"}

STRINGS = {
    # Header
    "power_on": ("已開燈", "Lights on"),
    "power_off": ("已關燈", "Lights off"),

    # Status
    "st.starting": ("啟動中…", "Starting…"),
    "st.launching": ("啟動 OpenRGB 伺服器…", "Starting the OpenRGB server…"),
    "st.connecting": ("連線到 OpenRGB…", "Connecting to OpenRGB…"),
    "st.detecting": ("偵測裝置中…", "Detecting devices…"),
    "st.rescanning": ("重新掃描裝置中…", "Rescanning devices…"),
    "st.connected": ("已連線 · {count} 個裝置", "Connected · {count} devices"),
    "st.connected_no_admin": ("已連線 · {count} 個裝置（無管理員權限，記憶體可能無法控制）",
                              "Connected · {count} devices (no admin rights, RAM may be missing)"),
    "st.connect_failed": ("連線失敗：{error}（5 秒後重試）", "Connection failed: {error} (retrying in 5 s)"),
    "st.lost": ("連線中斷，重新連線中…", "Connection lost, reconnecting…"),
    "st.scan_failed": ("掃描失敗：{error}", "Scan failed: {error}"),
    "st.save_failed": ("無法儲存設定：{error}", "Could not save settings: {error}"),
    "st.scene": ("已套用情境：{name}", "Scene applied: {name}"),
    "st.random": ("隨機：{name}", "Random: {name}"),
    "st.shuffled": ("隨機輪播：{name}", "Shuffle: {name}"),
    "st.profile_saved": ("已儲存設定檔：{name}", "Profile saved: {name}"),
    "st.profile_loaded": ("已載入設定檔：{name}", "Profile loaded: {name}"),
    "st.autostart_busy": ("正在更新開機啟動設定…", "Updating the startup setting…"),
    "st.autostart_on": ("已設定開機自動啟動", "RGB Hub will start with Windows"),
    "st.page_failed": ("無法開啟更新頁，請查看診斷", "Page failed to open. See diagnostics"),
    "st.task_unknown": ("無法確認排程，請重試", "Task status unknown. Retry"),
    "st.auto_active": ("自動化正在使用「{name}」，你的變更會在它結束後生效",
                       "Automation is using “{name}”. Your change shows when it ends"),
    "studio": ("控制中心", "Control center"),
    "st.autostart_off": ("已取消開機自動啟動", "RGB Hub will not start with Windows"),
    "st.nzxt": ("已更新 NZXT 設定，重新掃描中…", "NZXT setting updated, rescanning…"),
    "err.no_openrgb": ("找不到 OpenRGB.exe", "OpenRGB.exe was not found"),
    "err.no_reply": ("OpenRGB 伺服器沒有回應", "The OpenRGB server did not respond"),
    "err.keeps_stopping": ("OpenRGB 一直停止，按右上角的 ⟳ 再試一次", "OpenRGB keeps stopping. Click ⟳ at the top right to try again"),
    "st.diagnostics": ("已複製診斷資訊，可以貼到問題回報", "Diagnostics copied, ready to paste into a report"),
    "err.not_connected": ("尚未連線到 OpenRGB", "Not connected to OpenRGB yet"),

    # Scenes and shuffle
    "scenes": ("快速情境", "Quick scenes"),
    "scene.game": ("遊戲", "Gaming"),
    "scene.work": ("工作", "Work"),
    "scene.relax": ("放鬆", "Relax"),
    "scene.night": ("夜間", "Night"),
    "scene.party": ("派對", "Party"),
    "scene.own_title": ("套用情境", "Apply scene"),
    "scene.own_ask": ("有 {count} 個裝置或分區使用專屬燈效，要一起換成這個情境嗎？\n\n是：全部裝置都換\n否：保留專屬燈效",
                      "{count} device(s) or zone(s) have their own effect. Replace those too?\n\nYes: change every device\nNo: keep their own effects"),
    "shuffle": ("自動隨機輪播", "Auto shuffle"),
    "shuffle.off": ("關閉", "Off"),
    "shuffle.paused": ("燈光關閉中，已暫停", "Paused, lights are off"),
    "shuffle.next": ("{time} 後換下一個", "Next in {time}"),
    "interval.30": ("30 秒", "30 sec"),
    "interval.60": ("1 分鐘", "1 min"),
    "interval.300": ("5 分鐘", "5 min"),
    "interval.600": ("10 分鐘", "10 min"),

    # Devices
    "devices": ("裝置", "Devices"),
    "devices.waiting": ("等待 OpenRGB…", "Waiting for OpenRGB…"),
    "devices.count": ("{count} 個裝置 · {leds} 顆 LED", "{count} devices · {leds} LEDs"),
    "devices.all": ("全部裝置", "All devices"),
    "device.leds": ("{type} · {leds} 顆 LED · {mode}", "{type} · {leds} LEDs · {mode}"),
    "device.own": ("專屬：{name}", "Own: {name}"),
    "device.follow": ("跟隨全部", "Follows all"),
    "device.ignored": ("不控制", "Not controlled"),
    "device.led_button": ("燈數", "LEDs"),
    "type.GPU": ("顯示卡", "GPU"),
    "type.MOTHERBOARD": ("主機板", "Board"),
    "type.DRAM": ("記憶體", "RAM"),
    "type.LEDSTRIP": ("控制器", "Strip"),
    "type.COOLER": ("散熱", "Cooler"),
    "type.KEYBOARD": ("鍵盤", "Keys"),
    "type.MOUSE": ("滑鼠", "Mouse"),
    "type.MOUSEMAT": ("滑鼠墊", "Mat"),
    "type.HEADSET": ("耳機", "Headset"),
    "type.LIGHT": ("燈光", "Light"),
    "type.other": ("裝置", "Device"),
    "zones.title": ("燈數設定", "LED counts"),
    "zones.hint": ("填入每個接頭上實際的燈珠數量", "Enter how many LEDs are connected to each header"),
    "zones.invalid": ("紅框處請填 0 到上限之間的整數", "Enter a whole number from 0 to the maximum in the red boxes"),
    "zones.max": ("上限 {max}", "max {max}"),

    # Effects card
    "fx.hint_all": ("套用到所有「跟隨全部」的裝置", "Applies to every device that follows all"),
    "fx.hint_own": ("這個裝置使用專屬燈效，不受「全部裝置」影響", "This device has its own effect and ignores “All devices”"),
    "fx.hint_follow": ("目前跟隨全部裝置；在這裡調整後會變成這個裝置的專屬燈效",
                       "Follows all devices. Any change here gives it its own effect"),
    "fx.random_once": ("隨機一次", "Randomize"),
    "fx.follow_all": ("改回跟隨全部", "Follow all again"),
    "fx.desc": ("{name}：{desc}", "{name}: {desc}"),
    "effects": ("燈效", "Effect"),
    "cat.basic": ("基本", "Basic"),
    "cat.color": ("色彩", "Color"),
    "cat.motion": ("動態", "Motion"),
    "cat.special": ("特效", "Special"),
    "color1": ("主色", "Main"),
    "color2": ("副色", "Second"),
    "mode.fixed": ("固定", "Fixed"),
    "mode.cycle": ("輪替", "Cycle"),
    "mode.random": ("隨機", "Random"),
    "color.cycling": ("輪替中", "Cycling"),
    "color.random": ("隨機中", "Random"),
    "color.unused": ("不使用", "Not used"),
    "color.pick": ("選擇顏色", "Choose a color"),
    "brightness": ("亮度", "Brightness"),
    "speed": ("速度", "Speed"),
    "color_speed": ("換色速度", "Color speed"),
    "reverse": ("反向流動", "Reverse direction"),

    # Profiles
    "profiles": ("設定檔", "Profiles"),
    "profiles.none": ("（尚無設定檔）", "(no profiles yet)"),
    "profiles.load": ("載入", "Load"),
    "profiles.save": ("另存", "Save as"),
    "profiles.delete": ("刪除", "Delete"),
    "profiles.name": ("設定檔名稱：", "Profile name:"),
    "profiles.save_title": ("另存設定檔", "Save profile"),
    "profiles.delete_title": ("刪除設定檔", "Delete profile"),
    "profiles.delete_ask": ("確定刪除「{name}」？", "Delete “{name}”?"),
    "profiles.overwrite_ask": ("「{name}」已經存在，要覆蓋嗎？", "“{name}” already exists. Replace it?"),
    "autostart": ("開機時自動啟動並套用目前燈效", "Start with Windows and apply the current effect"),
    "autostart.stale": ("開機啟動指向另一個版本，請把開關關掉再打開一次來更新",
                        "Startup points to another copy. Turn this off and on again to update it"),
    "autostart.need_admin": ("需要管理員權限才能設定開機啟動。", "Administrator approval is needed to change this setting."),

    # Settings window
    "settings": ("設定", "Settings"),
    "settings.language": ("語言", "Language"),
    "settings.theme": ("外觀", "Appearance"),
    "theme.system": ("跟隨系統", "System"),
    "theme.light": ("明亮", "Light"),
    "theme.dark": ("暗色", "Dark"),
    "settings.tray": ("關閉視窗後繼續在系統匣執行", "Keep running in the tray when the window is closed"),
    "settings.tray_hint": ("關掉這個選項後，按 ✕ 會直接結束 RGB Hub", "When this is off, ✕ quits RGB Hub"),
    "settings.lock": ("鎖定電腦時關燈", "Lights off while the PC is locked"),
    "settings.lock_hint": ("解除鎖定後會恢復原本的燈效", "They come back when you unlock it"),
    "settings.update": ("有新版本時通知我", "Tell me about new versions"),
    "settings.update_hint": ("每天向 GitHub 查詢一次版本號碼，不會自動下載或安裝",
                             "Asks GitHub for the version number once a day. Never downloads or installs anything"),
    "settings.nzxt": ("NZXT 裝置交給 NZXT CAM 控制", "Leave NZXT devices to NZXT CAM"),
    "settings.nzxt_hint": ("如果 NZXT 風扇不亮，請保持開啟。更改後請重新開機", "Keep this on if your NZXT fans go dark. Restart Windows after a change"),
    "settings.about": ("RGB Hub v{version} · 使用 OpenRGB 控制硬體", "RGB Hub v{version} · Hardware control by OpenRGB"),
    "diagnostics": ("複製診斷資訊", "Copy diagnostics"),

    # Buttons and tray menu
    "apply": ("套用", "Apply"),
    "cancel": ("取消", "Cancel"),
    "close": ("關閉", "Close"),
    "update.button": ("下載新版 {version}", "Get version {version}"),
    "update.title": ("RGB Hub {version} 已推出", "RGB Hub {version} is available"),
    "update.text": ("點一下開啟下載頁面", "Click to open the download page"),
    "tray.update": ("下載新版 {version}", "Get version {version}"),
    "tray.show": ("開啟 RGB Hub", "Open RGB Hub"),
    "tray.power": ("開燈／關燈", "Lights on/off"),
    "tray.random": ("隨機燈效", "Random effect"),
    "tray.quit": ("結束", "Quit"),
}

# Effect key -> ((zh name, zh description), (en name, en description))
EFFECT_TEXT = {
    "static": (("靜態單色", "所有燈維持同一個顏色"), ("Static", "every LED keeps the same color")),
    "gradient": (("雙色漸層", "主色平順漸變到副色"), ("Gradient", "blends from the main to the second color")),
    "breathing": (("呼吸", "主色緩慢亮起、再慢慢暗下"), ("Breathing", "the main color slowly fades in and out")),
    "breathing2": (("雙色呼吸", "主色與副色輪流呼吸"), ("Dual Breath", "both colors take turns breathing")),
    "heartbeat": (("心跳", "像心跳一樣，連續兩下脈動"), ("Heartbeat", "a double pulse, like a heartbeat")),
    "strobe": (("閃爍", "主色快速閃動（光敏感者請避免）"), ("Strobe", "fast flashes, avoid if you are photosensitive")),
    "cycle": (("色彩循環", "所有燈一起依序變換顏色"), ("Color Cycle", "all LEDs move through the colors together")),
    "rainbow": (("彩虹波浪", "彩虹沿著燈條流動"), ("Rainbow", "a rainbow flows along the strip")),
    "wave": (("雙色波浪", "主色與副色交替流動"), ("Dual Wave", "waves of both colors flow along the strip")),
    "comet": (("流星", "一道主色光拖著尾巴劃過副色底"), ("Comet", "a light with a tail crosses the second color")),
    "chase": (("跑馬燈", "主色光點在副色底上移動"), ("Chase", "dots of the main color run over the second color")),
    "sparkle": (("星光", "主色星點在副色底上隨機閃爍"), ("Sparkle", "random sparks over the second color")),
    "fire": (("火焰", "紅橙色火焰不規則跳動"), ("Fire", "flickering red and orange flames")),
    "aurora": (("極光", "綠、青、紫色像極光般緩慢飄動"), ("Aurora", "green, cyan and purple drift like northern lights")),
    "police": (("警示燈", "左紅右藍交替閃爍（光敏感者請避免）"), ("Police", "red and blue flashes, avoid if you are photosensitive")),
    "off": (("關燈", "關掉這個目標的燈"), ("Off", "turns off the LEDs of this target")),
    "candle": (("燭光", "主色像燭火一樣微微搖曳"), ("Candle", "the main color flickers gently like a candle")),
    "rainbow_breath": (("彩虹呼吸", "每呼吸一次就換一個顏色"), ("Hue Breath", "a new color with every breath")),
    "color_steps": (("色塊跳變", "整排燈在六種顏色之間跳換"), ("Color Steps", "all LEDs jump between six colors")),
    "gradient_flow": (("漸層流動", "主色到副色的漸層持續流動"), ("Flow", "a two-color gradient that keeps moving")),
    "sunset": (("夕陽", "橘、粉、紫的晚霞色緩慢流動"), ("Sunset", "slow orange, pink and purple evening colors")),
    "scanner": (("來回掃描", "一道主色光在燈條上來回移動"), ("Scanner", "one light sweeps back and forth")),
    "fill": (("填滿", "主色從一端填滿燈條再退回"), ("Fill", "the main color fills the strip, then retreats")),
    "pulse_wave": (("脈衝擴散", "主色光圈從中間往兩端擴散"), ("Pulse", "rings spread from the middle to both ends")),
    "collide": (("雙色對撞", "主色與副色從兩端衝向中間"), ("Collide", "both colors rush from the ends and meet")),
    "meteor_shower": (("流星雨", "好幾道主色流星接連劃過"), ("Meteors", "several comets cross one after another")),
    "rain": (("雨滴", "短短的主色雨滴不斷落下"), ("Rain", "short drops of the main color keep falling")),
    "twinkle_rainbow": (("彩色星光", "隨機閃爍各種顏色的星點"), ("Twinkle", "random sparks in many colors")),
    "lava": (("熔岩", "暗紅與橘色的熔岩緩慢翻湧"), ("Lava", "slowly churning dark red and orange")),
    "ocean": (("海洋", "藍綠色的海浪起伏流動"), ("Ocean", "rolling blue and teal waves")),
    "forest": (("森林", "深淺綠色像樹葉光影般飄動"), ("Forest", "shades of green, like light through leaves")),
    "lightning": (("閃電", "暗夜中不時劈下白色閃電"), ("Lightning", "white strikes in a dark night sky")),
}

# Words that differ in mainland China, longest first. Everything else only needs other characters.
CN_WORDS = (("設定檔", "配置文件"), ("滑鼠墊", "鼠标垫"), ("主機板", "主板"), ("顯示卡", "显卡"), ("記憶體", "内存"),
            ("伺服器", "服务器"), ("系統匣", "系统托盘"), ("資料夾", "文件夹"), ("重新開機", "重启电脑"),
            ("解除安裝", "卸载"), ("安裝精靈", "安装向导"), ("安裝程式", "安装程序"), ("滑鼠", "鼠标"), ("裝置", "设备"),
            ("設定", "设置"), ("視窗", "窗口"), ("儲存", "保存"), ("程式", "程序"), ("連線", "连接"), ("套用", "应用"),
            ("軟體", "软件"), ("硬體", "硬件"), ("偵測", "检测"), ("執行", "运行"), ("載入", "加载"), ("資訊", "信息"),
            ("透過", "通过"), ("開啟", "打开"), ("全機", "整机"), ("接頭", "接口"), ("磁碟", "磁盘"), ("清單", "列表"),
            ("捷徑", "快捷方式"), ("解除鎖定", "解锁"), ("情境", "场景"), ("即時", "实时"), ("漸層", "渐变"),
            ("問題回報", "问题反馈"), ("尚無", "暂无"), ("後", "后"), ("「", "“"), ("」", "”"))
LCMAP_SIMPLIFIED_CHINESE = 0x02000000

_language = "en"


@functools.lru_cache(maxsize=None)
def simplify(text):
    """Traditional to Simplified Chinese: the words above, then Windows' own character table."""
    for word, cn in CN_WORDS:
        text = text.replace(word, cn)
    size = len(text.encode("utf-16-le")) // 2  # an emoji counts as two; the length never changes
    out = ctypes.create_unicode_buffer(size + 1)
    ctypes.windll.kernel32.LCMapStringEx("zh-CN", LCMAP_SIMPLIFIED_CHINESE, text, size, out, size, None, None, 0)
    return out.value or text


def system_language():
    """The language of Windows itself: zh or cn for Chinese, otherwise en."""
    try:
        lang = ctypes.windll.kernel32.GetUserDefaultUILanguage()
    except (AttributeError, OSError):
        return "en"
    if lang & 0x3FF != 0x04:
        return "en"
    return "cn" if lang in (0x0804, 0x1004) else "zh"  # China, Singapore


def set_language(lang):
    global _language
    _language = lang if lang in LANGUAGES else "en"


def ui_font():
    return FONTS[_language]


def _pick(pair):
    zh, en = pair
    return en if _language == "en" else zh if _language == "zh" else simplify(zh)


def t(key, **values):
    text = _pick(STRINGS[key])
    return text.format(**values) if values else text


def effect_name(key):
    return _pick([texts[0] for texts in EFFECT_TEXT[key]])


def effect_desc(key):
    return _pick([texts[1] for texts in EFFECT_TEXT[key]])

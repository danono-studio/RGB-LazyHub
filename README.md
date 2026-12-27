# RGB Hub

**English** | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)

One clean window for all the RGB lighting in your Windows PC: motherboard, graphics card, memory, mouse and more.
RGB Hub is a friendly interface on top of [OpenRGB](https://codeberg.org/OpenRGB/OpenRGB), which is included.

![RGB Hub in dark mode](docs/dark.png)

<details>
<summary>Light mode</summary>

![RGB Hub in light mode](docs/light.png)
</details>

## Features

- 32 effects in four groups, with a live preview
- The same effect everywhere, or a different one for each device
- Main and second color can each stay fixed, cycle, or change at random
- Quick scenes, random effects, auto shuffle and saved profiles
- **Control center**: switch profiles by time of day or by the game in front, give each zone of a device its own effect, back up and restore your lighting, and see when each device last got a command
- Light and dark appearance, or the same as Windows
- English, Traditional Chinese and Simplified Chinese
- Runs in the tray, and can start with Windows without a UAC prompt
- Can turn the lights off while the PC is locked, and restores them after sleep
- Tells you when a new version is out, and never installs anything by itself
- Light on resources: started with Windows, RGB Hub loads its window only when you open it, and OpenRGB runs without one

## Install

1. Download `RGB_Hub_Setup_x.y.z.exe` from the [Releases page](https://github.com/danono-studio/RGB-LazyHub/releases/latest) and run it.
2. The installer is not code-signed, so Windows SmartScreen may warn you. Choose **More info → Run anyway** if you trust it.
3. For **memory (RAM) lighting**, also install the [PawnIO](https://github.com/namazso/PawnIO.Setup/releases) driver. Some older motherboards need it too, for example ASRock and Gigabyte models whose lighting is on the SMBus. USB devices and most graphics cards work without it.

Requires 64-bit Windows 10 or 11. Windows asks for administrator rights during installation and when OpenRGB starts, because memory lighting needs them.

**Upgrading?** Run the new installer: it finds the folder of the old version by itself and updates it there. Your settings are kept.

**Uninstalling?** Use **Uninstall RGB Hub** in the program folder, or the Windows settings. It removes the program, its shortcuts and the automatic start, and asks whether to keep your settings and the OpenRGB settings.

## Good to know

- **Use one lighting program per device.** Turn off lighting control in Armoury Crate, iCUE, Synapse and the like for devices that RGB Hub controls, or they will override each other.
- **ARGB headers stay dark?** A motherboard cannot tell how many LEDs are connected. Click **LEDs** next to it and enter the number.
- **NZXT devices** are left to NZXT CAM by default. You can change this in Settings.
- **A device is missing?** RGB Hub controls what OpenRGB supports, plus the ASUS ROG Azoth X keyboard (by cable or its own receiver, not the ROG Omni receiver). That keyboard shows one color at a time, not per-key effects. Check the [OpenRGB device list](https://openrgb.org/devices.html).
- **Start with Windows** creates a scheduled task that runs RGB Hub with administrator rights, which avoids a UAC prompt at every logon. For that reason the installer protects the folder you choose, so that only administrators can change it, and refuses folders that other programs could replace; a new folder directly on a drive, such as `D:\RGB Hub`, works. OpenRGB uses its own settings folder there: plugins in your user folder are not loaded.
- **Quitting RGB Hub** leaves the last colors on, and the OpenRGB server keeps running in the background until you restart Windows. That way the next start needs no administrator prompt.
- **Scenes and profiles** can replace effects you gave to single devices. RGB Hub asks first when you apply a scene.
- **Automation** changes the lighting to a saved profile while a rule applies, and back afterwards. Games come before times. Changes you make meanwhile show when the rule ends; you can pause automation in the control center.
- **Backups** contain the paths of the games in your rules. Check the file before you share it.
- **Photosensitive?** Avoid the Strobe, Police and Lightning effects, which flash. Random effects never pick Strobe or Police.
- **Reporting a problem:** open Settings, click **Copy diagnostics** and paste the text into a [new issue](https://github.com/danono-studio/RGB-LazyHub/issues/new). It lists your lighting devices and recent events. Nothing is sent by itself.

Lighting is tested on one PC so far: ASUS ROG STRIX B850-F, ASUS ROG Astral RTX 5090, Corsair Vengeance RGB DDR5, Razer Basilisk V3 Pro and Mouse Dock Pro, ASUS ROG Azoth X. Reports about other hardware are welcome.

RGB Hub controls the lights through OpenRGB on your own computer and collects nothing. Its only request to the internet asks GitHub for the newest version number, once a day (an hour later again if that fails); like any website, GitHub sees your IP address. Turn off **Tell me about new versions** in the settings and it makes none. Settings are stored in `%APPDATA%\RGB Hub`.

## Build it yourself

You need Python 3.13, [Inno Setup 6](https://jrsoftware.org/isinfo.php), and the [OpenRGB 1.1](https://codeberg.org/OpenRGB/OpenRGB/releases/tag/release_1.1) Windows 64-bit zip unpacked into `openrgb\`, so that `openrgb\OpenRGB Windows 64-bit\OpenRGB.exe` exists.

```powershell
py -m pip install -r requirements-build.txt
py rgb_hub.pyw      # run from source
.\build.ps1         # test and build the installer into dist\
```

GitHub Actions does the same for every change ([build.yml](.github/workflows/build.yml)). To release a version, change `APP_VERSION` in `engine.py` and push a matching tag such as `v1.2.0`: a draft release with the installer is prepared, ready to be published by hand.

| File | Contents |
| --- | --- |
| `rgb_hub.pyw` | Start here: single instance, tray mode, opens the window |
| `background.py` | What runs without a window: settings, tray, shuffle |
| `window.py` | The window |
| `effects.py` | The 32 effects |
| `studio.py`, `studio_ui.py` | Control center: rules, zones, backup |
| `engine.py` | OpenRGB connection, settings, start with Windows |
| `asus_keyboard.py` | ROG Azoth X keyboard, which OpenRGB 1.1 does not support |
| `i18n.py` | All text |
| `tray.py` | Tray icon |

## License

[GNU GPL v3](LICENSE). Included software is listed in [THIRD_PARTY.md](THIRD_PARTY.md).

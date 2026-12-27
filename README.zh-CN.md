# RGB Hub

[English](README.md) | [繁體中文](README.zh-TW.md) | **简体中文**

用一个清楚好用的窗口，控制 Windows 电脑上所有的 RGB 灯光：主板、显卡、内存、鼠标等等。
RGB Hub 以 [OpenRGB](https://codeberg.org/OpenRGB/OpenRGB) 控制硬件，安装包已内置。

![RGB Hub 明亮模式](docs/light-cn.png)

<details>
<summary>暗色模式</summary>

![RGB Hub 暗色模式](docs/dark-cn.png)
</details>

## 功能

- 32 种灯效，分成四类，带实时预览
- 全部设备用同一种灯效，或每个设备各自设置
- 主色和副色可以各自固定、轮替或随机换色
- 快速场景、随机灯效、自动轮播、配置文件
- **控制中心**：按时段或正在玩的游戏自动切换配置文件、让设备的每个分区有自己的灯效、备份与还原灯效，并查看每个设备最后收到指令的时间
- 明亮、暗色，或跟随 Windows
- 繁体中文、简体中文与英文
- 在系统托盘运行，可开机自动启动且不会跳 UAC
- 可以在锁定电脑时关灯，睡眠唤醒后会恢复灯效
- 有新版本时会通知你，不会自己安装
- 占用资源少：开机自动启动时，打开窗口才会加载界面，OpenRGB 也不会创建窗口

## 安装

1. 到 [Releases 页面](https://github.com/danono-studio/RGB-LazyHub/releases/latest)下载 `RGB_Hub_Setup_x.y.z.exe` 并运行。
2. 安装文件没有代码签名，Windows SmartScreen 可能会警告。信任的话请按“其他信息 → 仍要运行”。
3. 要控制**内存灯光**，请另外安装 [PawnIO](https://github.com/namazso/PawnIO.Setup/releases) 驱动程序。部分较旧的主板也需要，例如灯光走 SMBus 的 ASRock 和 Gigabyte 机型。USB 设备和大多数显卡不需要。

需要 64 位的 Windows 10 或 11。安装时，以及 OpenRGB 启动时，会要求管理员权限，因为控制内存灯光需要它。

**要更新？** 直接运行新的安装文件就可以。它会自己找到旧版的文件夹并直接更新，设置会保留。

**要卸载？** 用程序文件夹里的「解除安装 RGB Hub」，或从 Windows 设置移除。程序、快捷方式和开机自动启动都会移除，并询问要不要保留你的设置和 OpenRGB 的设置。

## 使用须知

- **同一个设备只用一套灯光软件。** RGB Hub 控制的设备，请在 Armoury Crate、iCUE、Synapse 等软件里关掉灯效控制，否则会互相覆盖。
- **ARGB 接口不亮？** 主板无法得知接了几颗灯。请按设备旁的“灯数”填入数量。
- **NZXT 设备**默认交给 NZXT CAM 控制，可以在设置里更改。
- **找不到设备？** RGB Hub 可以控制 OpenRGB 支持的设备，另外加上 ASUS ROG Azoth X 键盘（接线或使用专属接收器，不含 ROG Omni 接收器）。这把键盘整把同一个颜色，没有逐键灯效。请查看 [OpenRGB 支持列表](https://openrgb.org/devices.html)。
- **开机自动启动**会创建一个计划任务，以管理员权限运行 RGB Hub，登录时就不会跳 UAC。因此安装程序会保护你选的文件夹，只有管理员能更改；其他程序可以替换的位置则不能选。直接放在磁盘下的新文件夹（例如 `D:\RGB Hub`）就可以。OpenRGB 也使用那里专属的设置文件夹，不会加载用户文件夹里的插件。
- **结束 RGB Hub** 后，灯会停在最后的颜色，OpenRGB 服务器会继续在后台运行，直到重启电脑。这样下次启动就不需要再确认管理员权限。
- **场景和配置文件**可能会换掉你为单个设备设置的灯效。应用场景前，RGB Hub 会先询问。
- **自动化**会在规则生效时换成指定的配置文件，结束后自动恢复，游戏优先于时段。这段期间的手动更改，会在规则结束后生效；也可以在控制中心暂停自动化。
- **备份文件**包含规则中的游戏路径，分享前请先检查。
- **光敏感者**请避免“闪烁”“警示灯”“闪电”这三种会闪动的灯效。随机灯效不会选到“闪烁”和“警示灯”。
- **反馈问题：** 打开设置，按“复制诊断信息”，再贴到[新的 Issue](https://github.com/danono-studio/RGB-LazyHub/issues/new)。内容是你的灯光设备和最近的事件，不会自动发送。

灯光目前只在一台电脑上测试过：ASUS ROG STRIX B850-F、ASUS ROG Astral RTX 5090、Corsair Vengeance RGB DDR5、Razer Basilisk V3 Pro 与 Mouse Dock Pro、ASUS ROG Azoth X。欢迎反馈其他硬件的使用情况。

RGB Hub 通过你电脑上的 OpenRGB 控制灯光，不收集任何数据。它唯一的网络连接是每天向 GitHub 查询一次最新版本号（失败时一小时后再试）；和浏览任何网站一样，GitHub 会看到你的 IP 地址。在设置里关掉“有新版本时通知我”，就完全不会连接。设置存放在 `%APPDATA%\RGB Hub`。

## 自行构建

请参考[英文说明](README.md#build-it-yourself)。

## 许可证

[GNU GPL v3](LICENSE)。内含的软件列在 [THIRD_PARTY.md](THIRD_PARTY.md)。

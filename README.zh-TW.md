# RGB Hub

[English](README.md) | **繁體中文** | [简体中文](README.zh-CN.md)

用一個清楚好用的視窗，控制 Windows 電腦上所有的 RGB 燈光：主機板、顯示卡、記憶體、滑鼠等等。
RGB Hub 以 [OpenRGB](https://codeberg.org/OpenRGB/OpenRGB) 控制硬體，安裝包已經內含。

![RGB Hub 明亮模式](docs/light-zh.png)

<details>
<summary>暗色模式</summary>

![RGB Hub 暗色模式](docs/dark-zh.png)
</details>

## 功能

- 32 種燈效，分成四類，附即時預覽
- 全部裝置用同一種燈效，或每個裝置各自設定
- 主色和副色可以各自固定、輪替或隨機換色
- 快速情境、隨機燈效、自動輪播、設定檔
- **控制中心**：依時段或正在玩的遊戲自動換設定檔、讓裝置的每個分區有自己的燈效、備份與還原燈效，並查看每個裝置最後收到指令的時間
- 明亮、暗色，或跟隨 Windows
- 繁體中文、簡體中文與英文
- 在系統匣執行，可開機自動啟動且不會跳 UAC
- 可以在鎖定電腦時關燈，睡眠喚醒後會恢復燈效
- 有新版本時會通知你，不會自己安裝
- 占用資源少：開機自動啟動時，打開視窗才會載入介面，OpenRGB 也不會建立視窗

## 安裝

1. 到 [Releases 頁面](https://github.com/danono-studio/RGB-LazyHub/releases/latest)下載 `RGB_Hub_Setup_x.y.z.exe` 並執行。
2. 安裝檔沒有程式碼簽章，Windows SmartScreen 可能會警告。信任的話請按「其他資訊 → 仍要執行」。
3. 要控制**記憶體燈光**，請另外安裝 [PawnIO](https://github.com/namazso/PawnIO.Setup/releases) 驅動程式。部分較舊的主機板也需要，例如燈光走 SMBus 的 ASRock 和 Gigabyte 機型。USB 裝置和大多數顯示卡不需要。

需要 64 位元的 Windows 10 或 11。安裝時，以及 OpenRGB 啟動時，會要求管理員權限，因為控制記憶體燈光需要它。

**要更新？** 直接執行新的安裝檔就可以。它會自己找到舊版的資料夾並直接更新，設定會保留。

**要解除安裝？** 用程式資料夾裡的「解除安裝 RGB Hub」，或從 Windows 設定移除。程式、捷徑和開機自動啟動都會移除，並詢問要不要保留你的設定和 OpenRGB 的設定。

## 使用須知

- **同一個裝置只用一套燈光軟體。** RGB Hub 控制的裝置，請在 Armoury Crate、iCUE、Synapse 等軟體裡關掉燈效控制，否則會互相覆蓋。
- **ARGB 接頭不亮？** 主機板無法得知接了幾顆燈。請按裝置旁的「燈數」填入數量。
- **NZXT 裝置**預設交給 NZXT CAM 控制，可以在設定裡更改。
- **找不到裝置？** RGB Hub 可以控制 OpenRGB 支援的裝置，另外加上 ASUS ROG Azoth X 鍵盤（接線或使用專屬接收器，不含 ROG Omni 接收器）。這把鍵盤整把同一個顏色，沒有逐鍵燈效。請查看 [OpenRGB 支援清單](https://openrgb.org/devices.html)。
- **開機自動啟動**會建立一個工作排程，以管理員權限執行 RGB Hub，登入時就不會跳 UAC。因此安裝程式會保護你選的資料夾，只有管理員能更改；其他程式可以替換的位置則不能選。直接放在磁碟底下的新資料夾（例如 `D:\RGB Hub`）就可以。OpenRGB 也使用那裡專屬的設定資料夾，不會載入使用者資料夾裡的外掛。
- **結束 RGB Hub** 後，燈會停在最後的顏色，OpenRGB 伺服器會繼續在背景執行，直到重新開機。這樣下次啟動就不需要再確認管理員權限。
- **情境和設定檔**可能會換掉你為單一裝置設定的燈效。套用情境前，RGB Hub 會先詢問。
- **自動化**會在規則生效時換成指定的設定檔，結束後自動還原，遊戲優先於時段。這段期間的手動變更，會在規則結束後生效；也可以在控制中心暫停自動化。
- **備份檔**包含規則中的遊戲路徑，分享前請先檢查。
- **光敏感者**請避免「閃爍」「警示燈」「閃電」這三種會閃動的燈效。隨機燈效不會選到「閃爍」和「警示燈」。
- **回報問題：** 打開設定，按「複製診斷資訊」，再貼到[新的 Issue](https://github.com/danono-studio/RGB-LazyHub/issues/new)。內容是你的燈光裝置和最近的事件，不會自動傳送。

燈光目前只在一台電腦上測試過：ASUS ROG STRIX B850-F、ASUS ROG Astral RTX 5090、Corsair Vengeance RGB DDR5、Razer Basilisk V3 Pro 與 Mouse Dock Pro、ASUS ROG Azoth X。歡迎回報其他硬體的使用情況。

RGB Hub 透過你電腦上的 OpenRGB 控制燈光，不收集任何資料。它唯一的網路連線是每天向 GitHub 查詢一次最新版本號碼（失敗時一小時後再試）；和瀏覽任何網站一樣，GitHub 會看到你的 IP 位址。在設定關掉「有新版本時通知我」，就完全不會連線。設定存放在 `%APPDATA%\RGB Hub`。

## 自行建置

請參考[英文說明](README.md#build-it-yourself)。

## 授權

[GNU GPL v3](LICENSE)。內含的軟體列在 [THIRD_PARTY.md](THIRD_PARTY.md)。

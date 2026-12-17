<div align="center">
  <h1>Quota Pals</h1>
  <p>在桌面上看 Codex 和 Antigravity 還剩多少額度、何時重置。</p>
  <img src="docs/codex.png" width="185" alt="小雲的 Codex 額度條顯示剩餘 54%">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/antigravity.png" width="185" alt="星芒的 Antigravity 額度條顯示剩餘 42%">
  <p>
    <a href="https://github.com/Jack-02-13/QuotaPals/releases/latest/download/QuotaPals.exe"><strong>下載 Windows 版</strong></a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Jack-02-13/QuotaPals/releases/latest/download/QuotaPals-Mac-Source.zip"><strong>下載 Mac 版</strong></a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Jack-02-13/QuotaPals/releases/latest">所有版本與檔案</a>
  </p>
</div>

**小雲**陪你看 Codex，**星芒**負責 Antigravity。把滑鼠移到桌寵下方的額度條，就能看到各時段的剩餘百分比和下一次重置時間。數字約每 5 分鐘更新一次。

## 第一次使用

### 1. 下載並開啟桌寵

| 你的電腦 | 下載檔案 | 開啟方式 |
| --- | --- | --- |
| Windows 10／11，64 位元 x64 | [QuotaPals.exe](https://github.com/Jack-02-13/QuotaPals/releases/latest/download/QuotaPals.exe) | 放到固定的資料夾，按兩下開啟。免安裝 Python。 |
| macOS 12 以上，Apple Silicon 或 Intel | [Mac 一般版](https://github.com/Jack-02-13/QuotaPals/releases/latest/download/QuotaPals-Mac-Source.zip) | 完整解壓縮，按兩下 `Start-Mac.command`。第一次會連網下載所需元件。 |
| macOS 12 以上，Apple Silicon，想離線安裝 | [Mac 離線建置版](https://github.com/Jack-02-13/QuotaPals/releases/latest/download/QuotaPals-Mac-AppleSilicon-Offline.zip) | 解壓縮後開啟 `Start-Mac.command`。已附建置元件，查詢額度仍需網路。 |

Mac 第一次啟動會在同一個資料夾建立 `Quota Pals.app`，可能需要幾分鐘。以後直接開啟這個 App 即可。Windows 執行檔未簽章，Mac 版尚未經 Apple 公證或實機驗證。請從[本專案的發行頁](https://github.com/Jack-02-13/QuotaPals/releases)下載。

### 2. 連接你使用的服務

如果額度條已經顯示百分比，就可以開始用了。只用其中一個服務的話，設定對應的桌寵就好。

| 桌寵 | 需要的官方工具 | 顯示「請登入」時 |
| --- | --- | --- |
| 小雲 | [Codex CLI](https://developers.openai.com/codex/cli/) 或可被桌寵找到的 Codex 桌面版內附工具 | 右鍵選「登入 Codex CLI…」，使用 ChatGPT 帳號登入。 |
| 星芒 | 支援 [額度查詢](https://antigravity.google/docs/cli/commands/usage/)的 [Antigravity CLI](https://antigravity.google/docs/cli/getting-started/) | 右鍵選「登入 Antigravity CLI…」，用你平常的 Google 帳號登入。編輯器和 CLI 可能需要分開登入。 |

看到「缺少 CLI」時，在那隻桌寵上按右鍵，選「官方 CLI 安裝說明」。CLI 是服務提供的命令列工具，裝好後請重開桌寵。完成登入後，右鍵選「重新整理額度」。

## 怎麼看額度

<img src="docs/limits.png" width="390" alt="星芒的額度明細，列出各模型群組的 5 小時與每週剩餘百分比和本機重置時間">

以上圖為例，Gemini 的 5 小時額度還有 100%，每週額度剩下 42%。星芒會優先顯示 Gemini 剩得最少的那一項，所以額度條顯示 **42%**。小雲也會自動選擇 Codex 剩得最少的時段。

- **看明細**　點一下額度條或把滑鼠停在上面。重置時間依電腦的當地時間顯示。
- **固定看某個時段**　按右鍵選「顯示哪個額度」，再選你想追蹤的項目。
- **同時看 5 小時和每週額度**　在同一個選單勾選「同時顯示兩個」。如果該群組只提供一個時段，就只會顯示一列。
- **數字前有 `~`**　這次查詢沒有成功，目前顯示上次讀到的數字。確認網路後可以手動重新整理。

## 把兩隻桌寵變成你喜歡的樣子

在想換裝的桌寵上按右鍵，選「衣櫃 · 換裝…」。點選衣服就能預覽，還能調整色調、衣色、光色和特效。想收藏這套造型，先按「另存搭配」取名，最後按 **「套用並儲存」**。直接關閉衣櫃會放棄這次的變更。

<img src="docs/wardrobe.png" width="680" alt="小雲的衣櫃，可預覽服裝、調整配色和收藏搭配">

| 想做的事 | 操作 |
| --- | --- |
| 移動或跟桌寵玩 | 拖曳身體就能移動。點一下會彈跳，連點或長按會慢慢放大。 |
| 改名字或大小 | 右鍵選「修改寵物名稱…」或該桌寵的大小。兩隻的名字、尺寸和搭配分開儲存。 |
| 只留一隻在桌面 | 在另一隻身上按右鍵，選「先藏起…」。隱藏後仍會在背景查詢額度。 |
| 找回跑出畫面的桌寵 | 從系統匣、Mac 選單列或另一隻桌寵的右鍵選單，選「叫回兩隻桌寵」。 |
| 每次登入電腦都自動開啟 | 先把程式放在固定位置，再勾選「登入時自動啟動」。 |
| 關閉兩隻桌寵 | 右鍵選「結束 Quota Pals」。 |

## 常見問題

**已經登入，為什麼看不到數字？**  
請確認官方命令列工具登入的是你要查看的帳號。若沒有跳出登入視窗，可在終端機執行 `codex login` 或 `agy login`。桌寵只能顯示官方工具提供的額度百分比，無法查詢 API 金鑰的帳單或餘額。

**Windows 會定時跳出黑窗嗎？**  
從 v1.0.0 起，桌寵在背景查詢 Antigravity 額度時會略過該次自動更新檢查。你平常開啟 Antigravity CLI 時的更新設定維持原樣。手動選擇登入時仍會開啟終端機。

**怎麼更新或移除？**  
先取消「登入時自動啟動」並結束程式。Windows 可用新版取代舊執行檔。Mac 請把新版解壓到新資料夾再建立 App，避免啟動到舊版。想移除時，刪除程式即可。本機偏好設定會保留。

**桌寵會取得哪些資料？**  
Quota Pals 透過電腦上的官方工具讀取額度，不要求你在桌寵裡輸入密碼或貼上金鑰。造型、名稱、位置與顯示偏好保存在本機。桌寵只在執行期間保留額度讀值。這是獨立專案，與 OpenAI、Google 無官方隸屬關係。

[回報問題](https://github.com/Jack-02-13/QuotaPals/issues) · [從原始碼執行及建置](docs/build.md) · [第三方元件說明](notices/README.md)

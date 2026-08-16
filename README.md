# 日安

給自己用的 Apple Watch app：在手腕上打勾每天的小習慣、記心情，並把 Google 與 Outlook 的行程看成同一份。

這個倉庫原本是 Flask 落點預測系統，已整份清掉，改成獨立的 watchOS 專案。

## 功能

- **今日**：進度環 + 一點就打勾，顯示連續天數與下一件行程
- **行程**：讀取 iPhone 系統行事曆，Google 與 Outlook 顯示在同一頁，可依來源篩選
- **心情**：五種心情一鍵記錄
- **習慣**：新增、刪除自己的清單
- **錶面**：兩個複雜功能——今日進度環、下一件行程（Google / Outlook）

第一次打開會帶入：喝水、伸展、運動、閱讀、早睡。之後可依自己的節奏改。

## Google + Outlook 怎麼合在一起

兩邊服務本身不會自動合併。日安也不直接登入 Google / Microsoft，而是讀 **iPhone 系統行事曆**——你把兩個帳號加進 iPhone 後，手錶就看得到同一份行程。

1. iPhone「設定 → 行事曆 → 行事曆帳號 → 加入帳號」
2. 加入 **Microsoft**（你的 Outlook）
3. 加入 **Google**（你的 Gmail，或老婆分享給你的日曆）
4. 打開系統「行事曆」App，確認兩邊行程都在
5. 手錶會跟著同步；日安再標示來源是 Google 還是 Outlook

兩人要看到同一件家庭行程：請老婆在 Google 日曆建一個「家庭」日曆，分享給你的 Gmail 或 Outlook 信箱。你在 iPhone 打開這個日曆後，兩邊就會一起出現在日安。

## 錶面能做什麼、不能做什麼

Apple **不開放第三方做完整自訂錶面**（不能做出跟系統「照片／資訊／模組」一樣整面換掉的錶面）。網路上很炫的那些，多半是：

- 系統錶面加上 App 的複雜功能（這是日安現在做的）
- 或只是一個全螢幕 App，看起來像錶面，但其實要點進去，也不是真正的錶面

日安提供兩個可加到系統錶面的複雜功能：

- **今日進度**：圓形／角落，顯示今天打勾了幾件習慣
- **下一件行程**：方形／內嵌／圓形，顯示 Google 或 Outlook 的下一件事

加到錶面：長按錶面 → 編輯 → 點一個複雜功能位置 → 選「日安」。資訊面、模組、資訊模組這類格子多的錶面最好看。

App Groups（`group.com.hanschung.Nichian`）用來把資料同步到錶面。若 Xcode Signing 失敗，到兩個 target 的 Signing & Capabilities 都加上同一個 App Group，並選你的 Team。

## 在 Mac 上跑起來

這台雲端環境沒有 Xcode，沒辦法在這裡編譯或裝到手錶。請用 Mac：

1. 安裝 [Xcode](https://developer.apple.com/xcode/)（建議 16 或更新）
2. 打開 `Nichian/Nichian.xcodeproj`
3. 上方 scheme 選 **Nichian**，裝置選 Apple Watch 模擬器，或你的實體手錶
4. Signing & Capabilities 裡選你的 Apple ID Team（免費帳號即可裝到自己的錶）
5. 按 Run

最低系統：watchOS 10。這是 Watch-only app，不需要 iPhone 配套 App。

## 專案結構

```
Nichian/
├── Nichian.xcodeproj
├── Shared/WatchSnapshot.swift
├── Nichian Watch Widgets/
└── Nichian Watch App/
    ├── NichianApp.swift
    ├── ContentView.swift
    ├── Models.swift
    ├── TodayView.swift
    ├── CalendarStore.swift
    ├── CalendarView.swift
    ├── MoodView.swift
    └── HabitsView.swift
```

## 之後想加的方向

行程提醒，或在手錶上新增行程。你說要什麼，再往上加就好。

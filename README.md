# 日安

給自己用的 Apple Watch app：在手腕上打勾每天的小習慣，順便記一下心情。資料只存在手錶裡，不上傳。

這個倉庫原本是 Flask 落點預測系統，已整份清掉，改成獨立的 watchOS 專案。

## 功能

- **今日**：進度環 + 一點就打勾，顯示連續天數
- **心情**：五種心情一鍵記錄
- **習慣**：新增、刪除自己的清單

第一次打開會帶入：喝水、伸展、運動、閱讀、早睡。之後可依自己的節奏改。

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
└── Nichian Watch App/
    ├── NichianApp.swift
    ├── ContentView.swift
    ├── Models.swift
    ├── TodayView.swift
    ├── MoodView.swift
    └── HabitsView.swift
```

## 之後想加的方向

表盤 complication、喝水計量、提醒通知，或一個 iPhone 同步畫面。你說要什麼，再往上加就好。

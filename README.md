# 學測/統測落點預測系統

一個基於 Flask 的學習系統，幫助學生透過模擬考成績預測學測和統測的校系落點。

## 功能特色

- ✅ 使用者註冊與登入系統
- ✅ 模擬考成績記錄與管理
- ✅ 落點預測分析（對照歷年錄取資料）
- ✅ 預測結果分類（安全/可嘗試/困難/夢幻校系）
- ✅ 預測歷史記錄查詢

## 技術棧

- **後端**：Flask 3.0.0
- **資料庫**：SQLite（開發環境）
- **前端**：Bootstrap 5.3
- **認證**：Flask-Login
- **資料處理**：pandas, numpy

## 安裝與執行

### 1. 安裝依賴

```bash
pip install -r requirements.txt
```

### 2. 設定環境變數（可選）

建立 `.env` 檔案：

```env
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
DATABASE_URL=sqlite:///admission_prediction.db
```

### 3. 初始化資料庫

```bash
python app.py
```

首次執行會自動建立資料庫表。

### 4. 執行應用程式

```bash
flask run
```

或

```bash
python app.py
```

應用程式將在 `http://localhost:5000` 啟動。

## 專案結構

```
.
├── app.py                 # Flask 應用程式主檔案
├── config.py              # 配置設定
├── models.py              # 資料庫模型
├── requirements.txt       # Python 依賴套件
├── routes/                # 路由藍圖
│   ├── auth.py           # 認證相關路由
│   ├── main.py           # 主要頁面路由
│   ├── exam.py           # 模擬考相關路由
│   └── prediction.py     # 預測相關路由
├── templates/            # HTML 模板
│   ├── base.html         # 基礎模板
│   ├── index.html        # 首頁
│   ├── dashboard.html    # 儀表板
│   ├── auth/            # 認證頁面
│   ├── exam/            # 模擬考頁面
│   └── prediction/      # 預測頁面
├── static/              # 靜態檔案
│   ├── css/            # CSS 樣式
│   └── js/             # JavaScript
└── 系統規劃書.md        # 系統規劃文件
```

## 資料庫模型

- **User**：使用者
- **Exam**：模擬考記錄
- **AdmissionData**：歷年錄取資料
- **ScoreDistribution**：成績分布（用於百分位數轉換）
- **Prediction**：預測記錄

## 預測方法

目前實作的是**分數對照法**：
1. 計算學生模擬考總級分
2. 對照去年相同考試類型的錄取資料
3. 根據分數差距分類校系：
   - 安全校系：分數差距 ≥ 3 級分
   - 可嘗試校系：分數差距 1-2 級分
   - 困難校系：分數差距 -2 到 0 級分
   - 夢幻校系：分數差距 < -2 級分

## 未來擴充功能

- [ ] 百分位數轉換預測方法
- [ ] 多場模擬考加權平均
- [ ] 視覺化圖表（Chart.js）
- [ ] PDF 報告匯出
- [ ] 資料匯入功能（Excel/CSV）
- [ ] 管理後台（資料管理）

## 注意事項

1. **資料建置**：系統需要手動匯入歷年錄取資料才能進行預測
2. **預測準確度**：目前使用簡化的分數對照法，實際準確度會受到年度難度差異影響
3. **資料來源**：建議使用官方公開資料（大學招生委員會聯合會等）

## 授權

本專案僅供學習與研究使用。

# 落點預測系統

學測/統測/會考落點預測系統，整合機器學習與 AI 分析，提供精準落點預測與個人化選填建議。

## 功能特色

- 🎯 **精準落點分析**：根據歷年數據，運用 XGBoost 機器學習模型預測錄取機率
- 🤖 **AI 個人化建議**：串接 Ollama gpt-oss 模型，生成專屬選填策略
- 📊 **多種考試類型**：支援學測、統測、會考
- 👥 **班級管理**：老師可管理班級學生，追蹤落點狀況
- 📄 **PDF 報告匯出**：一鍵匯出完整分析報告

## 技術棧

- **後端**：Flask, SQLAlchemy, Flask-Login, Flask-Migrate
- **爬蟲**：BeautifulSoup4, Selenium
- **機器學習**：scikit-learn, XGBoost
- **LLM**：Ollama API (gpt-oss:20b)
- **PDF**：WeasyPrint
- **前端**：Bootstrap 5, Chart.js

## 安裝步驟

### 1. 建立虛擬環境

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 2. 安裝依賴

```bash
pip install -r requirements.txt
```

### 3. WeasyPrint 系統依賴（macOS）

```bash
brew install pango
```

### 4. 設定環境變數（選填）

```bash
export SECRET_KEY="your-secret-key"
export OLLAMA_BASE_URL="http://163.13.42.189:11434"
export OLLAMA_MODEL="gpt-oss:20b"
```

### 5. 初始化資料庫

```bash
flask db init
flask db migrate
flask db upgrade
```

### 6. 執行應用程式

```bash
python run.py
```

開啟瀏覽器訪問 http://localhost:5000

## 專案結構

```
examPrediction/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── config.py            # 設定檔
│   ├── models/              # 資料庫模型
│   │   ├── user.py          # 使用者（學生/老師/管理員）
│   │   ├── school.py        # 學校/科系資料
│   │   ├── score.py         # 歷年落點分數
│   │   └── prediction.py    # 預測紀錄
│   ├── routes/              # 路由
│   │   ├── auth.py          # 登入/註冊
│   │   ├── student.py       # 學生功能
│   │   ├── teacher.py       # 老師/班級管理
│   │   └── admin.py         # 管理員後台
│   ├── services/            # 核心服務
│   │   ├── scraper/         # 爬蟲模組
│   │   ├── ml_engine.py     # ML 預測引擎
│   │   ├── llm_service.py   # Ollama LLM 串接
│   │   └── pdf_generator.py # PDF 報告生成
│   └── templates/           # Jinja2 模板
├── data/                    # 資料目錄
│   ├── uploads/             # 上傳檔案
│   ├── models/              # ML 模型
│   └── scraped/             # 爬蟲資料
├── instance/                # 資料庫檔案
├── requirements.txt
└── run.py
```

## 使用者角色

1. **學生**：輸入成績、查看落點預測、匯出 PDF 報告
2. **老師**：管理班級、查看學生預測結果、匯出班級報告
3. **管理員**：管理使用者、學校資料、執行爬蟲

## Ollama LLM 設定

系統預設連接到 `http://163.13.42.189:11434`，使用 `gpt-oss:20b` 模型。

確認 Ollama 服務可用：
```bash
curl http://163.13.42.189:11434/api/tags
```

## 資料來源

- 大學問 (universitytw.com) - 學測落點
- 甄選委員會 (caac.cac.edu.tw) - 個人申請
- 技專校院招生委員會 (techadmi.edu.tw) - 統測

## 注意事項

- 預測結果僅供參考，實際錄取以各校放榜為準
- 首次使用需匯入歷年落點資料或執行爬蟲
- WeasyPrint 需要系統安裝 Pango 庫

## License

MIT License


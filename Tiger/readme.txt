t 檢定分析應用程序
====================

專案簡介
--------
這是一個基於 Flask 的網頁應用程序，用於執行 t 檢定分析並生成分析報告。該應用程序允許用戶上傳包含兩組數據的 CSV 文件，執行 t 檢定，並使用 Azure OpenAI 服務生成詳細的分析報告。

功能特點
--------
- 上傳 CSV 文件進行 t 檢定分析
- 執行獨立樣本 t 檢定
- 使用 Azure OpenAI 服務生成詳細的分析報告
- 顯示 t 值、p 值和結論
- 提供數據格式範例指導

安裝說明
--------
1. 克隆此存儲庫：
   git clone https://github.com/yourusername/t-test-analysis-app.git
   cd t-test-analysis-app

2. 安裝所需的 Python 套件：
   pip install -r requirements.txt

3. 設置 Azure OpenAI API 密鑰：
   在 app.py 文件中，將 FKLXAoaiApiKey 替換為您的實際 API 密鑰。

使用說明
--------
1. 啟動 Flask 應用程序：
   python app.py

2. 在瀏覽器中訪問 http://localhost:5000

3. 點擊 "t 檢定分析" 按鈕

4. 上傳符合指定格式的 CSV 文件

5. 點擊 "執行 t 檢定" 按鈕

6. 查看分析結果和 AI 生成的報告

數據格式要求
------------
上傳的 CSV 文件應包含兩列數據，每列代表一個組別。例如：

組別1,組別2
23,27
25,29
21,28
24,26
22,25

技術棧
------
- Python
- Flask
- pandas
- scipy
- Azure OpenAI 服務

注意事項
--------
- 確保您有有效的 Azure OpenAI API 密鑰
- 上傳的 CSV 文件應符合指定格式
- 分析報告由 AI 生成，請謹慎使用並驗證結果

貢獻指南
--------
如果您想為此專案做出貢獻，請遵循以下步驟：
1. Fork 此存儲庫
2. 創建您的特性分支 (git checkout -b feature/AmazingFeature)
3. 提交您的更改 (git commit -m 'Add some AmazingFeature')
4. 推送到分支 (git push origin feature/AmazingFeature)
5. 開啟一個 Pull Request

許可證
------
此專案採用 MIT 許可證 - 查看 LICENSE 文件了解詳情

聯繫方式
--------
如有任何問題或建議，請聯繫：your.email@example.com
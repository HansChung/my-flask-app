# app.py
from flask import Flask, render_template, request, jsonify
import os
from werkzeug.utils import secure_filename
import requests
import PyPDF2
import json
import logging
from datetime import datetime

app = Flask(__name__)

# 設置日誌
logging.basicConfig(level=logging.DEBUG)

# 設置上傳文件夾
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# 確保上傳文件夾存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Azure ChatGPT 設置
AZURE_CHATGPT_URL = 'https://aoai.az.tku.edu.tw/api/Chat'
API_KEY = 'B4455261-8BD0-4B75-B3FA-C5F6B47FCA8A'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path):
    try:
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    except Exception as e:
        logging.error(f"無法讀取 PDF 文件 {file_path}: {str(e)}")
        return ""

# 創建一個字典來存儲文件上傳時間
file_upload_times = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/admin')
def admin():
    files = []
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if filename.endswith('.pdf'):
            upload_time = file_upload_times.get(filename, "未知")
            files.append({'name': filename, 'upload_time': upload_time})
    return render_template('admin.html', files=files)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': '沒有文件部分'})
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '沒有選擇文件'})
    if file and allowed_file(file.filename):
        filename = file.filename
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        text = extract_text_from_pdf(file_path)
        if text:
            upload_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            file_upload_times[filename] = upload_time
            logging.info(f"成功上傳並提取文件 {filename} 的內容，長度為 {len(text)} 字符，上傳時間：{upload_time}")
            return jsonify({'message': '文件上傳成功', 'filename': filename, 'upload_time': upload_time})
        else:
            return jsonify({'error': '無法讀取 PDF 內容'})
    return jsonify({'error': '不允許的文件類型'})

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json['message']
    
    # 搜索知識庫
    knowledge = search_knowledge_base(user_message)
    logging.info(f"從知識庫中檢索到的內容長度：{len(knowledge)} 字符")
    
    system_message = f"你是一個專業的助手。使用以下信息來回答問題，如果信息中沒有相關內容，請說明你沒有相關信息：{knowledge}"
    
    payload = {
        "deploymentName": "gpt-4o",
        "system_msg": system_message,
        "user_msg": user_message,
        "user_input": "",
        "max_tokens": 2000,
        "chat_history": []
    }
    
    headers = {
        'Content-Type': 'application/json',
        'FKLXAoaiApiKey': API_KEY
    }
    
    try:
        response = requests.post(AZURE_CHATGPT_URL, json=payload, headers=headers)
        response.raise_for_status()
        data = json.loads(response.content.decode('utf-8'))
        ai_message = data['result']
        logging.info(f"AI 回覆：{ai_message}")
        return jsonify({"response": ai_message})
    except Exception as e:
        logging.error(f"處理 API 響應時出錯: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/delete_file', methods=['POST'])
def delete_file():
    filename = request.json['filename']
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            file_upload_times.pop(filename, None)  # 從字典中移除文件記錄
            return jsonify({'message': f'文件 {filename} 已成功刪除'})
        except Exception as e:
            logging.error(f"刪除文件 {filename} 時發生錯誤: {str(e)}")
            return jsonify({'error': f'刪除文件時發生錯誤: {str(e)}'}), 500
    else:
        return jsonify({'error': '文件不存在'}), 404

def search_knowledge_base(query):
    knowledge = ""
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if filename.endswith('.pdf'):
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file_content = extract_text_from_pdf(file_path)
            if file_content:
                knowledge += f"文件 {filename} 的內容：\n{file_content}\n\n"
            else:
                logging.warning(f"無法讀取文件 {filename} 的內容")
    return knowledge

if __name__ == '__main__':
    app.run(debug=True)

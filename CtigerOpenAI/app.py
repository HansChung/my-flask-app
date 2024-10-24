# app.py
from flask import Flask, render_template, request, jsonify, session, send_from_directory, current_app
import os
from werkzeug.utils import secure_filename
import PyPDF2
import json
import logging
from datetime import datetime
from openai import OpenAI
import urllib.parse
import traceback
import re

app = Flask(__name__, static_url_path='/static')
app.secret_key = 'your_secret_key_here'  # 設置一個安全的密鑰

# 設置 Flask 的日誌級別為 ERROR，這樣可以減少一些不太重要的訊息
app.logger.setLevel(logging.ERROR)

# 設置 Werkzeug 的日誌級別為 WARNING
logging.getLogger('werkzeug').setLevel(logging.WARNING)

# 如果您使用了 OpenAI 的 API，也可以調整它的日誌級別
logging.getLogger("openai").setLevel(logging.WARNING)

# 設置日誌
logging.basicConfig(level=logging.WARNING)  # 設置全局日誌級別
logging.getLogger('your_module_name').setLevel(logging.DEBUG)  # 為特定模組設置更詳細的日誌級別
logger = logging.getLogger(__name__)

# 設置上傳文件夾
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
ALLOWED_EXTENSIONS = {'pdf'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 限制上傳大小為 16MB

# 確保上傳文件夾存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# 文件和設置
PROMPT_FILE = 'prompts.txt'
SETTINGS_FILE = 'settings.json'

# 創建一個字典來存儲文件上傳時間
file_upload_times = {}

def load_prompts():
    if os.path.exists(PROMPT_FILE):
        with open(PROMPT_FILE, 'r', encoding='utf-8') as file:
            return [line.strip() for line in file if line.strip()]
    return []

def save_prompts(prompts):
    with open(PROMPT_FILE, 'w', encoding='utf-8') as file:
        for prompt in prompts:
            file.write(prompt + '\n')

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, 'r') as file:
            return json.load(file)
    return {"api_key": "", "model": "gpt-3.5-turbo"}

def save_settings(settings):
    with open(SETTINGS_FILE, 'w') as file:
        json.dump(settings, file)

prompts = load_prompts()
settings = load_settings()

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
    return render_template('admin.html', files=files, prompts=prompts, settings=settings)

@app.errorhandler(404)
def page_not_found(e):
    logger.error(f"404 error: {request.url}")
    return jsonify(error="404 Not Found"), 404

@app.errorhandler(Exception)
def handle_exception(e):
    logger.error(f"Unhandled exception: {str(e)}")
    return jsonify(error=str(e)), 500

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': '沒有文件部分'}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '沒有選擇文件'}), 400
        if file and allowed_file(file.filename):
            filename = secure_filename_with_chinese(file.filename)
            # 使用 UTF-8 編碼文件名
            encoded_filename = urllib.parse.quote(filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], encoded_filename)
            file.save(file_path)
            upload_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return jsonify({
                'message': '文件上傳成功',
                'filename': filename,
                'encoded_filename': encoded_filename,
                'upload_time': upload_time
            }), 200
        return jsonify({'error': '不允許的文件類型'}), 400
    except Exception as e:
        app.logger.error(f"Upload error: {str(e)}")
        app.logger.error(traceback.format_exc())
        return jsonify({'error': f'上傳過程中發生錯誤: {str(e)}'}), 500

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data['message']
    chat_history = data.get('history', [])
    
    # 搜索知識庫
    knowledge = search_knowledge_base(user_message)
    
    # 添加自定義 prompts 到知識庫
    custom_prompts = "\n".join(prompts)
    
    client = OpenAI(api_key=settings['api_key'])
    
    try:
        # 準備消息列表，包括歷史記錄
        messages = [
            {"role": "system", "content": f"你是一個專業的助手，並且要用台灣常用的繁體中文輸出。使用以下信息來回答問題：\n{knowledge}\n\n自定義指令：\n{custom_prompts}"},
        ] + chat_history + [
            {"role": "user", "content": user_message}
        ]
        
        response = client.chat.completions.create(
            model=settings['model'],
            messages=messages
        )
        
        ai_message = response.choices[0].message.content
        
        return jsonify({"response": ai_message})
    except Exception as e:
        logging.error(f"處理 API 響應時出錯: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/file_list')
def file_list():
    files = []
    for encoded_filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if encoded_filename.lower().endswith('.pdf'):
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], encoded_filename)
            upload_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")
            # 解碼文件名
            filename = urllib.parse.unquote(encoded_filename)
            files.append({
                'name': filename,
                'encoded_name': encoded_filename,
                'upload_time': upload_time
            })
    return jsonify(files)

@app.route('/delete_file', methods=['POST'])
def delete_file():
    encoded_filename = request.json['filename']
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], encoded_filename)
    if os.path.exists(file_path):
        os.remove(file_path)
        filename = urllib.parse.unquote(encoded_filename)
        return jsonify({'message': f'文件 {filename} 已成功刪除'}), 200
    return jsonify({'error': '文件不存在'}), 404

def search_knowledge_base(query):
    # 這裡實現搜索邏輯
    # 簡單示例：返回所有PDF文件的內容
    knowledge = ""
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if filename.endswith('.pdf'):
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            knowledge += extract_text_from_pdf(file_path) + "\n\n"
    return knowledge

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path):
    with open(file_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

@app.route('/add_prompt', methods=['POST'])
def add_prompt():
    prompt = request.json['prompt']
    if prompt not in prompts:
        prompts.append(prompt)
        save_prompts(prompts)
        return jsonify({'message': 'Prompt 添加成功'})
    return jsonify({'error': 'Prompt 已存在'})

@app.route('/delete_prompt', methods=['POST'])
def delete_prompt():
    prompt = request.json['prompt']
    if prompt in prompts:
        prompts.remove(prompt)
        save_prompts(prompts)
        return jsonify({'message': 'Prompt 刪除成功'})
    return jsonify({'error': 'Prompt 不存在'})

@app.route('/update_settings', methods=['POST'])
def update_settings():
    global settings
    new_settings = request.json
    if 'api_key' in new_settings and 'model' in new_settings:
        settings['api_key'] = new_settings['api_key']
        settings['model'] = new_settings['model']
        save_settings(settings)
        return jsonify({'message': '設置更新成功'})
    else:
        return jsonify({'error': '無效的設置數據'}), 400

@app.route('/clear_history', methods=['POST'])
def clear_history():
    session['chat_history'] = []
    return jsonify({"message": "對話歷史已清除"}), 200

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

def secure_filename_with_chinese(filename):
    filename = urllib.parse.unquote(filename)  # 解碼文件名
    filename = filename.replace(' ', '_')  # 將空格替換為下劃線
    filename = re.sub(r'[^\w\.-]', '', filename)  # 移除不安全字符，但保留中文
    return filename

@app.route('/debug/routes')
def list_routes():
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            "endpoint": rule.endpoint,
            "methods": list(rule.methods),
            "route": str(rule)
        })
    return jsonify(routes)

@app.route('/some_route')
def some_route():
    logger.debug(f"Accessed route: {request.path}")
    # 路由的其餘代碼...

@app.before_request
def log_request_info():
    app.logger.warning('Headers: %s', request.headers)
    app.logger.warning('Body: %s', request.get_data())

@app.after_request
def log_response_info(response):
    app.logger.warning('Response Status: %s', response.status)
    app.logger.warning('Response Headers: %s', response.headers)
    return response

if __name__ == '__main__':
    app.run(debug=True)  # 保留 Debug 模式

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_migrate import Migrate
from models import db, User
from werkzeug.security import generate_password_hash
import requests
import re
import os
import PyPDF2
import io
import pandas as pd
import numpy as np
from scipy import stats
import json
import logging
import html

logging.basicConfig(level=logging.INFO)

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder=os.path.abspath('static'))
    app.config.from_object('config.Config')
    app.config['JSON_AS_ASCII'] = False

    # 初始化 SQLAlchemy
    db.init_app(app)

    # 初始化 Flask-Migrate
    migrate = Migrate(app, db)

    # 初始化 Flask-Login
    login_manager = LoginManager(app)
    login_manager.login_view = 'login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    AZURE_OPENAI_ENDPOINT = 'https://aoai.az.tku.edu.tw/api/Chat'
    AZURE_OPENAI_KEY = 'B4455261-8BD0-4B75-B3FA-C5F6B47FCA8A'
    AZURE_OPENAI_DEPLOYMENT = 'gpt-4o'

    def call_azure_openai(prompt, system_msg, max_tokens=2000):
        try:
            headers = {
                'Content-Type': 'application/json; charset=utf-8',
                'FKLXAoaiApiKey': AZURE_OPENAI_KEY
            }
            data = {
                'deploymentName': AZURE_OPENAI_DEPLOYMENT,
                'system_msg': system_msg,
                'user_msg': prompt,
                'user_input': "",
                'max_tokens': max_tokens,
                'chat_history': []
            }
            response = requests.post(AZURE_OPENAI_ENDPOINT, headers=headers, json=data)
            response.encoding = 'utf-8'
            response.raise_for_status()
            result = response.json()
            
            if 'content' in result:
                return result['content']
            elif 'result' in result:
                return result['result']
            elif 'choices' in result and len(result['choices']) > 0 and 'message' in result['choices'][0]:
                return result['choices'][0]['message']['content']
            else:
                raise ValueError('Unexpected API response structure')
        except requests.RequestException as e:
            app.logger.error(f"Error calling Azure OpenAI API: {str(e)}")
            raise Exception(f"Error calling Azure OpenAI API: {str(e)}")

    def extract_text_from_pdf(pdf_file):
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_file.read()))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/favicon.ico')
    def favicon():
        return send_from_directory(os.path.join(app.root_path, 'static'),
                                   'favicon.ico', mimetype='image/vnd.microsoft.icon')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            username = request.form['username']
            email = request.form['email']
            password = request.form['password']
            confirm_password = request.form['confirm_password']

            if password != confirm_password:
                flash('密碼不匹配')
                return redirect(url_for('register'))

            existing_user = User.query.filter_by(username=username).first()
            if existing_user:
                flash('用戶名已存在')
                return redirect(url_for('register'))

            existing_email = User.query.filter_by(email=email).first()
            if existing_email:
                flash('電子郵件已被使用')
                return redirect(url_for('register'))

            user = User(username=username, email=email)
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()

            flash('註冊成功，請登錄')
            return redirect(url_for('login'))

        return render_template('register.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        
        if request.method == 'POST':
            username = request.form['username']
            password = request.form['password']
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                login_user(user)
                flash('登入成功！')
                return redirect(url_for('dashboard'))
            else:
                flash('無效的用戶名或密碼')
        
        return render_template('login.html')

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('已成功登出')
        return redirect(url_for('index'))

    @app.route('/dashboard')
    @login_required
    def dashboard():
        return render_template('dashboard.html')

    @app.route('/generate_questions', methods=['POST'])
    @login_required
    def generate_questions():
        try:
            data = request.form
            keyword = data.get('keyword', '')
            single_choice_count = int(data.get('singleChoiceCount', 0))
            multiple_choice_count = int(data.get('multipleChoiceCount', 0))
            true_false_count = int(data.get('trueFalseCount', 0))
            use_keyword = data.get('useKeyword') == 'true'

            pdf_file = request.files.get('pdfFile')
            pdf_text = ""
            if pdf_file and pdf_file.filename.endswith('.pdf'):
                pdf_text = extract_text_from_pdf(pdf_file)

            prompt = ''
            if pdf_text:
                if use_keyword and keyword:
                    prompt = f"請根據以下PDF內容，使用台灣常用的繁體中文生成關於「{keyword}」的題目。"
                else:
                    prompt = "請根據以下PDF內容，使用台灣常用的繁體中文生成題目。"
                prompt += f"\n\nPDF內容：{pdf_text[:1000]}..."
            else:
                prompt = f"請使用台灣常用的繁體中文生成關於「{keyword}」的題目。"

            prompt += f"\n\n請生成 {single_choice_count} 道單選題, {multiple_choice_count} 道複選題, 和 {true_false_count} 道是非題。"
            prompt += """
    \n\n請按照以下格式生成每個題目：
    【單選題】問題內容
    *
    A. 選項A
    (*)B. 選項B
    C. 選項C
    D. 選項D
    ## 正確答案為 B
    天人合一觀念主張人與自然的和諧發展

    【複選題】問題內容
    *
    [*]A. 選項A
    [*]B. 選項B
    C. 選項C
    D. 選項D
    E. 選項E
    ## 正確答案為 AB，選項A/選項B為答案解釋

    【是非題】問題內容
    *
    A. 是
    (*)B. 否
    ## 答案解釋：簡要解釋為什麼這是正確答案

    請確保使用台灣常用的繁體中文詞彙和表達方式。"""

            system_msg = "你是一個專業的教育測驗出題者，專門設計選擇題。請使用台灣常用的繁體中文。"
            
            result = call_azure_openai(prompt, system_msg)
            app.logger.info(f"Generated questions: {result}")
            return jsonify({'result': result}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_questions: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/free_chat', methods=['POST'])
    @login_required
    def free_chat():
        try:
            data = request.json
            if not data or 'message' not in data:
                return jsonify({'error': 'No message provided'}), 400

            system_msg = "你是一個幫助學生學習的AI助手。請使用台灣常用的繁體中文，以通俗易懂的方式回答問題。"
            result = call_azure_openai(data['message'], system_msg)
            return jsonify({'result': result}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in free_chat: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/generate_lesson_plan', methods=['POST'])
    @login_required
    def generate_lesson_plan():
        try:
            data = request.json
            if not data:
                return jsonify({'error': 'No JSON data provided'}), 400

            topic = data.get('topic', '')
            grade = data.get('grade', '')
            duration = data.get('duration', '')
            teaching_mode = data.get('teachingMode', '')

            prompt = f"請使用台灣常用的繁體中文為以下主題生成一個教案：\n主題：{topic}\n年級：{grade}\n時長：{duration}\n教學方式：{teaching_mode}\n\n請包括教學目標、教學流程和評估方式，並確保內容適合該年級學生。請使用台灣的教育術語和表達方式。"
            system_msg = "你是一位專業的台灣教師，擅長編寫詳細的教案。請使用台灣常用的繁體中文和教育術語。"
            
            result = call_azure_openai(prompt, system_msg)
            return jsonify({'result': result}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_lesson_plan: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/generate_mind_map', methods=['POST'])
    @login_required
    def generate_mind_map():
        try:
            topic = request.form.get('topic', '')
            depth = int(request.form.get('depth', 3))
            pdf_file = request.files.get('pdfFile')
            
            if pdf_file and pdf_file.filename.endswith('.pdf'):
                pdf_text = extract_text_from_pdf(pdf_file)
                prompt = f"基於以下PDF內容,為主題「{topic}」生成一個深度為 {depth} 層的心智圖。\n\nPDF內容：{pdf_text[:2000]}..."
            else:
                prompt = f"請使用台灣常用的繁體中文為主題「{topic}」生成一個深度為 {depth} 層的心智圖。"

            prompt += """使用 Mermaid 語法,請只返回 Mermaid 代碼,不要包含任何其他解釋或文字。格式如下：

    mindmap
      root((主題))
        大項目1
          子項目1
          子項目2
        大項目2
          子項目3
          子項目4

    請確保生成的心智圖內容豐富、結構清晰,並且適合教育用途。使用台灣常見的詞彙和概念。不要包含 ```mermaid 和 ``` 標記。"""

            system_msg = "你是一位專業的台灣教育工作者,擅長使用心智圖組織和呈現知識。請使用台灣常用的繁體中文。"
            
            content = call_azure_openai(prompt, system_msg)

            # 移除所有的 ``` 標記
            content = content.replace('```mermaid', '').replace('```', '').strip()

            # 確保內容以 "mindmap" 開頭
            if not content.startswith('mindmap'):
                content = 'mindmap\n' + content

            return jsonify({'result': {'type': 'mermaid', 'content': content}}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_mind_map: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}


    @app.route('/analyze_t_test', methods=['POST'])
    @login_required
    def analyze_t_test():
        try:
            csv_file = request.files.get('csvFile')
            test_type = request.form.get('testType')
            
            if not csv_file or not test_type:
                return jsonify({'error': '缺少CSV文件或測試類型'}), 400

            # 讀取CSV文件
            try:
                df = pd.read_csv(csv_file)
            except Exception as e:
                app.logger.error(f"Error reading CSV file: {str(e)}")
                return jsonify({'error': '無法讀取CSV文件，請確保文件格式正確'}), 400

            # 驗證數據
            if df.shape[1] < 2:
                return jsonify({'error': 'CSV文件必須至少包含兩列數據'}), 400

            # ���行t檢定
            try:
                if test_type == 'independent':
                    group1 = df.iloc[:, 0].dropna()
                    group2 = df.iloc[:, 1].dropna()
                    t_stat, p_value = stats.ttest_ind(group1, group2)
                elif test_type == 'dependent':
                    group1 = df.iloc[:, 0]
                    group2 = df.iloc[:, 1]
                    t_stat, p_value = stats.ttest_rel(group1, group2)
                else:
                    return jsonify({'error': '無效的測試類型'}), 400
            except Exception as e:
                app.logger.error(f"Error performing t-test: {str(e)}")
                return jsonify({'error': '執行t檢定時發生錯誤，請確據格式正確'}), 400

            # 生成報告
            report_prompt = f"""
            我剛剛進行了一個{'獨立' if test_type == 'independent' else '相依'}樣本t檢定。
            t統計量為{t_stat:.4f}，p值為{p_value:.4f}。
            請根據這些結果撰寫一份簡短的分析報告，包括:
            1. 結果的統計學意義
            2. 對原假設的影響
            3. 實際應用中的含義
            請使用通俗易懂的語言，面向非專業讀者。
            """
            
            system_msg = "你是一位專業的統計學家，擅長解釋統計分析結果。請使用台灣常用的繁體中文。"
            try:
                report_content = call_azure_openai(report_prompt, system_msg)
            except Exception as e:
                app.logger.error(f"Error generating report: {str(e)}")
                return jsonify({'error': '生成報告時發生錯誤'}), 500

            return jsonify({
                'result': {
                    't_stat': t_stat,
                    'p_value': p_value,
                    'report': report_content
                }
            }), 200
        except Exception as e:
            app.logger.error(f"Unexpected error in analyze_t_test: {str(e)}")
            return jsonify({'error': '處理請求時發生意外錯誤'}), 500

    @app.route('/perform_t_test', methods=['POST'])
    def perform_t_test():
        if 'tTestFile' not in request.files:
            return jsonify({'error': '沒有上傳文件'}), 400
        
        file = request.files['tTestFile']
        if file.filename == '':
            return jsonify({'error': '沒有選擇文件'}), 400

        # 從請求中獲取 test_type
        test_type = request.form.get('testType', 'independent')

        if file:
            try:
                df = pd.read_csv(file)
                group1 = df.iloc[:, 0].dropna()
                group2 = df.iloc[:, 1].dropna()
                
                # 根據 test_type 選擇適當的 t 檢定
                if test_type == 'independent':
                    t_statistic, p_value = stats.ttest_ind(group1, group2)
                elif test_type == 'dependent':
                    t_statistic, p_value = stats.ttest_rel(group1, group2)
                else:
                    return jsonify({'error': '無效的測試類型'}), 400
                
                conclusion = "有顯著差異" if p_value < 0.05 else "沒有顯著差異"
                
                prompt = f"""
                請根據以下 t 檢定結果撰寫一份簡短的分析報告，並且要說明使用哪一個 t 檢定：
                
                t 值：{t_statistic:.4f}
                p 值：{p_value:.4f}
                結論：{conclusion}
                
                t 檢定類型：{'獨立' if test_type == 'independent' else '相依'}
                
                組別1的平均值：{group1.mean():.4f}
                組別2的平均值：{group2.mean():.4f}
                組別1的標準差：{group1.std():.4f}
                組別2的標準差：{group2.std():.4f}
                
                請用中文撰寫報告，包括結果解釋、實際意義和可能的建議。
                """
                
                logging.info("正在調用 Azure ChatGPT API")
                analysis_report = get_azure_chatgpt_response(prompt)
                logging.info("已收到 Azure ChatGPT API 響應")
                logging.info(f"分析報告內容: {analysis_report}")
                
                return jsonify({
                    't_statistic': float(t_statistic),
                    'p_value': float(p_value),
                    'conclusion': conclusion,
                    'analysis_report': analysis_report
                })
            except Exception as e:
                logging.error(f"處理 t 檢定時發生錯誤: {e}")
                return jsonify({'error': f'處理 t 檢定時發生錯誤: {str(e)}'}), 500

        return jsonify({'error': '處理文件時發生錯誤'}), 500

    def get_azure_chatgpt_response(prompt):
        url = 'https://aoai.az.tku.edu.tw/api/Chat'
        headers = {
            'Content-Type': 'application/json',
            'FKLXAoaiApiKey': 'B4455261-8BD0-4B75-B3FA-C5F6B47FCA8A'
        }
        data = {
            'deploymentName': "gpt-4o",
            'system_msg': "你是一個專業的統計分析師，擅長解釋 t 檢定結果。",
            'user_msg': prompt,
            'user_input': "",
            'max_tokens': 2000,
            'chat_history': []
        }
        
        try:
            logging.info(f"正在發送請求到 Azure OpenAI API: {url}")
            response = requests.post(url, headers=headers, json=data)
            logging.info(f"響應狀態碼: {response.status_code}")
            
            response.raise_for_status()
            response_json = response.json()
            
            if 'result' in response_json:
                # 解碼 HTML 實體，然後解碼 UTF-8
                decoded_result = html.unescape(response_json['result'])
                utf8_decoded_result = decoded_result.encode('latin1').decode('utf-8')
                return utf8_decoded_result
            else:
                return f"無法找到預期的響應結構。完整響應：{json.dumps(response_json, ensure_ascii=False)}"
        
        except requests.exceptions.RequestException as e:
            logging.error(f"API 請求錯誤: {e}")
            return f"無法生成析報告。錯誤: {str(e)}"
        except json.JSONDecodeError as e:
            logging.error(f"解析 JSON 響應時出錯: {e}")
            return f"無法解析 API 響應。原始響應：{response.text}"
        except Exception as e:
            logging.error(f"未知錯誤: {e}")
            return "生成分析報告時發生未知錯誤。"

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('500.html'), 500

    @app.route('/generate_discussion_feedback', methods=['POST'])
    def generate_discussion_feedback():
        try:
            data = request.json
            student_comment = data.get('studentComment', '')
            course_context = data.get('courseContext', '')

            prompt = f"""
            作為一位經驗豐富的教育工作者,請針對以下學生評論提供建設性的回饋。
            
            學生評論: {student_comment}
            
            課程背景: {course_context}
            
            請提供簡潔、具體的建議,不要重複學生的原文。回饋應包括:
            1. 對學生觀點的簡短評價
            2. 2-3點具體的改進或深化建議
            3. 鼓勵性的結束語
            不要給予標題,條列式,要像回覆e-mail
            
            請使用專業但友善的語氣,並確保回饋與課程背景相關。
            """

            system_msg = "你是一位專業的大學教授,擅長為學生提供建設性的回饋。請使用台灣常用的繁體中文。"
            
            feedback = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': feedback}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_discussion_feedback: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/evaluate_code', methods=['POST'])
    def evaluate_code():
        try:
            data = request.json
            student_code = data.get('studentCode', '')
            language = data.get('language', '')

            prompt = f"""
            請評估以下{language}程式碼，並提供以下內容：
            1. 0-100的評分
            2. 代碼的優點
            3. 需要改進的地方
            4. 具體的改進建議
            5. 總結

            學生代碼：
            ```{language}
            {student_code}
            ```

            請使用繁體中文回答，並保持專業、友善的語氣。
            """

            system_msg = "你是一位經驗豐富的程式設計教師，擅長評估和指導學生的程式碼。請使用台灣常用的繁體中文。"
            
            evaluation = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': evaluation}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in evaluate_code: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/generate_assignment', methods=['POST'])
    @login_required
    def generate_assignment():
        try:
            data = request.json
            course_subject = data.get('courseSubject', '')
            grade_level = data.get('gradeLevel', '')
            difficulty_level = data.get('difficultyLevel', '')
            assignment_type = data.get('assignmentType', '')

            prompt = f"""
            請為以下條件生成一份作業：
            課程科目：{course_subject}
            年級：{grade_level}
            難度：{difficulty_level}
            作業類型：{assignment_type}

            請提供以下內容：
            1. 作業標題
            2. 作業說明
            3. 具體要求（至少3點）
            4. 評分標準（至少3點）
            5. 預計完成時間

            請使用繁體中文，並確保作業內容適合該年級學生。
            """

            system_msg = "你是一位經驗豐富的教師，擅長設計適合不同年級和難度的作業。請使用台灣常用的繁體中文。"
            
            assignment = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': assignment}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_assignment: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    return app

# 創建應用實例
app = create_app()

# 在此之後定義您的模型和路由

if __name__ == '__main__':
    app.run(debug=app.config['DEBUG'])

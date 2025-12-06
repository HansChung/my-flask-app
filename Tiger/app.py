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
            role = request.form.get('role', 'student')
            real_name = request.form.get('real_name', '')
            student_id = request.form.get('student_id', '')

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

            user = User(
                username=username, 
                email=email,
                role=role,
                real_name=real_name if real_name else None,
                student_id=student_id if student_id and role == 'student' else None
            )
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
        # 根據角色導向專屬儀表板
        if current_user.is_admin():
            return redirect(url_for('admin.admin_dashboard'))
        elif current_user.is_teacher():
            return redirect(url_for('role.teacher_dashboard'))
        elif current_user.is_parent():
            return redirect(url_for('role.parent_dashboard'))
        else:
            return redirect(url_for('role.student_dashboard'))

    @app.route('/generate_questions', methods=['POST'])
    @login_required
    def generate_questions():
        try:
            data = request.form
            keyword = data.get('keyword', '')
            single_choice_count = int(data.get('singleChoiceCount', 0))
            multiple_choice_count = int(data.get('multipleChoiceCount', 0))
            true_false_count = int(data.get('trueFalseCount', 0))
            short_answer_count = int(data.get('shortAnswerCount', 0))
            use_keyword = data.get('useKeyword') == 'true'
            language = data.get('language', 'zh-TW')

            pdf_content = ""
            if 'pdfFile' in request.files:
                pdf_file = request.files['pdfFile']
                if pdf_file and pdf_file.filename.endswith('.pdf'):
                    pdf_content = extract_text_from_pdf(pdf_file)

            system_messages = {
                'zh-TW': "你是一位專業的教育工作者，擅長出題。請使用繁體中文。",
                'en': "You are a professional educator skilled in creating questions. Please use English.",
                'ja': "あなたは質問作成に長けたプロの教育者です。日本語で回答してください。",
                'ko': "당신은 문 만들기에 능숙한 전문 교육자입니다. 한국어로 답변해 주세요.",
                'es': "Eres un educador profesional especializado en crear preguntas. Por favor, usa español.",
                'de': "Sie sind ein professioneller Pädagoge, der sich auf die Erstellung von Fragen spezialisiert hat. Bitte verwenden Sie Deutsch.",
                'fr': "Vous êtes un éducateur professionnel spécialisé dans la création de questions. Veuillez utiliser le français.",
                'ru': "Вы профессиональный педагог, специализирующийся на создании вопросов. Пожалуйста, используйте русский язык."
            }
            
            format_instructions = {
                'zh-TW': """
                請按照以下格式生成題目：

                [單選題] 問題內容
                *
                A. 選項A
                (*)B. 選項B
                C. 選項C
                D. 選項D
                ## 正確答案為 B
                簡短的答案解釋

                [複選題] 問題內容
                *
                [*]A. 選項A
                [*]B. 選項B
                C. 選項C
                D. 選項D
                E. 選項E
                ## 正確答案為 AB，簡短的答案解釋

                [是非題] 問題內容
                *
                A. 是
                <*>B. 否
                ## 簡短的答解釋

                [簡答題] 問題內容
                ## 簡短的答案
                """,
                'en': """
                Please generate questions in the following format:

                [Single Choice] Question content
                *
                A. Option A
                (*)B. Option B
                C. Option C
                D. Option D
                ## The correct answer is B
                Brief explanation of the answer

                [Multiple Choice] Question content
                *
                [*]A. Option A
                [*]B. Option B
                C. Option C
                D. Option D
                E. Option E
                ## The correct answers are A and B, brief explanation

                [True/False] Question content
                *
                A. True
                <*>B. False
                ## Brief explanation of the answer

                [Short Answer] Question content
                ## Brief answer
                """,
                'ja': """
                以下の形式で問題を生成してください：

                [単一選択問題] 問題内容
                *
                A. 選択肢A
                (*)B. 選択肢B
                C. 選択肢C
                D. 選択肢D
                ## 正解はBです。解説

                [複数選択問題] 問題内容
                *
                [*]A. 選択肢A
                [*]B. 選択肢B
                C. 選択肢C
                D. 選択肢D
                E. 選択肢E
                ## 正解はAとBです。解説

                [判断問題] 問題内容
                *
                A. 正しい
                <*>B. 間違っている
                ## 解説

                [簡答問題] 問題内容
                ## 簡潔な回答
                """,
                'ko': """
                다음 형식로 문제를 생성해 주세요:

                [단일 선택 문제] 문제 내용
                *
                A. 선택지 A
                (*)B. 선택지 B
                C. 선택지 C
                D. 선택지 D
                ## 정답은 B입니다. 답변 설명

                [다중 선택 문제] 문제 내용
                *
                [*]A. 선택지 A
                [*]B. 선택지 B
                C. 선택지 C
                D. 선택지 D
                E. 선택지 E
                ## 정답은 A와 B입니다. 답변 설명

                [참/거짓 문제] 문제 내용
                *
                A. 참
                <*>B. 거짓
                ## 답변 설명

                [주관식 문제] 문제 내용
                ## 간략한 답변
                """,
                'es': """
                Por favor, genera las preguntas en el siguiente formato:

                [Opción única] Contenido de la pregunta
                *
                A. Opción A
                (*)B. Opción B
                C. Opción C
                D. Opción D
                ## La respuesta correcta es B
                Breve explicación de la respuesta

                [Opción múltiple] Contenido de la pregunta
                *
                [*]A. Opción A
                [*]B. Opción B
                C. Opción C
                D. Opción D
                E. Opción E
                ## Las respuestas correctas son A y B, breve explicación

                [Verdadero/Falso] Contenido de la pregunta
                *
                A. Verdadero
                <*>B. Falso
                ## Breve explicación de la respuesta

                [Pregunta corta] Contenido de la pregunta
                ## Breve respuesta
                """,
                'de': """
                Bitte generieren Sie Fragen im folgenden Format:

                [Einzelwahlaufgabe] Fragestellung
                *
                A. Antwortmöglichkeit A
                (*)B. Antwortmöglichkeit B
                C. Antwortmöglichkeit C
                D. Antwortmöglichkeit D
                ## Die richtige Antwort ist B
                Kurze Erklärung der Antwort

                [Mehrfachwahlaufgabe] Fragestellung
                *
                [*]A. Antwortmöglichkeit A
                [*]B. Antwortmöglichkeit B
                C. Antwortmöglichkeit C
                D. Antwortmöglichkeit D
                E. Antwortmöglichkeit E
                ## Die richtigen Antworten sind A und B, kurze Erklärung

                [Wahr/Falsch] Fragestellung
                *
                A. Wahr
                <*>B. Falsch
                ## Kurze Erklärung der Antwort

                [Kurze Antwort] Fragestellung
                ## Kurze Antwort
                """,
                'fr': """
                Veuillez générer les questions dans le format suivant :

                [Question à choix unique] Contenu de la question
                *
                A. Option A
                (*)B. Option B
                C. Option C
                D. Option D
                ## La réponse correcte est B
                Brève explication de la réponse

                [Question à choix multiples] Contenu de la question
                *
                [*]A. Option A
                [*]B. Option B
                C. Option C
                D. Option D
                E. Option E
                ## Les réponses correctes sont A et B, brève explication

                [Vrai/Faux] Contenu de la question
                *
                A. Vrai
                <*>B. Faux
                ## Brève explication de la réponse

                [Question courte] Contenu de la question
                ## Brève réponse
                """,
                'ru': """
                Пожалуйста, сгенерируйте вопросы в следующем формате:

                [Вопрос с одним вариантом ответа] Содержание вопроса
                *
                A. Вариант A
                (*)B. Вариант B
                C. Вариант C
                D. Вариант D
                ## Правильный ответ: B
                Краткое объяснение ответа

                [Вопрос с неколькими вариантами ответа] Содержание вопроса
                *
                [*]A. Вариант A
                [*]B. Вариант B
                C. Вариант C
                D. Вариант D
                E. Вариант E
                ## Правильные ответы: A и B, краткое объяснение

                [Вопрос типа правда/ложь] Содержание вопроса
                *
                A. Истина
                <*>B. Ложь
                ## Краткое объяснение ответа

                [Короткий ответ] Содержание вопроса
                ## Короткий ответ
                """
            }

            prompts = {
                'zh-TW': f"請生成 {single_choice_count} 道單選題, {multiple_choice_count} 道複選題, {true_false_count} 道是非題, 和 {short_answer_count} 道簡答題。\n\n" + format_instructions['zh-TW'],
                'en': f"Please generate {single_choice_count} single-choice questions, {multiple_choice_count} multiple-choice questions, {true_false_count} true/false questions, and {short_answer_count} short answer questions.\n\n" + format_instructions['en'],
                'ja': f"単一選択問題を{single_choice_count}問、複数選択問題を{multiple_choice_count}問、真偽問題を{true_false_count}問、簡答問題を{short_answer_count}問てださい\n\n" + format_instructions['ja'],
                'ko': f"단일 선택 문제 {single_choice_count}개, 다중 선택 문제 {multiple_choice_count}개, 참/거짓 문제 {true_false_count}개, 주관식 문제 {short_answer_count}개를 성해 주세요.\n\n" + format_instructions['ko'],
                'es': f"Por favor, genera {single_choice_count} preguntas de opción única, {multiple_choice_count} preguntas de opción múltiple, {true_false_count} preguntas de verdadero/falso y {short_answer_count} preguntas de respuesta corta.\n\n" + format_instructions['es'],
                'de': f"Bitte generieren Sie {single_choice_count} Einzelwahlaufgaben, {multiple_choice_count} Mehrfachwahlaufgaben, {true_false_count} Wahr/Falsch-Aufgaben und {short_answer_count} Kurzantwortaufgaben.\n\n" + format_instructions['de'],
                'fr': f"Veuillez générer {single_choice_count} questions à choix unique, {multiple_choice_count} questions à choix multiples, {true_false_count} questions vrai/faux et {short_answer_count} questions à réponse courte.\n\n" + format_instructions['fr'],
                'ru': f"Пожалуйста, сгенерируйте {single_choice_count} вопросов с одним вариантом ответа, {multiple_choice_count} вопросов с несколькими вариантами ответа, {true_false_count} вопросов типа правда/ложь и {short_answer_count} вопросов с коротким ответом.\n\n" + format_instructions['ru']
            }

            system_msg = system_messages.get(language, system_messages['zh-TW'])
            prompt = prompts.get(language, prompts['zh-TW'])

            if use_keyword and keyword:
                keyword_prompts = {
                    'zh-TW': f"請使用關鍵字「{keyword}」作為主題。",
                    'en': f"Please use the keyword '{keyword}' as the theme.",
                    'ja': f"キーワード「{keyword}」をテーマとして使用してください。",
                    'ko': f"키워드 '{keyword}'를 주제로 사용해 주세요.",
                    'es': f"Por favor, utiliza la palabra clave '{keyword}' como tema.",
                    'de': f"Bitte verwenden Sie das Schlüsselwort '{keyword}' als Thema.",
                    'fr': f"Veuillez utiliser le mot-clé '{keyword}' comme thème.",
                    'ru': f"Пожалуйста, используйте ключевое слово '{keyword}' в качестве темы."
                }
                prompt += " " + keyword_prompts.get(language, keyword_prompts['zh-TW'])

            prompt = f"""
            {prompts[language]}

            關鍵字: {keyword if use_keyword else '不使用關鍵字'}
            
            PDF內容: {pdf_content[:500] + '...' if pdf_content else '未提供PDF'}

            請根據以上信息生成題目。如果提供了PDF內容,請主要基於PDF內容出題。如果沒有提供PDF內容,則使用關鍵字(如果有的話)來生成題目。
            """

            questions = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': questions}), 200, {'Content-Type': 'application/json; charset=utf-8'}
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

            system_msg = "你是一個幫助教師教學的AI助手。請使用台灣常用的繁體中文，以通俗易懂的方式回答問題。"
            result = call_azure_openai(data['message'], system_msg)
            return jsonify({'result': result}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in free_chat: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/generate_lesson_plan', methods=['POST'])
    @login_required
    def generate_lesson_plan():
        try:
            app.logger.info("開始生成課程計畫")
            data = request.json
            subject = data.get('subject', '')
            grade = data.get('grade', '')
            topic = data.get('topic', '')
            duration = data.get('duration', '')
            teaching_method = data.get('teachingMethod', '')

            app.logger.info(f"接收到的數據: {data}")

            if not all([subject, grade, topic, duration, teaching_method]):
                return jsonify({'message': '請提供所有必要的信息：科目、年級、單元主題、教學時間和教學方。'}), 200

            system_msg = "你是一位經驗豐富的教育工作者，擅長設計課程計畫。"

            prompt = f"""
            請為以下條件設計一份詳細的課程計畫：
            
            科目：{subject}
            系所/年級：{grade}
            單元主題：{topic}
            教學時間：{duration}
            教學方式：{teaching_method}

            提供以下內容：
            1. 課程目標（3-5個）
            2. 教學重點
            3. 教學活動流程（包括時間分配）
            4. 使用的教學資源和教具
            5. 評量方式
            6. 延伸活動或作業

            請確保課程計畫符合指定的教學方式，並適合該年級學生的認知水平。
            """

            app.logger.info("調用 Azure OpenAI API")
            lesson_plan = call_azure_openai(prompt, system_msg)
            
            app.logger.info("課程計畫生成完成")
            return jsonify({'result': lesson_plan}), 200

        except Exception as e:
            app.logger.error(f"生成課程計畫時發生錯誤: {str(e)}")
            return jsonify({'error': str(e)}), 500

    @app.route('/generate_mind_map', methods=['POST'])
    @login_required
    def generate_mind_map():
        try:
            topic = request.form.get('topic', '')
            depth = int(request.form.get('depth', 3))
            pdf_file = request.files.get('pdfFile')
            
            if pdf_file and pdf_file.filename.endswith('.pdf'):
                pdf_text = extract_text_from_pdf(pdf_file)
                prompt = f"基於以下PDF內容,為主題「{topic}」生成一個深度為 {depth} 層的心智圖。\n\nPDF容：{pdf_text[:2000]}..."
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

    請確保生成的心智圖內容豐富、結構清晰,並且適合教育用途。使用台灣常見的詞彙和概念。不要包含 _ - 以及 ```mermaid 和 ``` 標記。"""

            system_msg = "你是一位專業的台灣教育工作者,擅長使用心智圖組織和呈現知識。請使用台灣常用的繁體中文。"
            
            content = call_azure_openai(prompt, system_msg)

            # 移除所有的 ``` 標記、下劃線和連字符
            content = content.replace('```mermaid', '').replace('```', '').replace('(', '').replace(')', '').replace('_', '').replace('-', '').strip()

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

            # 行t檢定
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
            return f"無法生成析報。錯誤: {str(e)}"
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

            請使用繁體中文回答，並保持專業、友善的語氣，分數不要太嚴厲。
            """

            system_msg = "你是一位經驗豐富的程式設計教師，擅長評估和指導學生的程碼。請使用台灣常用的繁體中文。"
            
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
            subject = data.get('subject', '')
            grade = data.get('grade', '')
            topic = data.get('topic', '')
            difficulty = data.get('difficulty', '')
            language = data.get('language', 'zh-TW')
            other_language = data.get('otherLanguage', '')

            system_messages = {
                'zh-TW': "你是一位經驗豐富的教育工作者，擅長設計適合學生程度的作業。請使用繁體中文。",
                'en': "You are an experienced educator skilled in designing assignments suitable for students' levels. Please use English.",
                'es': "Eres un educador experimentado especializado en diseñar tareas adecuadas para el nivel de los estudiantes. Por favor, usa español.",
                'ru': "Вы опытный педагог, умеющий разрабатывать задания, соответствующие уровню учащихся. Пожалуйста, используйте русский язык.",
                'de': "Sie sind ein erfahrener Pädagoge, der sich auf die Gestaltung von Aufgaben spezialisiert hat, die dem Niveau der Schüler entsprechen. Bitte verwenden Sie Deutsch.",
                'ja': "あなたは学生のレベルに適した課題を設計することに長けた経験豊富な教育者です。日本語を使用してください。",
                'fr': "Vous êtes un éducateur expérimenté, habile à concevoir des devoirs adaptés au niveau des élèves. Veuillez utiliser le français.",
                'other': "You are an experienced educator skilled in designing assignments suitable for students' levels. Please use the specified language."
            }

            if language == 'other':
                system_msg = f"{system_messages['other']} The specified language is: {other_language}"
            else:
                system_msg = system_messages.get(language, system_messages['zh-TW'])

            prompt = f"""
            請為以下條件設計一份作業：
            科目：{subject}
            年級：{grade}
            主題：{topic}
            難度：{difficulty}（1-5級）

            請提供以下內容：
            1. 作業標題
            2. 作業目標（3-5個）
            3. 作業說明
            4. 具體任務或問題（至少5個）
            5. 評分標準
            6. 預計完成時間

            請確保作業難度適合指定的年級，並與主題相關。使用指定的語言撰寫作業內容。
            """

            assignment = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': assignment}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_assignment: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/generate_recommendation_letter', methods=['POST'])
    @login_required
    def generate_recommendation_letter():
        try:
            data = request.json
            student_name = data.get('studentName', '')
            student_achievements = data.get('studentAchievements', '')
            recommendation_purpose = data.get('recommendationPurpose', '')
            relationship_with_student = data.get('relationshipWithStudent', '')
            language = data.get('language', 'zh-TW')
            other_language = data.get('otherLanguage', '')

            system_messages = {
                'zh-TW': "你是一位經驗豐富的教育工作者，擅長撰寫有力的推薦函。請使用繁體中文。",
                'en': "You are an experienced educator skilled in writing powerful recommendation letters. Please use English.",
                'es': "Eres un educador experimentado especializado en escribir cartas de recomendación poderosas. Por favor, usa español.",
                'ru': "Вы опытный педагог, умеющий писать сильные рекомендательные письма. Пожалуйста, используйте русский язык.",
                'de': "Sie sind ein erfahrener Pädagoge, der sich auf das Schreiben aussagekräftiger Empfehlungsschreiben spezialisiert hat. Bitte verwenden Sie Deutsch.",
                'ja': "あなたは力強い推薦状を書くのに長けた経験豊富な教育者です。日本語を使用してください。",
                'fr': "Vous êtes un éducateur expérimenté, habile à rédiger des lettres de recommandation puissantes. Veuillez utiliser le français.",
                'other': "You are an experienced educator skilled in writing powerful recommendation letters. Please use the specified language."
            }

            # 使用選擇的語言或其他指定的語言
            if language == 'other':
                system_msg = f"{system_messages['other']} The specified language is: {other_language}"
            else:
                system_msg = system_messages.get(language, system_messages['zh-TW'])

            prompt = f"""
            請使用指定的語言為以下學生撰寫一封推薦函：
            學生姓名：{student_name}
            學生成就和特點：{student_achievements}
            推薦目的：{recommendation_purpose}
            與學生的關係：{relationship_with_student}

            請提供以下內容：
            1. 開頭問候
            2. 介紹你與學生的關係
            3. 描述學生的優點和成就（至少3點）
            4. 具體例子支持你的觀點
            5. 總結並強烈推薦
            6. 結尾

            請保持專業、真誠的語氣，並確保推薦函內容符合目的。
            """

            recommendation_letter = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': recommendation_letter}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_recommendation_letter: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    @app.route('/generate_reading_comprehension', methods=['POST'])
    @login_required
    def generate_reading_comprehension():
        try:
            data = request.json
            topic = data.get('topic', '')
            level = data.get('level', '')
            language = data.get('language', 'zh-TW')

            system_messages = {
                'zh-TW': "你是一位專業的語文教師,擅長設計閱讀理解題目。請使用繁體中文。",
                'en': "You are a professional language teacher skilled in designing reading comprehension questions. Please use English.",
                'es': "Eres un profesor de idiomas profesional especializado en diseñar preguntas de comprensión lectora. Por favor, usa español.",
                'ja': "あなたは読解問題の設計に長けたプロの語学教師です。日本語を使用してください。",
                'fr': "Vous êtes un professeur de langues professionnel spécialisé dans la conception de questions de compréhension de lecture. Veuillez utiliser le français.",
                'de': "Sie sind ein professioneller Sprachlehrer, der sich auf die Gestaltung von Leseverständnisfragen spezialisiert hat. Bitte verwenden Sie Deutsch.",
                'other': "You are a professional language teacher skilled in designing reading comprehension questions. Please use the specified language."
            }

            system_msg = system_messages.get(language, system_messages['other'])

            prompt = f"""
            請根據以下主題和難度等級生成一個閱讀測驗題組：
            主題：{topic}
            難度等級：{level}（1-5級）
            語言：{language}

            請提供以下內容：
            1. 一篇約300字的閱讀文章
            2. 5-8個重要字彙的解釋
            3. 文章摘要（約50字）
            4. 3個學思達問題（引導學生思考和討論的開放性問題）
            5. 5個閱讀理解測驗題（包括單選題和簡答題）

            請確保內容適合指定的難度等級,並使用指定的語言。
            """

            reading_comprehension = call_azure_openai(prompt, system_msg)
            
            return jsonify({'result': reading_comprehension}), 200, {'Content-Type': 'application/json; charset=utf-8'}
        except Exception as e:
            app.logger.error(f"Error in generate_reading_comprehension: {str(e)}")
            return jsonify({'error': str(e)}), 500, {'Content-Type': 'application/json; charset=utf-8'}

    # 註冊落點預測系統的 Blueprint
    try:
        from prediction_routes import prediction_bp
        app.register_blueprint(prediction_bp)
        app.logger.info("落點預測系統路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入落點預測系統路由: {str(e)}")

    # 註冊管理介面的 Blueprint
    try:
        from admin_routes import admin_bp
        app.register_blueprint(admin_bp)
        app.logger.info("管理介面路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入管理介面路由: {str(e)}")

    # 註冊爬蟲功能的 Blueprint
    try:
        from scraper_routes import scraper_bp
        app.register_blueprint(scraper_bp)
        app.logger.info("爬蟲功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入爬蟲功能路由: {str(e)}")

    # 註冊進階功能的 Blueprint
    try:
        from advanced_routes import advanced_bp
        app.register_blueprint(advanced_bp)
        app.logger.info("進階功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入進階功能路由: {str(e)}")

    # 註冊 AI 建議功能的 Blueprint
    try:
        from ai_routes import ai_bp
        app.register_blueprint(ai_bp)
        app.logger.info("AI 建議功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入 AI 建議功能路由: {str(e)}")

    # 註冊多模擬考分析功能的 Blueprint
    try:
        from multi_exam_routes import multi_exam_bp
        app.register_blueprint(multi_exam_bp)
        app.logger.info("多模擬考分析功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入多模擬考分析功能路由: {str(e)}")

    # 註冊報告生成功能的 Blueprint
    try:
        from report_routes import report_bp
        app.register_blueprint(report_bp)
        app.logger.info("報告生成功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入報告生成功能路由: {str(e)}")

    # 註冊資料驗證功能的 Blueprint
    try:
        from validator_routes import validator_bp
        app.register_blueprint(validator_bp)
        app.logger.info("資料驗證功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入資料驗證功能路由: {str(e)}")

    # 註冊批量操作功能的 Blueprint
    try:
        from batch_routes import batch_bp
        app.register_blueprint(batch_bp)
        app.logger.info("批量操作功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入批量操作功能路由: {str(e)}")

    # 註冊錄取結果驗證功能的 Blueprint
    try:
        from verification_routes import verification_bp
        app.register_blueprint(verification_bp)
        app.logger.info("錄取結果驗證功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入錄取結果驗證功能路由: {str(e)}")

    # 註冊同儕比較功能的 Blueprint
    try:
        from peer_routes import peer_bp
        app.register_blueprint(peer_bp)
        app.logger.info("同儕比較功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入同儕比較功能路由: {str(e)}")

    # 註冊資料備份功能的 Blueprint
    try:
        from backup_routes import backup_bp
        app.register_blueprint(backup_bp)
        app.logger.info("資料備份功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入資料備份功能路由: {str(e)}")

    # 註冊通知系統的 Blueprint
    try:
        from notification_routes import notification_bp
        app.register_blueprint(notification_bp)
        app.logger.info("通知系統路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入通知系統路由: {str(e)}")

    # 註冊目標設定功能的 Blueprint
    try:
        from goal_routes import goal_bp
        app.register_blueprint(goal_bp)
        app.logger.info("目標設定功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入目標設定功能路由: {str(e)}")

    # 註冊角色系統的 Blueprint
    try:
        from role_routes import role_bp
        app.register_blueprint(role_bp)
        app.logger.info("角色系統路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入角色系統路由: {str(e)}")

    # 註冊老師功能的 Blueprint
    try:
        from teacher_routes import teacher_bp
        app.register_blueprint(teacher_bp)
        app.logger.info("老師功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入老師功能路由: {str(e)}")

    # 註冊家長功能的 Blueprint
    try:
        from parent_routes import parent_bp
        app.register_blueprint(parent_bp)
        app.logger.info("家長功能路由已註冊")
    except ImportError as e:
        app.logger.warning(f"無法載入家長功能路由: {str(e)}")

    return app

# 創建應用實例
app = create_app()

# 在此之後定義您的模型和路由

if __name__ == '__main__':
    app.run(debug=app.config['DEBUG'])


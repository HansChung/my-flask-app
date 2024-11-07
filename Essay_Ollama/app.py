import logging
import re
from datetime import datetime, timedelta
from pytz import timezone
from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from openai import OpenAI
from config import OPENAI_API_KEY, DATABASE_URI
from markupsafe import Markup
import requests
from requests.exceptions import RequestException
import json

# 設置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
client = OpenAI(api_key=OPENAI_API_KEY)

# 設定台灣時區
tw_tz = timezone('Asia/Taipei')

# 修改為本地 Ollama API 端點
OLLAMA_API_URL = "http://localhost:11434/api/generate"  # 或使用 127.0.0.1
MODEL_NAME = "llama3.2:latest"  # 更新模型名稱

# 定義資料模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    essays = db.relationship('Essay', backref='author', lazy=True)

class Essay(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=True, default='未命名作文')
    content = db.Column(db.Text, nullable=False)
    score = db.Column(db.Integer, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(tw_tz))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    level = db.Column(db.String(20), nullable=True)

class Template(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    level = db.Column(db.String(20), nullable=False)  # elementary, junior, senior
    category = db.Column(db.String(50))  # 範文分類
    score = db.Column(db.Integer)
    analysis = db.Column(db.Text)  # 範文分析
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def generate_prompt(text, level):
    difficulty_prompts = {
        "elementary": "請以國小老師的角度批改這篇作文",
        "junior": "請以國中老師的角度批改這篇作文",
        "senior": "請以高中老師的角度批改這篇作文"
    }
    
    base_prompt = f"""
    {difficulty_prompts[level]}，請依照以下格式回覆：
    
    1. 分數（100分制）
    
    2. 逐段批改：
    請針對每一段提供具體修改建議，格式為：
    原文：[原始段落]
    建議：[修改建議]
    
    3. 整體評語：
    - 優點
    - 建議改進的地方
    - 文章結構分析
    - 用字遣詞評價
    
    作文內容：
    {text}
    """
    return base_prompt

# 創建資料庫表格
with app.app_context():
    db.create_all()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/evaluate', methods=['POST'])
def evaluate():
    try:
        data = request.json
        essay_text = data.get('text')
        level = data.get('level')
        title = None
        
        if not essay_text:
            return jsonify({"error": "請輸入作文內容"}), 400

        print(f"準備發送請求到本地 Ollama API: {OLLAMA_API_URL}")
        
        # 修改提示詞，強調使用繁體中文
        request_data = {
            "model": MODEL_NAME,
            "prompt": f"""你是一位專業的台灣中文作文老師，請使用繁體中文回覆。

請仔細批改以下{level}程度的作文，並嚴格按照以下格式提供評語，記住一定要用繁體中文：

作文內容：
{essay_text}

請按照以下格式回覆（務必使用繁體中文）：

【總評分數】
分數：XX/100

【評分項目】
▲ 內容完整性與邏輯性：XX分
▲ 文句流暢度與連貫性：XX分
▲ 遣詞用字準確性：XX分
▲ 標點符號與格式：XX分
▲ 文章結構與段落：XX分

【逐段評析】
第一段：
[原文]
[修改建議與說明]
...（依此類推評析每一段）

【優點分析】
✓ 值得肯定之處：
- 
- 
- 

【建議改進】
⚠ 需要加強之處：
- 
- 
- 

【文章結構評析】
• 開頭段落：
• 主體段落：
• 結尾段落：

【遣詞用字建議】
• 優秀用詞：
• 建議修改的用詞：
• 整體語言表達建議：

【總體建議】
給予具體且有建設性的改進方向：
1. 
2. 
3. 

請記住：
1. 所有回覆必須使用繁體中文
2. 評語要具體且有建設性
3. 針對{level}程度給予適當的評價標準
4. 用詞要溫和且鼓勵學生進步
""",
            "stream": False
        }
        
        print("發送的請求數據:", json.dumps(request_data, ensure_ascii=False, indent=2))

        # 發送請求到本地 Ollama
        try:
            response = requests.post(
                OLLAMA_API_URL,
                json=request_data,
                timeout=120,  # 增加超時時間到 120 秒
                headers={
                    'Content-Type': 'application/json'
                }
            )
            
            print(f"API 回應狀態碼: {response.status_code}")
            print(f"API 回應標頭: {response.headers}")
            print(f"API 回應內容: {response.text[:500]}...")

            response.raise_for_status()
            
        except requests.Timeout:
            raise Exception("API 請求超時，請稍後再試")
        except requests.ConnectionError:
            raise Exception("無法連接到本地 Ollama，請確認 Ollama 是否正在運行")
        except requests.RequestException as e:
            raise Exception(f"API 請求失敗: {str(e)}")

        try:
            response_data = response.json()
            feedback = response_data.get("response", "")
            if not feedback:
                raise Exception("API 回應中沒有找到評語內容")

            # 提取或生成標題
            lines = essay_text.strip().split('\n')
            title = lines[0].strip()
            if not title or len(title) > 50:
                current_time = datetime.now(tw_tz).strftime('%Y-%m-%d %H:%M')
                title = f"作文 - {current_time}"

        except json.JSONDecodeError:
            print("無法解析 API 回應的 JSON 格式")
            print("原始回應:", response.text)
            raise Exception("API 回應格式錯誤")

        # 從回應中提取分數
        score_match = re.search(r'分數：(\d+)/100', feedback)
        score = int(score_match.group(1)) if score_match else None

        # 儲存到資料庫
        new_essay = Essay(
            title=title,
            content=essay_text,
            level=level,
            score=score,
            feedback=feedback,
            created_at=datetime.now(tw_tz)
        )
        db.session.add(new_essay)
        db.session.commit()

        return jsonify({
            "result": feedback,
            "essay_id": new_essay.id,
            "title": title
        })

    except Exception as e:
        error_msg = f"批改過程中發生錯誤：{str(e)}"
        print(error_msg)
        return jsonify({"error": error_msg}), 500

@app.route('/save_essay', methods=['POST'])
def save_essay():
    try:
        data = request.json
        new_essay = Essay(
            title=data.get('title', '未命名'),
            content=data['content'],
            score=data.get('score'),
            feedback=data.get('feedback'),
            level=data.get('level'),
            user_id=data.get('user_id', 1)
        )
        db.session.add(new_essay)
        db.session.commit()
        return jsonify({"message": "作文儲存成功", "essay_id": new_essay.id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_essays')
def get_essays():
    try:
        essays = Essay.query.order_by(Essay.created_at.desc()).limit(10).all()
        return jsonify([{
            'id': essay.id,
            'title': essay.title,
            'score': essay.score,
            'created_at': essay.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for essay in essays])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_essay/<int:essay_id>')
def get_essay(essay_id):
    try:
        essay = Essay.query.get_or_404(essay_id)
        return jsonify({
            'id': essay.id,
            'title': essay.title,
            'content': essay.content,
            'score': essay.score,
            'feedback': essay.feedback,
            'created_at': essay.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/templates')
def show_templates():
    level = request.args.get('level', 'all')
    category = request.args.get('category', 'all')
    
    query = Template.query
    
    if level != 'all':
        query = query.filter_by(level=level)
    if category != 'all':
        query = query.filter_by(category=category)
        
    templates = query.all()
    return render_template('templates.html', templates=templates)

@app.route('/template/<int:template_id>')
def view_template(template_id):
    template = Template.query.get_or_404(template_id)
    return render_template('template_detail.html', template=template)

@app.route('/api/templates', methods=['GET'])
def get_templates():
    try:
        level = request.args.get('level')
        category = request.args.get('category')
        
        query = Template.query
        
        if level:
            query = query.filter_by(level=level)
        if category:
            query = query.filter_by(category=category)
            
        templates = query.all()
        
        return jsonify({
            "success": True,
            "templates": [{
                "id": t.id,
                "title": t.title,
                "level": t.level,
                "category": t.category,
                "score": t.score
            } for t in templates]
        })
    except Exception as e:
        print(f"獲取範本列表時發生錯誤：{str(e)}")
        return jsonify({
            "success": False,
            "error": "獲取範本列表時發生錯誤"
        }), 500

@app.route('/api/template/<int:template_id>')
def get_template(template_id):
    try:
        template = Template.query.get_or_404(template_id)
        return jsonify({
            "success": True,
            "id": template.id,
            "title": template.title,
            "content": template.content,
            "level": template.level,
            "category": template.category,
            "score": template.score,
            "analysis": template.analysis
        })
    except Exception as e:
        print(f"獲取範本詳情時發生錯誤：{str(e)}")
        return jsonify({
            "success": False,
            "error": "獲取範本詳情時發生錯誤"
        }), 500

@app.route('/history')
def history():
    try:
        essays = Essay.query.order_by(Essay.created_at.desc()).all()
        
        # 將所有時間轉換為台灣時間
        for essay in essays:
            if essay.created_at:
                if essay.created_at.tzinfo is None:
                    utc_time = timezone('UTC').localize(essay.created_at)
                    essay.created_at = utc_time.astimezone(tw_tz)
        
        return render_template('history.html', essays=essays)
    except Exception as e:
        print(f"獲取歷史記錄時發生錯誤: {str(e)}")
        return render_template('error.html', error="無法載入歷史記錄")

@app.route('/analysis')
def analysis_page():
    return render_template('analysis.html')

@app.route('/api/analysis')
def get_analysis():
    try:
        print("開始處理分析請求...")
        # 獲取所有已批改的作文
        essays = Essay.query.filter(
            Essay.score.isnot(None),  # 確保有分數
            Essay.feedback.isnot(None),  # 確保有回饋
            Essay.score > 0  # 確保分數大於0
        ).order_by(Essay.created_at.asc()).all()
        
        print(f"找到 {len(essays)} 篇作文")

        # 如果沒有作文記錄，返回預設值
        if not essays:
            return jsonify({
                "dates": [],
                "scores": [],
                "averageScore": 0,
                "highestScore": 0,
                "totalEssays": 0,
                "improvement": 0,
                "skills": [0, 0, 0, 0, 0],
                "improvements": ["尚未有批改紀錄，請先批改作文"]
            })

        # 收集數據
        dates = []
        scores = []
        all_skill_scores = {
            '內容完整性': [],
            '文句流暢度': [],
            '用詞準確性': [],
            '標點符號': [],
            '格式結構': []
        }

        # 處理每篇作文
        for essay in essays:
            if essay.score and essay.score > 0:  # 確保數有效
                dates.append(essay.created_at.strftime('%m/%d'))
                scores.append(essay.score)
                
                # 提取技能分數
                skill_scores = extract_skill_score(essay.feedback)
                for skill, score in skill_scores.items():
                    if score > 0:  # 只添加有效分數
                        all_skill_scores[skill].append(score)

        # 安全計算平均值
        def safe_average(numbers):
            return round(sum(numbers) / len(numbers), 1) if numbers else 0

        # 計算統計數據
        total_essays = len(scores)  # 使用實際有分數的作文數量
        avg_score = safe_average(scores)
        highest_score = max(scores) if scores else 0
        
        # 計算進步幅度
        improvement = 0
        if len(scores) >= 2:
            first_score = scores[0]
            last_score = scores[-1]
            if first_score > 0:  # 避免除以零
                improvement = round(((last_score - first_score) / first_score * 100), 1)

        # 計算技能平均分數
        avg_skills = []
        for skill in ['內容完整性', '文句流暢度', '用詞準確性', '標點符號', '格式結構']:
            skill_scores = all_skill_scores[skill]
            avg = safe_average(skill_scores)
            avg_skills.append(avg)

        # 生成改進建議
        improvements = generate_improvements(avg_skills, improvement)

        response_data = {
            "dates": dates,
            "scores": scores,
            "averageScore": avg_score,
            "highestScore": highest_score,
            "totalEssays": total_essays,
            "improvement": improvement,
            "skills": avg_skills,
            "improvements": improvements
        }
        
        print("返回��分析數據:", response_data)
        return jsonify(response_data)

    except Exception as e:
        print(f"分析過程中出錯: {str(e)}")
        return jsonify({"error": f"分析數據時發生錯誤: {str(e)}"}), 500

def extract_skill_score(feedback):
    """從評語中提取技能分數"""
    default_scores = {
        '內容完整性': 0,
        '文句流暢度': 0,
        '用詞準確性': 0,
        '標點符號': 0,
        '格式結構': 0
    }
    
    if not feedback:
        return default_scores

    try:
        # 解析評語中的分數
        for skill in default_scores.keys():
            match = re.search(f"{skill}[：:](\\d+)", feedback)
            if match:
                score = int(match.group(1))
                if 0 <= score <= 100:  # 確保分數在有效範圍內
                    default_scores[skill] = score
        
        return default_scores
    except Exception as e:
        print(f"提取技能分數時出錯: {str(e)}")
        return default_scores

def generate_improvements(skill_scores, improvement):
    """成改進建議"""
    improvements = []
    skill_names = ['內容完整性', '文句流暢度', '用詞準確性', '標點符號', '格式結構']
    
    # 檢查各項技能
    for score, skill in zip(skill_scores, skill_names):
        if score < 60:
            improvements.append(f"{skill}需要加強，建議多加練習")
        elif score < 80:
            improvements.append(f"{skill}表現尚可，仍有進步空間")

    # 根據整體進步情況給出建議
    if improvement > 0:
        improvements.append(f"整體進步 {improvement}%，繼續保持！")
    elif improvement < 0:
        improvements.append("近期表現有所下滑，建議加強練習")
    
    # 如果沒有特別需要改進的地方
    if not improvements:
        improvements.append("整體表現良好，建議挑戰更困難的題目")

    return improvements[:5]  # 最多返回5條建議

@app.template_filter('nl2br')
def nl2br_filter(text):
    if not text:
        return text
    return Markup(text.replace('\n', '<br>'))

@app.route('/delete_essay/<int:essay_id>', methods=['POST'])
def delete_essay(essay_id):
    try:
        essay = Essay.query.get_or_404(essay_id)
        db.session.delete(essay)
        db.session.commit()
        return jsonify({"success": True, "message": "作文已成功刪除"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/add_template', methods=['GET', 'POST'])
def add_template():
    if request.method == 'GET':
        return render_template('add_template.html')
    
    try:
        data = request.json
        new_template = Template(
            title=data['title'],
            content=data['content'],
            level=data['level'],
            category=data['category'],
            score=data['score'],
            analysis=data['analysis']
        )
        db.session.add(new_template)
        db.session.commit()
        return jsonify({"success": True, "message": "範本新增成功"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/compare/<int:template_id>')
def compare_essays(template_id):
    template = Template.query.get_or_404(template_id)
    # 獲取用戶最近的作文
    recent_essay = Essay.query.order_by(Essay.created_at.desc()).first()
    
    return render_template('compare.html', template=template, essay=recent_essay)

def init_templates():
    # 檢查是否已有範本
    if Template.query.first() is None:
        # 添加示範範本
        templates = [
            {
                'title': '我最難忘的一堂課',
                'content': '''# 我最難忘的一堂課

在我的求學生涯中，有許多令人印象深刻的課程，但最讓我難忘的是上學期的一堂自然課。那天，李老師沒有像往常一樣照著課本講解，而是帶著我們做了一個特別有趣的實驗。

記得那是個陽光明媚的下午，老師神秘兮兮地拿出了幾個透明的玻璃杯、一些食用色素和清水。他說：「今天我們要探討密度的概念。」接著，他示範如何將不同濃度的彩色糖水小心地倒入同一個杯子中，創造出美麗的彩虹層次。

當我們自己動手操作時，有人失敗了，糖水混在一起變成了渾濁的顏色；有人則成功了，做出了漂亮的層次。老師趁機解釋：「看到了嗎？這就是密度的原理，濃度越高的溶液，密度越大，��會沉在下層。」這種親身體驗的學習方式，讓抽象的概念變得具體而容易理解。

這堂課不僅教會了我密度的知識，更重要的是培養了主動觀察、思考的習慣。這讓我深深體會到，真正的學習不是被動接收，而是主動探索與思考。

這堂難忘的課，不僅讓學會了密度的概念，更重要的是教會我用不同的角度看待學習。或許這就是為什麼到現在，每當我看到彩虹或是飲料中的分層現象，都會想起那個充滿驚喜的下午。這的學習經驗，將永遠留在我的記憶中。''',
                'level': 'elementary',
                'category': 'narrative',
                'score': 95,
                'analysis': '''這篇作文優點如下：

1. 內容完整：從開頭點明主題，中間詳細描述課堂過程，最後總結學習心得。

2. 描寫生動：運用了覺聽覺等感官描寫，讓讀者身歷其境。

3. 結構清晰：分段得當，層次分明，過渡自然。

4. 立意深刻：不只是描述事件，還有對學習方式的思。

建議改進：
1. 可以加入更多同學之間的互動描寫
2. 結尾可以再延伸，談談對未來學習的啟發'''
            },
            {
                'title': '論環保與生活',
                'content': '''# 論環保與生活

環境保護是當今社會最重要的議題之一。隨著科技的進步，人類的生活越來越便，但同時也對地球造成了前所未有的傷害。本文將探討如何在常生活中實踐環保理念。

首先，我們應該從減少使用塑膠製品開始。膠袋、塑膠餐具等物品雖然使用方便，但卻需要數百年才能分解，嚴重污染環境。我們可以隨身攜帶環保袋、環保餐具，這些小小的改變，長期累積起來就能產生重大的影響。

其次，節約能源也是環保的重要一環。關閉不需要的電燈、適度使用空調、選擇節能電器等，不僅能夠節省能源，還能減少開支。這些習慣不僅對環境有益，對人經濟也有正面影響。

再者，垃圾分類和資源回收的觀念也需要深植人心。透過確實的垃圾分類，可以讓更多資源得到重複利用，減少地球資源的浪費。這需要每個人的配合，從家庭做起，逐漸擴及整個社會。

環保不是口號，而是需要實際行動。每個人都應該從自身做起，將環保習慣融入日常生活中。唯有全民共同努力，才能為下一代創造更好的生活環境。''',
                'level': 'junior',
                'category': 'argumentative',
                'score': 90,
                'analysis': '''這篇議論文的特點：

1. 論點明確：清楚指出環保的重要性和實踐方法。

2. 論據充實：舉出具體的環保行動和其影響。

3. 結構完整：有總分總的結構，層次分明。

4. 語言準確：用詞恰當，表達清晰。

建議改進：
1. 可以加入更多具體數據支持論點
2. 可以討論更多創新的環保方案
3. 結論可以更具前瞻性'''
            }
        ]
        
        for t in templates:
            template = Template(**t)
            db.session.add(template)
        
        try:
            db.session.commit()
            print("範本初始化成功")
        except Exception as e:
            print(f"範本初始化失敗：{str(e)}")
            db.session.rollback()

def generate_title_with_ollama(content):
    try:
        response = requests.post(
            OLLAMA_API_URL,
            json={
                "model": "llama3.1:latest",  # 更新為正確的模型名稱
                "messages": [
                    {
                        "role": "system",
                        "content": "你是一個專門幫助生成作文標題的助手。請為給定的作文內容生成一個簡潔有力的標題。"
                    },
                    {
                        "role": "user",
                        "content": f"請為以下作文生成一個合適的標題（不超過20個字）：\n\n{content[:500]}..."
                    }
                ],
                "stream": False,
                "temperature": 0.7,
                "max_tokens": 50
            }
        )
        
        if response.status_code != 200:
            raise Exception(f"Ollama API 錯誤: {response.text}")

        title = response.json()["message"]["content"].strip()
        # 移除可能的引號或其他標點
        title = re.sub(r'^[「『"《]+|[」』"》]+$', '', title)
        return title
    except Exception as e:
        print(f"生成標題時發生錯誤：{str(e)}")
        return None

# 添加查看作文詳情的路由
@app.route('/essay/<int:essay_id>')
def view_essay(essay_id):
    try:
        essay = Essay.query.get_or_404(essay_id)
        
        # 將 UTC 時間轉換為台灣時間
        if essay.created_at:
            if essay.created_at.tzinfo is None:  # 如果是 naive datetime
                utc_time = timezone('UTC').localize(essay.created_at)
                tw_time = utc_time.astimezone(tw_tz)
                essay.created_at = tw_time
        
        formatted_content = essay.content.replace('\n', '<br>')
        formatted_feedback = essay.feedback.replace('\n', '<br>')
        
        return render_template('essay_detail.html',
            essay=essay,
            content=Markup(formatted_content),
            feedback=Markup(formatted_feedback)
        )
    except Exception as e:
        print(f"查看作文詳情時發生錯誤: {str(e)}")
        return render_template('error.html', error="無法載入作文詳情")

# 在主程式中調用初始化函數
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_templates()  # 添加這行
    app.run(debug=True)

# 測試 API 連接的路由
@app.route('/test_api_connection')
def test_api_connection():
    try:
        response = requests.get(OLLAMA_API_URL.replace('/api/chat', '/api/health'))
        return jsonify({
            "status": "success",
            "message": "API 連接正常",
            "details": response.json()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "無法連接到 API 伺服器，請檢查網路連接",
            "error": str(e)
        }), 500

# 設定 Ollama API 基礎 URL
OLLAMA_BASE_URL = "http://163.13.42.191:3000"

# 測試路由
@app.route('/test_ollama')
def test_ollama():
    endpoints = [
        "/api/generate",
        "/api/chat",
        "/api/completions",
        "/"
    ]
    
    results = {}
    for endpoint in endpoints:
        try:
            url = f"{OLLAMA_BASE_URL}{endpoint}"
            # 先試 GET
            get_response = requests.get(url)
            results[f"{endpoint} (GET)"] = {
                "status": get_response.status_code,
                "response": get_response.text[:100]
            }
            
            # 再試 POST
            post_data = {
                "model": "llama3.1:latest",
                "prompt": "Hello"
            }
            post_response = requests.post(url, json=post_data)
            results[f"{endpoint} (POST)"] = {
                "status": post_response.status_code,
                "response": post_response.text[:100]
            }
            
        except Exception as e:
            results[endpoint] = {"error": str(e)}
    
    return jsonify(results)

# 測試路由
@app.route('/test_api')
def test_api():
    base_url = "http://163.13.42.191:3000"
    test_endpoints = [
        "/api/openai/v1/chat/completions",
        "/api/v1/chat/completions",
        "/v1/chat/completions",
        "/api/chat",
        "/api/generate"
    ]
    
    results = {}
    test_data = {
        "model": "llama3.1:latest",
        "messages": [
            {
                "role": "user",
                "content": "Hello, test message"
            }
        ]
    }
    
    for endpoint in test_endpoints:
        url = f"{base_url}{endpoint}"
        try:
            print(f"Testing endpoint: {url}")
            response = requests.post(
                url,
                json=test_data,
                headers={
                    'Content-Type': 'application/json'
                },
                timeout=10
            )
            
            results[endpoint] = {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "response": response.text[:200]  # 只顯示前200個字元
            }
            
        except Exception as e:
            results[endpoint] = {
                "error": str(e)
            }
    
    return jsonify(results)

# 另外添加一個簡單的測試端點
@app.route('/simple_test')
def simple_test():
    url = "http://163.13.42.191:3000/api/openai/v1/chat/completions"
    test_data = {
        "model": "llama3.1:latest",
        "messages": [
            {
                "role": "user",
                "content": "Say hello"
            }
        ]
    }
    
    try:
        response = requests.post(
            url,
            json=test_data,
            headers={
                'Content-Type': 'application/json'
            },
            timeout=10
        )
        
        return {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "response": response.text
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "error_type": type(e).__name__
        }

@app.route('/check_endpoints')
def check_endpoints():
    base_url = "http://163.13.42.191:3000"
    endpoints = [
        "/v1/completions",
        "/v1/chat/completions",
        "/api/v1/completions",
        "/api/v1/chat/completions",
        "/api/chat/completions",
        "/ollama/api/generate",
        "/ollama/api/chat",
        "/api/generate",
        "/api/chat"
    ]
    
    results = {}
    
    for endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        try:
            # 先試 GET 請求
            get_response = requests.get(url)
            results[f"{endpoint} (GET)"] = {
                "status": get_response.status_code,
                "headers": dict(get_response.headers),
                "content": get_response.text[:200]
            }
            
            # 再試 POST 請求
            test_data = {
                "model": "llama3.1:latest",
                "prompt": "Hello, this is a test."
            }
            post_response = requests.post(
                url,
                json=test_data,
                headers={'Content-Type': 'application/json'}
            )
            results[f"{endpoint} (POST)"] = {
                "status": post_response.status_code,
                "headers": dict(post_response.headers),
                "content": post_response.text[:200]
            }
            
        except Exception as e:
            results[endpoint] = {
                "error": str(e),
                "type": type(e).__name__
            }
    
    return jsonify(results)

# 添加一個簡單的健康檢查端點
@app.route('/health_check')
def health_check():
    base_url = "http://163.13.42.191:3000"
    try:
        # 基本連接測試
        response = requests.get(f"{base_url}/")
        return {
            "status": "success",
            "base_url_status": response.status_code,
            "base_url_content": response.text[:200]
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__
        }
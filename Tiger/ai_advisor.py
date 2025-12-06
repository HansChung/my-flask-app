"""
AI 升學建議模組
使用 Azure OpenAI 提供個人化升學建議
"""
import requests
import logging
from models.prediction_models import MockExamScore, StudentPrediction, Department

logger = logging.getLogger(__name__)

AZURE_OPENAI_ENDPOINT = 'https://aoai.az.tku.edu.tw/api/Chat'
AZURE_OPENAI_KEY = 'B4455261-8BD0-4B75-B3FA-C5F6B47FCA8A'
AZURE_OPENAI_DEPLOYMENT = 'gpt-4o'


class AIAdvisor:
    """AI 升學顧問"""
    
    @staticmethod
    def call_azure_openai(prompt, system_msg, max_tokens=2000):
        """呼叫 Azure OpenAI API"""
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
        except Exception as e:
            logger.error(f"AI API 錯誤: {str(e)}")
            raise
    
    @staticmethod
    def generate_admission_advice(student_score, predictions, preferences=None):
        """
        生成升學建議
        
        Args:
            student_score: 學生分數
            predictions: 預測結果列表（前10個）
            preferences: 偏好設定（地區、興趣等）
        """
        system_msg = """你是一位專業的升學顧問，擅長根據學生的成績和落點分析提供升學建議。
請使用台灣常用的繁體中文，提供具體、實用、鼓勵性的建議。"""
        
        # 整理預測資料
        safe_departments = [p for p in predictions if p.get('prediction_type') == '安全'][:5]
        stable_departments = [p for p in predictions if p.get('prediction_type') == '穩妥'][:5]
        challenge_departments = [p for p in predictions if p.get('prediction_type') == '衝刺'][:3]
        
        prompt = f"""
請根據以下資訊為學生提供升學建議：

【學生分數】
總分：{student_score}

【落點分析結果】
安全區系所（錄取機率較高）：
{chr(10).join([f"- {d.get('department_name', '')} (機率: {d.get('probability', 0)*100:.1f}%)" for d in safe_departments]) if safe_departments else "無"}

穩妥區系所（錄取機率中等）：
{chr(10).join([f"- {d.get('department_name', '')} (機率: {d.get('probability', 0)*100:.1f}%)" for d in stable_departments]) if stable_departments else "無"}

衝刺區系所（可嘗試）：
{chr(10).join([f"- {d.get('department_name', '')} (機率: {d.get('probability', 0)*100:.1f}%)" for d in challenge_departments]) if challenge_departments else "無"}

【學生偏好】
{preferences if preferences else "未指定"}

請提供以下內容的建議：
1. 整體評估（分數水準、競爭力分析）
2. 志願選填策略（如何安排安全/穩妥/衝刺區系所）
3. 具體建議（推薦的系所組合）
4. 後續準備建議（如何提高錄取機會）
5. 鼓勵性結語

請以專業但友善的語氣撰寫，確保建議具體可行。
"""
        
        try:
            advice = AIAdvisor.call_azure_openai(prompt, system_msg, max_tokens=1500)
            return advice
        except Exception as e:
            logger.error(f"生成建議失敗: {str(e)}")
            return f"無法生成建議：{str(e)}"
    
    @staticmethod
    def generate_improvement_advice(progress_data):
        """
        根據進步追蹤資料生成學習建議
        
        Args:
            progress_data: 進步追蹤資料
        """
        system_msg = """你是一位專業的學習顧問，擅長根據學生的成績變化提供學習建議。
請使用台灣常用的繁體中文，提供具體、實用的學習建議。"""
        
        prompt = f"""
請根據學生的模擬考成績變化提供學習建議：

【成績變化】
首次分數：{progress_data.get('first_score', 0):.1f}
最新分數：{progress_data.get('last_score', 0):.1f}
進步分數：{progress_data.get('improvement', 0):+.1f}
進步幅度：{progress_data.get('improvement_rate', 0):+.1f}%
趨勢：{progress_data.get('trend', '未知')}

【各科成績變化】
{chr(10).join([f"- {exam.get('exam_name', '')}: 總分 {exam.get('total_score', 0):.1f}" for exam in progress_data.get('exams', [])])}

請提供以下建議：
1. 成績分析（進步情況評估）
2. 優勢科目（表現較好的科目）
3. 需要加強的科目（進步空間較大的科目）
4. 具體學習建議（如何提升各科成績）
5. 時間規劃建議（如何分配學習時間）
6. 鼓勵性結語

請以專業但友善的語氣撰寫，確保建議具體可行。
"""
        
        try:
            advice = AIAdvisor.call_azure_openai(prompt, system_msg, max_tokens=1500)
            return advice
        except Exception as e:
            logger.error(f"生成學習建議失敗: {str(e)}")
            return f"無法生成建議：{str(e)}"
    
    @staticmethod
    def generate_volunteer_strategy(student_score, comparison_data):
        """
        根據校系比較生成志願選填策略
        
        Args:
            student_score: 學生分數
            comparison_data: 校系比較資料
        """
        system_msg = """你是一位專業的升學顧問，擅長根據校系比較提供志願選填策略。
請使用台灣常用的繁體中文，提供具體、實用的建議。"""
        
        departments_info = []
        for dept in comparison_data.get('departments', []):
            info = f"{dept.get('department_name', '')}："
            if dept.get('student_score'):
                info += f"您的分數 {dept.get('student_score', 0):.1f}，"
                info += f"中位數 {dept.get('percentile_50', 0):.1f}，"
                info += f"位置：{dept.get('student_position', '未知')}"
            else:
                info += f"中位數 {dept.get('percentile_50', 0):.1f}"
            departments_info.append(info)
        
        prompt = f"""
請根據以下校系比較結果提供志願選填策略：

【學生分數】
總分：{student_score}

【系所比較】
{chr(10).join(departments_info)}

請提供以下建議：
1. 各系所適合度分析
2. 志願順序建議（如何排列）
3. 風險評估（哪些系所較安全/較冒險）
4. 備選方案（如果主要目標無法達成）
5. 具體選填策略

請以專業但友善的語氣撰寫，確保建議具體可行。
"""
        
        try:
            advice = AIAdvisor.call_azure_openai(prompt, system_msg, max_tokens=1500)
            return advice
        except Exception as e:
            logger.error(f"生成策略失敗: {str(e)}")
            return f"無法生成建議：{str(e)}"

# -*- coding: utf-8 -*-
"""
LLM 服務
串接 Ollama gpt-oss 生成個人化建議
"""
import requests
import json
from flask import current_app
from app.models.school import Department, ExamType
from app.models.prediction import PredictionCategory


class LLMService:
    """LLM 服務 - 串接 Ollama"""
    
    def __init__(self):
        self.base_url = None
        self.model = None
        self._init_config()
    
    def _init_config(self):
        """初始化設定"""
        try:
            self.base_url = current_app.config.get('OLLAMA_BASE_URL', 'http://163.13.42.189:11434')
            self.model = current_app.config.get('OLLAMA_MODEL', 'gpt-oss:20b')
        except RuntimeError:
            self.base_url = 'http://163.13.42.189:11434'
            self.model = 'gpt-oss:20b'
    
    def generate_suggestion(self, student_score, prediction_results):
        """生成個人化建議
        
        Args:
            student_score: StudentScore 物件
            prediction_results: 預測結果列表
        
        Returns:
            AI 生成的建議文字
        """
        # 建立提示詞
        prompt = self._build_prompt(student_score, prediction_results)
        
        try:
            # 呼叫 Ollama API
            response = self._call_ollama(prompt)
            return response
        except Exception as e:
            print(f'LLM 生成失敗: {e}')
            return self._generate_fallback_suggestion(student_score, prediction_results)
    
    def _build_prompt(self, student_score, prediction_results):
        """建立提示詞"""
        # 取得考試類型
        exam_type = student_score.exam_type
        exam_type_name = self._get_exam_type_name(exam_type)
        
        # 建立成績摘要
        score_summary = self._build_score_summary(student_score)
        
        # 建立預測摘要
        prediction_summary = self._build_prediction_summary(prediction_results)
        
        prompt = f"""你是一位專業的升學輔導老師，請根據以下學生的{exam_type_name}成績和落點預測結果，提供個人化的選填志願建議。

## 學生成績
{score_summary}

## 落點預測結果
{prediction_summary}

## 請提供以下建議：
1. **整體分析**：根據學生成績，分析其優勢科目和需要加強的科目
2. **志願選填策略**：
   - 夢幻志願（挑戰型）：建議 2-3 個可以嘗試的學校科系
   - 落點志願（穩健型）：建議 3-5 個錄取機會較高的學校科系
   - 保底志願（安全型）：建議 2-3 個幾乎確定能上的學校科系
3. **選系建議**：根據成績特點，推薦適合的學群或科系方向
4. **備考建議**：若還有時間準備，給予最後衝刺的建議

請用繁體中文回答，語氣親切專業，給予鼓勵性的建議。"""
        
        return prompt
    
    def _build_score_summary(self, student_score):
        """建立成績摘要"""
        exam_type = student_score.exam_type
        
        if exam_type == ExamType.GSAT:
            total = student_score.calculate_gsat_total() or 0
            return f"""- 國文：{student_score.chinese or '未考'} 級分
- 英文：{student_score.english or '未考'} 級分
- 數學A：{student_score.math_a or '未考'} 級分
- 數學B：{student_score.math_b or '未考'} 級分
- 自然：{student_score.science or '未考'} 級分
- 社會：{student_score.social or '未考'} 級分
- 總級分：{total} 級分"""
        
        elif exam_type == ExamType.TVE:
            total = student_score.calculate_tve_total() or 0
            return f"""- 國文：{student_score.chinese_tve or 0} 分
- 英文：{student_score.english_tve or 0} 分
- 數學：{student_score.math_tve or 0} 分
- 專業科目一：{student_score.professional1 or 0} 分
- 專業科目二：{student_score.professional2 or 0} 分
- 統測群類：{student_score.tve_category or '未指定'}
- 加權總分：{total} 分"""
        
        elif exam_type == ExamType.CAP:
            return f"""- 國文：{student_score.cap_chinese or '未知'}
- 英文：{student_score.cap_english or '未知'}
- 數學：{student_score.cap_math or '未知'}
- 自然：{student_score.cap_science or '未知'}
- 社會：{student_score.cap_social or '未知'}
- 作文：{student_score.cap_composition or 0} 級分"""
        
        return "成績資料不完整"
    
    def _build_prediction_summary(self, prediction_results):
        """建立預測摘要"""
        if not prediction_results:
            return "目前沒有預測結果"
        
        # 分類結果
        categories = {
            'safe': [],
            'match': [],
            'reach': [],
            'dream': []
        }
        
        for result in prediction_results[:20]:  # 只取前 20 個
            category = result.get('category')
            if hasattr(category, 'value'):
                category = category.value
            
            school = result.get('school_name', '')
            dept = result.get('department_name', '')
            prob = result.get('probability', 0) * 100
            
            info = f"{school} {dept}（錄取機率：{prob:.1f}%）"
            
            if category in categories:
                categories[category].append(info)
        
        summary = []
        
        if categories['safe']:
            summary.append("### 安全志願（錄取機率 > 70%）")
            summary.extend([f"- {item}" for item in categories['safe'][:5]])
        
        if categories['match']:
            summary.append("\n### 落點志願（錄取機率 50-70%）")
            summary.extend([f"- {item}" for item in categories['match'][:5]])
        
        if categories['reach']:
            summary.append("\n### 挑戰志願（錄取機率 30-50%）")
            summary.extend([f"- {item}" for item in categories['reach'][:3]])
        
        if categories['dream']:
            summary.append("\n### 夢幻志願（錄取機率 < 30%）")
            summary.extend([f"- {item}" for item in categories['dream'][:3]])
        
        return '\n'.join(summary) if summary else "目前沒有足夠的預測結果"
    
    def _call_ollama(self, prompt):
        """呼叫 Ollama API"""
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "max_tokens": 2000
            }
        }
        
        response = requests.post(
            url,
            json=payload,
            timeout=120
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get('response', '')
        else:
            raise Exception(f"Ollama API 錯誤: {response.status_code} - {response.text}")
    
    def _generate_fallback_suggestion(self, student_score, prediction_results):
        """生成備用建議（當 LLM 無法使用時）"""
        exam_type_name = self._get_exam_type_name(student_score.exam_type)
        
        # 分類結果
        safe = [r for r in prediction_results if self._get_category(r) == 'safe'][:3]
        match = [r for r in prediction_results if self._get_category(r) == 'match'][:3]
        reach = [r for r in prediction_results if self._get_category(r) == 'reach'][:2]
        
        suggestion = f"""## {exam_type_name}落點分析建議

### 一、整體分析
根據您的成績，系統已為您分析了可能的落點範圍。建議您在選填志願時，採取「夢幻-落點-保底」的策略，確保有學校可以就讀。

### 二、志願選填建議

**安全志願（建議必填）：**
"""
        
        for r in safe:
            suggestion += f"- {r.get('school_name', '')} {r.get('department_name', '')}（錄取機率：{r.get('probability', 0)*100:.1f}%）\n"
        
        if not safe:
            suggestion += "- 目前沒有高機率的安全志願，建議擴大選擇範圍\n"
        
        suggestion += "\n**落點志願（可優先考慮）：**\n"
        
        for r in match:
            suggestion += f"- {r.get('school_name', '')} {r.get('department_name', '')}（錄取機率：{r.get('probability', 0)*100:.1f}%）\n"
        
        suggestion += "\n**挑戰志願（可嘗試）：**\n"
        
        for r in reach:
            suggestion += f"- {r.get('school_name', '')} {r.get('department_name', '')}（錄取機率：{r.get('probability', 0)*100:.1f}%）\n"
        
        suggestion += """
### 三、備考建議
1. 確認各校系的報名截止日期和繳費期限
2. 準備好備審資料，展現個人特色
3. 多了解志願科系的課程內容和未來發展
4. 保持正向心態，相信自己的選擇

祝您金榜題名！🎓
"""
        
        return suggestion
    
    def _get_exam_type_name(self, exam_type):
        """取得考試類型名稱"""
        names = {
            ExamType.GSAT: '學測',
            ExamType.AST: '分科測驗',
            ExamType.TVE: '統測',
            ExamType.CAP: '會考'
        }
        return names.get(exam_type, '考試')
    
    def _get_category(self, result):
        """取得分類值"""
        category = result.get('category')
        if hasattr(category, 'value'):
            return category.value
        return category
    
    def check_connection(self):
        """檢查 Ollama 連線狀態"""
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                models = [m.get('name') for m in data.get('models', [])]
                return {
                    'connected': True,
                    'models': models,
                    'target_model_available': self.model in models
                }
        except Exception as e:
            return {
                'connected': False,
                'error': str(e)
            }
        
        return {'connected': False}
    
    def list_models(self):
        """列出可用模型"""
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('models', [])
        except Exception as e:
            print(f'取得模型列表失敗: {e}')
        return []


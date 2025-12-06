"""
目標設定模組
幫助學生設定目標系所並計算需要達到的分數
"""
from models import db
from models.prediction_models import Department, AdmissionScore, ExamYear
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class GoalSetting:
    """目標設定器"""
    
    @staticmethod
    def set_goal(student_id: int, department_id: int, exam_year_id: int,
                 target_percentile: float = 50.0) -> Dict:
        """
        設定目標系所
        
        Args:
            student_id: 學生 ID
            department_id: 系所 ID
            exam_year_id: 考試年度 ID
            target_percentile: 目標百分位數（50 = 中位數，75 = 前25%）
            
        Returns:
            dict: 目標設定結果
        """
        try:
            # 查詢系所錄取分數
            admission_score = AdmissionScore.query.filter_by(
                department_id=department_id,
                exam_year_id=exam_year_id
            ).first()
            
            if not admission_score:
                return {'error': '找不到該系所的錄取分數資料'}
            
            # 計算目標分數
            if target_percentile == 50:
                target_score = admission_score.percentile_50
            elif target_percentile == 25:
                target_score = admission_score.percentile_25
            elif target_percentile == 75:
                target_score = admission_score.percentile_75
            else:
                # 線性插值
                if target_percentile < 50:
                    # 在 25 和 50 之間
                    ratio = (target_percentile - 25) / 25
                    target_score = admission_score.percentile_25 + \
                                 ratio * (admission_score.percentile_50 - admission_score.percentile_25)
                else:
                    # 在 50 和 75 之間
                    ratio = (target_percentile - 50) / 25
                    target_score = admission_score.percentile_50 + \
                                 ratio * (admission_score.percentile_75 - admission_score.percentile_50)
            
            # 取得學生當前分數（最新模擬考）
            from models.prediction_models import MockExamScore
            current_exam = MockExamScore.query.filter_by(
                student_id=student_id
            ).order_by(MockExamScore.exam_date.desc()).first()
            
            current_score = current_exam.total_score if current_exam else None
            
            # 計算差距
            score_gap = None
            if current_score:
                score_gap = target_score - current_score
            
            return {
                'success': True,
                'department_id': department_id,
                'target_score': float(target_score),
                'target_percentile': target_percentile,
                'current_score': float(current_score) if current_score else None,
                'score_gap': float(score_gap) if score_gap else None,
                'admission_info': {
                    'min_score': admission_score.min_score,
                    'percentile_25': admission_score.percentile_25,
                    'percentile_50': admission_score.percentile_50,
                    'percentile_75': admission_score.percentile_75,
                    'max_score': admission_score.max_score
                }
            }
            
        except Exception as e:
            logger.error(f"設定目標失敗: {str(e)}")
            return {'error': str(e)}
    
    @staticmethod
    def calculate_required_improvement(current_score: float, target_score: float,
                                      days_until_exam: int) -> Dict:
        """
        計算需要的進步幅度
        
        Args:
            current_score: 當前分數
            target_score: 目標分數
            days_until_exam: 距離考試天數
            
        Returns:
            dict: 進步建議
        """
        score_gap = target_score - current_score
        
        if score_gap <= 0:
            return {
                'message': '您已達到目標分數！',
                'daily_improvement': 0,
                'feasible': True
            }
        
        daily_improvement = score_gap / days_until_exam if days_until_exam > 0 else score_gap
        
        # 評估可行性（假設每天最多進步 0.5 分）
        max_daily_improvement = 0.5
        feasible = daily_improvement <= max_daily_improvement
        
        return {
            'score_gap': float(score_gap),
            'days_until_exam': days_until_exam,
            'daily_improvement': float(daily_improvement),
            'feasible': feasible,
            'message': f'需要每天進步 {daily_improvement:.2f} 分' if feasible else '目標較困難，建議調整目標或增加準備時間'
        }
    
    @staticmethod
    def get_recommended_departments(student_score: float, exam_type: str,
                                   exam_year_id: int, preference: Dict = None) -> Dict:
        """
        根據分數推薦適合的目標系所
        
        Args:
            student_score: 學生分數
            exam_type: 考試類型
            exam_year_id: 考試年度 ID
            preference: 偏好設定（地區、組別等）
            
        Returns:
            dict: 推薦系所列表
        """
        from prediction_engine import PredictionEngine
        
        # 取得預測結果
        predictions = PredictionEngine.batch_predict(
            student_score=student_score,
            exam_type=exam_type,
            exam_year_id=exam_year_id,
            filters=preference
        )
        
        # 分類推薦
        safe_targets = [p for p in predictions if p.get('prediction_type') == '安全'][:5]
        reach_targets = [p for p in predictions if p.get('prediction_type') == '穩妥'][:5]
        challenge_targets = [p for p in predictions if p.get('prediction_type') == '衝刺'][:3]
        
        return {
            'safe_targets': safe_targets,
            'reach_targets': reach_targets,
            'challenge_targets': challenge_targets,
            'recommendation': GoalSetting._generate_recommendation(
                student_score, safe_targets, reach_targets, challenge_targets
            )
        }
    
    @staticmethod
    def _generate_recommendation(student_score: float, safe: list,
                                reach: list, challenge: list) -> str:
        """生成推薦建議"""
        if len(safe) >= 3:
            return f"您的分數 {student_score:.1f} 分，建議設定 {safe[0].get('department_name', '')} 為安全目標"
        elif len(reach) >= 3:
            return f"建議設定 {reach[0].get('department_name', '')} 為主要目標，需要再進步一些"
        elif len(challenge) >= 1:
            return f"可以挑戰 {challenge[0].get('department_name', '')}，需要持續努力"
        else:
            return "建議先提升成績，再設定目標系所"

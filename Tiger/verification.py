"""
錄取結果驗證模組
用於記錄實際錄取結果並驗證預測準確度
"""
from models import db
from models.prediction_models import StudentPrediction, Department, ExamYear
from verification_models import AdmissionResult
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class VerificationManager:
    """驗證管理器"""
    
    @staticmethod
    def submit_result(student_id: int, department_id: int, exam_year_id: int,
                     is_admitted: bool, actual_score: Optional[float] = None,
                     notes: Optional[str] = None) -> Dict:
        """
        提交錄取結果
        
        Args:
            student_id: 學生 ID
            department_id: 系所 ID
            exam_year_id: 考試年度 ID
            is_admitted: 是否錄取
            actual_score: 實際分數（可選）
            notes: 備註（可選）
            
        Returns:
            dict: 操作結果
        """
        try:
            # 查找相關的預測記錄
            prediction = StudentPrediction.query.filter_by(
                student_id=student_id,
                department_id=department_id
            ).order_by(StudentPrediction.created_at.desc()).first()
            
            predicted_score = None
            predicted_probability = None
            
            if prediction:
                predicted_score = prediction.predicted_score
                predicted_probability = prediction.probability
            
            # 計算準確度
            accuracy = None
            prediction_error = None
            
            if actual_score and predicted_score:
                prediction_error = abs(actual_score - predicted_score)
                # 準確度：誤差越小，準確度越高（0-100%）
                max_error = 10  # 假設最大誤差為10分
                accuracy = max(0, 100 - (prediction_error / max_error * 100))
            
            # 建立錄取結果記錄
            result = AdmissionResult(
                student_id=student_id,
                prediction_id=prediction.id if prediction else None,
                department_id=department_id,
                exam_year_id=exam_year_id,
                is_admitted=is_admitted,
                actual_score=actual_score,
                predicted_score=predicted_score,
                predicted_probability=predicted_probability,
                accuracy=accuracy,
                prediction_error=prediction_error,
                notes=notes
            )
            
            db.session.add(result)
            db.session.commit()
            
            return {
                'success': True,
                'result_id': result.id,
                'accuracy': accuracy,
                'prediction_error': prediction_error
            }
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"提交結果失敗: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def get_verification_stats() -> Dict:
        """
        取得驗證統計資料
        
        Returns:
            dict: 統計結果
        """
        results = AdmissionResult.query.all()
        
        if len(results) == 0:
            return {
                'total': 0,
                'message': '尚無驗證資料'
            }
        
        total = len(results)
        admitted_count = sum(1 for r in results if r.is_admitted)
        not_admitted_count = total - admitted_count
        
        # 預測準確度統計
        results_with_accuracy = [r for r in results if r.accuracy is not None]
        avg_accuracy = sum(r.accuracy for r in results_with_accuracy) / len(results_with_accuracy) if results_with_accuracy else None
        
        # 預測機率 vs 實際結果
        correct_predictions = 0
        for result in results:
            if result.predicted_probability:
                predicted_admitted = result.predicted_probability > 0.5
                if predicted_admitted == result.is_admitted:
                    correct_predictions += 1
        
        prediction_accuracy = (correct_predictions / total * 100) if total > 0 else 0
        
        return {
            'total': total,
            'admitted_count': admitted_count,
            'not_admitted_count': not_admitted_count,
            'average_accuracy': float(avg_accuracy) if avg_accuracy else None,
            'prediction_accuracy': float(prediction_accuracy),
            'results_with_accuracy': len(results_with_accuracy)
        }
    
    @staticmethod
    def get_student_results(student_id: int) -> Dict:
        """
        取得學生的驗證結果
        
        Args:
            student_id: 學生 ID
            
        Returns:
            dict: 結果列表
        """
        results = AdmissionResult.query.filter_by(student_id=student_id).all()
        
        return {
            'total': len(results),
            'results': [{
                'id': r.id,
                'department_name': r.department.university_name + ' ' + r.department.department_name,
                'is_admitted': r.is_admitted,
                'actual_score': r.actual_score,
                'predicted_score': r.predicted_score,
                'predicted_probability': r.predicted_probability,
                'accuracy': r.accuracy,
                'created_at': r.created_at.isoformat() if r.created_at else None
            } for r in results]
        }

"""
進階功能模組
包含校系比較、趨勢分析、志願模擬等功能
"""
import logging
from models import db
from models.prediction_models import (
    Department, AdmissionScore, ExamYear, MockExamScore, StudentPrediction
)
from prediction_engine import PredictionEngine
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class DepartmentComparator:
    """校系比較器"""
    
    @staticmethod
    def compare_departments(department_ids: List[int], exam_year_id: int) -> Dict:
        """
        比較多個系所的錄取分數
        
        Args:
            department_ids: 系所 ID 列表
            exam_year_id: 考試年度 ID
            
        Returns:
            dict: 比較結果
        """
        departments = Department.query.filter(
            Department.id.in_(department_ids)
        ).all()
        
        if not departments:
            return {'error': '找不到系所'}
        
        comparison_data = []
        
        for dept in departments:
            score = AdmissionScore.query.filter_by(
                department_id=dept.id,
                exam_year_id=exam_year_id
            ).first()
            
            if score:
                comparison_data.append({
                    'department_id': dept.id,
                    'department_name': f"{dept.university_name} {dept.department_name}",
                    'location': dept.location,
                    'min_score': score.min_score,
                    'percentile_25': score.percentile_25,
                    'percentile_50': score.percentile_50,
                    'percentile_75': score.percentile_75,
                    'max_score': score.max_score,
                    'avg_score': score.avg_score,
                    'admission_count': score.admission_count,
                    'score_range': score.max_score - score.min_score if score.max_score and score.min_score else None
                })
        
        return {
            'departments': comparison_data,
            'exam_year': ExamYear.query.get(exam_year_id).year if exam_year_id else None
        }
    
    @staticmethod
    def compare_with_student_score(department_ids: List[int], 
                                   student_score: float, 
                                   exam_year_id: int) -> Dict:
        """
        比較系所並顯示學生分數位置
        
        Args:
            department_ids: 系所 ID 列表
            student_score: 學生分數
            exam_year_id: 考試年度 ID
            
        Returns:
            dict: 比較結果（含學生分數位置）
        """
        comparison = DepartmentComparator.compare_departments(department_ids, exam_year_id)
        
        if 'error' in comparison:
            return comparison
        
        # 為每個系所計算學生分數的位置
        for dept_data in comparison['departments']:
            percentile_50 = dept_data.get('percentile_50')
            if percentile_50:
                score_diff = student_score - percentile_50
                dept_data['student_score'] = student_score
                dept_data['score_difference'] = score_diff
                dept_data['student_position'] = DepartmentComparator._calculate_position(
                    student_score,
                    dept_data.get('min_score'),
                    dept_data.get('percentile_25'),
                    percentile_50,
                    dept_data.get('percentile_75'),
                    dept_data.get('max_score')
                )
        
        return comparison
    
    @staticmethod
    def _calculate_position(score: float, min_score: Optional[float],
                           p25: Optional[float], p50: Optional[float],
                           p75: Optional[float], max_score: Optional[float]) -> str:
        """計算學生分數在系所中的位置"""
        if not p50:
            return '未知'
        
        if score >= (p75 or max_score or p50):
            return '前25%'
        elif score >= p50:
            return '25%-50%'
        elif score >= (p25 or min_score or p50):
            return '50%-75%'
        else:
            return '後25%'


class TrendAnalyzer:
    """趨勢分析器（擴展版）"""
    
    @staticmethod
    def analyze_department_trend(department_id: int, years: int = 5) -> Dict:
        """
        分析系所多年趨勢
        
        Args:
            department_id: 系所 ID
            years: 分析年數
            
        Returns:
            dict: 趨勢分析結果
        """
        scores = AdmissionScore.query.join(ExamYear).filter(
            AdmissionScore.department_id == department_id
        ).order_by(ExamYear.year.desc()).limit(years).all()
        
        if len(scores) < 2:
            return {'error': '資料不足'}
        
        years_list = [s.exam_year.year for s in scores]
        avg_scores = [s.percentile_50 for s in scores]
        min_scores = [s.min_score for s in scores]
        max_scores = [s.max_score for s in scores]
        
        # 計算趨勢
        if len(avg_scores) >= 2:
            slope, intercept, r_value, p_value, std_err = np.polyfit(
                range(len(avg_scores)), avg_scores, 1
            )
            
            trend = "上升" if slope > 0 else "下降" if slope < 0 else "穩定"
            
            # 預測下一年度
            next_year_score = intercept + slope * len(avg_scores)
            
            return {
                'years': years_list,
                'avg_scores': avg_scores,
                'min_scores': min_scores,
                'max_scores': max_scores,
                'trend': trend,
                'slope': float(slope),
                'r_squared': float(r_value ** 2),
                'prediction_next_year': float(next_year_score),
                'volatility': float(np.std(avg_scores))  # 波動性
            }
        
        return {'error': '無法計算趨勢'}


class VolunteerSimulator:
    """志願選填模擬器"""
    
    @staticmethod
    def simulate_volunteer_selection(student_score: float,
                                    department_ids: List[int],
                                    exam_year_id: int,
                                    selection_order: Optional[List[int]] = None) -> Dict:
        """
        模擬志願選填結果
        
        Args:
            student_score: 學生分數
            department_ids: 系所 ID 列表（志願順序）
            exam_year_id: 考試年度 ID
            selection_order: 選填順序（如果為 None，使用 department_ids 順序）
            
        Returns:
            dict: 模擬結果
        """
        if selection_order is None:
            selection_order = department_ids
        
        results = []
        admitted_department = None
        
        for order, dept_id in enumerate(selection_order, 1):
            if dept_id not in department_ids:
                continue
            
            prediction = PredictionEngine.predict_for_department(
                student_score, dept_id, exam_year_id
            )
            
            if prediction:
                # 簡化模擬：如果機率 > 70%，假設錄取
                is_admitted = prediction['probability'] > 0.70
                
                result = {
                    'order': order,
                    'department_id': dept_id,
                    'department_name': prediction['department_name'],
                    'probability': prediction['probability'],
                    'prediction_type': prediction['prediction_type'],
                    'is_admitted': is_admitted
                }
                
                results.append(result)
                
                if is_admitted and not admitted_department:
                    admitted_department = result
        
        return {
            'student_score': student_score,
            'total_volunteers': len(results),
            'results': results,
            'admitted_department': admitted_department,
            'recommendation': VolunteerSimulator._generate_recommendation(results, admitted_department)
        }
    
    @staticmethod
    def _generate_recommendation(results: List[Dict], admitted: Optional[Dict]) -> str:
        """生成建議"""
        if admitted:
            return f"根據模擬，您最有可能被 {admitted['department_name']} 錄取（第 {admitted['order']} 志願）"
        
        safe_count = sum(1 for r in results if r['prediction_type'] == '安全')
        stable_count = sum(1 for r in results if r['prediction_type'] == '穩妥')
        
        if safe_count == 0 and stable_count == 0:
            return "建議調整志願順序，將錄取機率較高的系所排在前面"
        elif safe_count > 0:
            return f"建議將 {safe_count} 個安全區系所排在前面，確保有錄取機會"
        else:
            return f"建議增加更多穩妥區系所，提高錄取機會"


class ProgressTracker:
    """進步追蹤器"""
    
    @staticmethod
    def track_student_progress(student_id: int, exam_type: str = None) -> Dict:
        """
        追蹤學生進步情況
        
        Args:
            student_id: 學生 ID
            exam_type: 考試類型（可選）
            
        Returns:
            dict: 進步追蹤結果
        """
        query = MockExamScore.query.filter_by(student_id=student_id)
        
        if exam_type:
            query = query.filter_by(exam_type=exam_type)
        
        mock_exams = query.order_by(MockExamScore.exam_date.asc()).all()
        
        if len(mock_exams) < 2:
            return {'error': '需要至少兩次模擬考記錄'}
        
        progress_data = []
        total_scores = []
        dates = []
        
        for exam in mock_exams:
            progress_data.append({
                'exam_name': exam.exam_name,
                'exam_date': exam.exam_date.isoformat() if exam.exam_date else None,
                'total_score': exam.total_score,
                'chinese_score': exam.chinese_score,
                'english_score': exam.english_score,
                'math_score': exam.math_score,
            })
            total_scores.append(exam.total_score)
            dates.append(exam.exam_date if exam.exam_date else datetime.now().date())
        
        # 計算進步趨勢
        if len(total_scores) >= 2:
            first_score = total_scores[0]
            last_score = total_scores[-1]
            improvement = last_score - first_score
            improvement_rate = (improvement / first_score * 100) if first_score > 0 else 0
            
            # 計算平均進步速度
            days_diff = (dates[-1] - dates[0]).days if len(dates) > 1 else 1
            daily_improvement = improvement / days_diff if days_diff > 0 else 0
            
            return {
                'exams': progress_data,
                'first_score': float(first_score),
                'last_score': float(last_score),
                'improvement': float(improvement),
                'improvement_rate': float(improvement_rate),
                'daily_improvement': float(daily_improvement),
                'trend': '上升' if improvement > 0 else '下降' if improvement < 0 else '穩定',
                'prediction_final': VolunteerSimulator._predict_final_score(total_scores)
            }
        
        return {'error': '無法計算進步趨勢'}
    
    @staticmethod
    def _predict_final_score(scores: List[float]) -> float:
        """預測最終分數（簡單線性回歸）"""
        if len(scores) < 2:
            return scores[0] if scores else 0
        
        x = np.array(range(len(scores)))
        y = np.array(scores)
        
        slope, intercept = np.polyfit(x, y, 1)
        
        # 預測下一次考試分數
        next_score = intercept + slope * len(scores)
        
        return float(next_score)


class DataExporter:
    """資料匯出器"""
    
    @staticmethod
    def export_predictions_to_csv(student_id: int, output_path: str) -> bool:
        """
        匯出預測記錄為 CSV
        
        Args:
            student_id: 學生 ID
            output_path: 輸出檔案路徑
            
        Returns:
            bool: 是否成功
        """
        try:
            predictions = StudentPrediction.query.filter_by(
                student_id=student_id
            ).join(Department).join(MockExamScore).all()
            
            data = []
            for pred in predictions:
                data.append({
                    '預測時間': pred.created_at.strftime('%Y-%m-%d %H:%M') if pred.created_at else '',
                    '系所名稱': pred.department.university_name + ' ' + pred.department.department_name,
                    '預測類型': pred.prediction_type,
                    '錄取機率': f"{pred.probability * 100:.1f}%",
                    '模擬考名稱': pred.mock_exam.exam_name,
                    '模擬考日期': pred.mock_exam.exam_date.isoformat() if pred.mock_exam.exam_date else ''
                })
            
            df = pd.DataFrame(data)
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            
            return True
            
        except Exception as e:
            logger.error(f"匯出失敗: {str(e)}")
            return False
    
    @staticmethod
    def export_comparison_to_excel(comparison_data: Dict, output_path: str) -> bool:
        """
        匯出比較結果為 Excel
        
        Args:
            comparison_data: 比較資料
            output_path: 輸出檔案路徑
            
        Returns:
            bool: 是否成功
        """
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df = pd.DataFrame(comparison_data.get('departments', []))
                df.to_excel(writer, sheet_name='系所比較', index=False)
            
            return True
            
        except Exception as e:
            logger.error(f"匯出失敗: {str(e)}")
            return False

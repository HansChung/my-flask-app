"""
資料驗證工具
檢查資料完整性、異常值等
"""
from models import db
from models.prediction_models import (
    Department, AdmissionScore, ExamYear, MockExamScore
)
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class DataValidator:
    """資料驗證器"""
    
    @staticmethod
    def validate_all() -> Dict:
        """
        驗證所有資料
        
        Returns:
            dict: 驗證結果
        """
        results = {
            'departments': DataValidator.validate_departments(),
            'admission_scores': DataValidator.validate_admission_scores(),
            'exam_years': DataValidator.validate_exam_years(),
            'mock_exams': DataValidator.validate_mock_exams(),
            'summary': {}
        }
        
        # 計算摘要
        total_issues = sum(len(r.get('issues', [])) for r in results.values() if isinstance(r, dict))
        total_items = sum(r.get('total', 0) for r in results.values() if isinstance(r, dict))
        
        results['summary'] = {
            'total_items': total_items,
            'total_issues': total_issues,
            'health_score': max(0, 100 - (total_issues / max(total_items, 1) * 100))
        }
        
        return results
    
    @staticmethod
    def validate_departments() -> Dict:
        """驗證系所資料"""
        departments = Department.query.all()
        issues = []
        
        for dept in departments:
            # 檢查必填欄位
            if not dept.university_name:
                issues.append({
                    'type': 'missing_field',
                    'item': f"系所 ID {dept.id}",
                    'field': 'university_name',
                    'severity': 'high',
                    'message': '缺少大學名稱'
                })
            
            if not dept.department_name:
                issues.append({
                    'type': 'missing_field',
                    'item': f"系所 ID {dept.id}",
                    'field': 'department_name',
                    'severity': 'high',
                    'message': '缺少系所名稱'
                })
            
            if not dept.exam_type:
                issues.append({
                    'type': 'missing_field',
                    'item': f"系所 ID {dept.id}",
                    'field': 'exam_type',
                    'severity': 'high',
                    'message': '缺少考試類型'
                })
            
            # 檢查重複
            duplicates = Department.query.filter_by(
                university_name=dept.university_name,
                department_name=dept.department_name,
                exam_type=dept.exam_type
            ).all()
            
            if len(duplicates) > 1:
                issues.append({
                    'type': 'duplicate',
                    'item': f"{dept.university_name} {dept.department_name}",
                    'severity': 'medium',
                    'message': f'發現 {len(duplicates)} 筆重複記錄'
                })
        
        return {
            'total': len(departments),
            'issues': issues,
            'status': 'healthy' if len(issues) == 0 else 'has_issues'
        }
    
    @staticmethod
    def validate_admission_scores() -> Dict:
        """驗證錄取分數資料"""
        scores = AdmissionScore.query.all()
        issues = []
        
        for score in scores:
            # 檢查分數邏輯
            if score.min_score and score.max_score:
                if score.min_score > score.max_score:
                    issues.append({
                        'type': 'logic_error',
                        'item': f"錄取分數 ID {score.id}",
                        'severity': 'high',
                        'message': '最低分高於最高分'
                    })
            
            if score.percentile_25 and score.percentile_50 and score.percentile_75:
                if not (score.percentile_25 <= score.percentile_50 <= score.percentile_75):
                    issues.append({
                        'type': 'logic_error',
                        'item': f"錄取分數 ID {score.id}",
                        'severity': 'high',
                        'message': '百分位數順序錯誤'
                    })
            
            # 檢查異常值（分數過高或過低）
            if score.percentile_50:
                if score.percentile_50 < 0 or score.percentile_50 > 100:
                    issues.append({
                        'type': 'outlier',
                        'item': f"錄取分數 ID {score.id}",
                        'severity': 'medium',
                        'message': f'中位數異常: {score.percentile_50}'
                    })
            
            # 檢查關聯
            if not score.department:
                issues.append({
                    'type': 'orphan',
                    'item': f"錄取分數 ID {score.id}",
                    'severity': 'high',
                    'message': '關聯的系所不存在'
                })
            
            if not score.exam_year:
                issues.append({
                    'type': 'orphan',
                    'item': f"錄取分數 ID {score.id}",
                    'severity': 'high',
                    'message': '關聯的考試年度不存在'
                })
        
        return {
            'total': len(scores),
            'issues': issues,
            'status': 'healthy' if len(issues) == 0 else 'has_issues'
        }
    
    @staticmethod
    def validate_exam_years() -> Dict:
        """驗證考試年度資料"""
        exam_years = ExamYear.query.all()
        issues = []
        
        for year in exam_years:
            # 檢查年度合理性
            if year.year < 2000 or year.year > 2100:
                issues.append({
                    'type': 'invalid_value',
                    'item': f"考試年度 ID {year.id}",
                    'severity': 'medium',
                    'message': f'年度異常: {year.year}'
                })
            
            # 檢查考試類型
            if year.exam_type not in ['學測', '統測']:
                issues.append({
                    'type': 'invalid_value',
                    'item': f"考試年度 ID {year.id}",
                    'severity': 'medium',
                    'message': f'考試類型異常: {year.exam_type}'
                })
        
        return {
            'total': len(exam_years),
            'issues': issues,
            'status': 'healthy' if len(issues) == 0 else 'has_issues'
        }
    
    @staticmethod
    def validate_mock_exams() -> Dict:
        """驗證模擬考資料"""
        mock_exams = MockExamScore.query.all()
        issues = []
        
        for exam in mock_exams:
            # 檢查分數合理性
            if exam.total_score:
                if exam.total_score < 0 or exam.total_score > 500:
                    issues.append({
                        'type': 'outlier',
                        'item': f"模擬考 ID {exam.id}",
                        'severity': 'medium',
                        'message': f'總分異常: {exam.total_score}'
                    })
            
            # 檢查關聯
            if not exam.student:
                issues.append({
                    'type': 'orphan',
                    'item': f"模擬考 ID {exam.id}",
                    'severity': 'high',
                    'message': '關聯的學生不存在'
                })
        
        return {
            'total': len(mock_exams),
            'issues': issues,
            'status': 'healthy' if len(issues) == 0 else 'has_issues'
        }
    
    @staticmethod
    def find_missing_data(exam_year_id: int) -> Dict:
        """
        找出缺失的資料
        
        Args:
            exam_year_id: 考試年度 ID
            
        Returns:
            dict: 缺失資料列表
        """
        exam_year = ExamYear.query.get(exam_year_id)
        if not exam_year:
            return {'error': '找不到考試年度'}
        
        # 找出沒有錄取分數的系所
        departments = Department.query.filter_by(
            exam_type=exam_year.exam_type,
            is_active=True
        ).all()
        
        missing_scores = []
        for dept in departments:
            score = AdmissionScore.query.filter_by(
                department_id=dept.id,
                exam_year_id=exam_year_id
            ).first()
            
            if not score:
                missing_scores.append({
                    'department_id': dept.id,
                    'department_name': f"{dept.university_name} {dept.department_name}"
                })
        
        return {
            'exam_year': exam_year.year,
            'exam_type': exam_year.exam_type,
            'total_departments': len(departments),
            'departments_with_scores': len(departments) - len(missing_scores),
            'departments_without_scores': len(missing_scores),
            'missing_departments': missing_scores[:50]  # 最多顯示50個
        }
    
    @staticmethod
    def check_data_consistency() -> Dict:
        """檢查資料一致性"""
        issues = []
        
        # 檢查系所與錄取分數的一致性
        departments = Department.query.all()
        for dept in departments:
            scores = AdmissionScore.query.filter_by(department_id=dept.id).all()
            
            if len(scores) == 0:
                issues.append({
                    'type': 'missing_data',
                    'item': f"{dept.university_name} {dept.department_name}",
                    'severity': 'low',
                    'message': '沒有錄取分數記錄'
                })
        
        return {
            'issues': issues,
            'total_issues': len(issues)
        }

"""
同儕比較模組（匿名）
與同校/同地區學生進行匿名比較
"""
from models import db
from models.prediction_models import MockExamScore, User
from typing import Dict, List, Optional
import numpy as np
import logging

logger = logging.getLogger(__name__)


class PeerComparison:
    """同儕比較器"""
    
    @staticmethod
    def get_peer_statistics(student_id: int, exam_type: str = None,
                           location: Optional[str] = None,
                           school: Optional[str] = None) -> Dict:
        """
        取得同儕統計資料（匿名）
        
        Args:
            student_id: 學生 ID
            exam_type: 考試類型
            location: 地區（可選）
            school: 學校（可選，目前未實作）
            
        Returns:
            dict: 統計結果
        """
        # 取得學生的最新模擬考成績
        query = MockExamScore.query.filter_by(student_id=student_id)
        if exam_type:
            query = query.filter_by(exam_type=exam_type)
        
        student_exam = query.order_by(MockExamScore.exam_date.desc()).first()
        
        if not student_exam:
            return {'error': '找不到學生的模擬考記錄'}
        
        student_score = student_exam.total_score
        
        # 取得同儕資料（匿名）
        # 注意：這裡需要根據實際需求調整查詢條件
        peer_query = MockExamScore.query.filter(
            MockExamScore.student_id != student_id,
            MockExamScore.exam_type == student_exam.exam_type
        )
        
        # 如果有地區資訊，可以加入篩選（需要擴展 User 模型加入地區欄位）
        # 目前簡化處理，取得所有同類型考試的成績
        
        peer_exams = peer_query.all()
        
        if len(peer_exams) < 5:
            return {
                'error': '同儕資料不足（至少需要5筆）',
                'peer_count': len(peer_exams)
            }
        
        peer_scores = [exam.total_score for exam in peer_exams if exam.total_score]
        
        if not peer_scores:
            return {'error': '無法取得同儕分數資料'}
        
        # 計算統計資料
        peer_mean = np.mean(peer_scores)
        peer_std = np.std(peer_scores)
        peer_median = np.median(peer_scores)
        peer_min = np.min(peer_scores)
        peer_max = np.max(peer_scores)
        
        # 計算學生排名（百分位數）
        percentile = (sum(1 for s in peer_scores if s <= student_score) / len(peer_scores)) * 100
        
        # 計算分數區間分布
        score_ranges = {
            '0-20': sum(1 for s in peer_scores if 0 <= s < 20),
            '20-40': sum(1 for s in peer_scores if 20 <= s < 40),
            '40-60': sum(1 for s in peer_scores if 40 <= s < 60),
            '60-80': sum(1 for s in peer_scores if 60 <= s < 80),
            '80-100': sum(1 for s in peer_scores if 80 <= s <= 100)
        }
        
        return {
            'student_score': float(student_score),
            'peer_count': len(peer_scores),
            'peer_statistics': {
                'mean': float(peer_mean),
                'median': float(peer_median),
                'std': float(peer_std),
                'min': float(peer_min),
                'max': float(peer_max)
            },
            'student_percentile': float(percentile),
            'score_distribution': score_ranges,
            'comparison': {
                'vs_mean': float(student_score - peer_mean),
                'vs_median': float(student_score - peer_median),
                'position': PeerComparison._get_position_description(percentile)
            }
        }
    
    @staticmethod
    def _get_position_description(percentile: float) -> str:
        """取得位置描述"""
        if percentile >= 90:
            return '前10%'
        elif percentile >= 75:
            return '前25%'
        elif percentile >= 50:
            return '前50%'
        elif percentile >= 25:
            return '後50%'
        else:
            return '後25%'
    
    @staticmethod
    def compare_subjects(student_id: int, exam_type: str = None) -> Dict:
        """
        比較各科成績（匿名）
        
        Args:
            student_id: 學生 ID
            exam_type: 考試類型
            
        Returns:
            dict: 各科比較結果
        """
        # 取得學生最新模擬考
        query = MockExamScore.query.filter_by(student_id=student_id)
        if exam_type:
            query = query.filter_by(exam_type=exam_type)
        
        student_exam = query.order_by(MockExamScore.exam_date.desc()).first()
        
        if not student_exam:
            return {'error': '找不到學生的模擬考記錄'}
        
        # 取得同儕資料
        peer_query = MockExamScore.query.filter(
            MockExamScore.student_id != student_id,
            MockExamScore.exam_type == student_exam.exam_type
        )
        
        peer_exams = peer_query.all()
        
        if len(peer_exams) < 5:
            return {'error': '同儕資料不足'}
        
        # 各科比較
        subjects = {
            'chinese': '國文',
            'english': '英文',
            'math': '數學',
            'social': '社會',
            'science': '自然'
        }
        
        comparison = {}
        
        for key, name in subjects.items():
            attr_name = f'{key}_score'
            student_score = getattr(student_exam, attr_name, None)
            
            if student_score is None:
                continue
            
            peer_scores = [getattr(exam, attr_name, None) for exam in peer_exams]
            peer_scores = [s for s in peer_scores if s is not None]
            
            if len(peer_scores) < 3:
                continue
            
            peer_mean = np.mean(peer_scores)
            percentile = (sum(1 for s in peer_scores if s <= student_score) / len(peer_scores)) * 100
            
            comparison[key] = {
                'name': name,
                'student_score': float(student_score),
                'peer_mean': float(peer_mean),
                'difference': float(student_score - peer_mean),
                'percentile': float(percentile),
                'strength': '強項' if student_score > peer_mean else '弱項' if student_score < peer_mean else '平均'
            }
        
        return {
            'student_id': student_id,
            'subjects': comparison
        }

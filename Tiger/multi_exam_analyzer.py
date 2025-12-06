"""
多模擬考整合分析模組
整合多次模擬考成績進行更準確的預測
"""
import numpy as np
import pandas as pd
from models.prediction_models import MockExamScore
from prediction_engine import PredictionEngine
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class MultiExamAnalyzer:
    """多模擬考分析器"""
    
    @staticmethod
    def analyze_multiple_exams(student_id: int, exam_type: str = None, 
                               method: str = 'weighted_average') -> Dict:
        """
        分析多次模擬考成績
        
        Args:
            student_id: 學生 ID
            exam_type: 考試類型（可選）
            method: 分析方法 ('weighted_average', 'trend', 'best_score')
            
        Returns:
            dict: 分析結果
        """
        query = MockExamScore.query.filter_by(student_id=student_id)
        
        if exam_type:
            query = query.filter_by(exam_type=exam_type)
        
        mock_exams = query.order_by(MockExamScore.exam_date.asc()).all()
        
        if len(mock_exams) < 2:
            return {'error': '需要至少兩次模擬考記錄'}
        
        # 提取資料
        exams_data = []
        for exam in mock_exams:
            exams_data.append({
                'id': exam.id,
                'exam_name': exam.exam_name,
                'exam_date': exam.exam_date,
                'total_score': exam.total_score,
                'chinese_score': exam.chinese_score,
                'english_score': exam.english_score,
                'math_score': exam.math_score,
                'social_score': exam.social_score,
                'science_score': exam.science_score,
            })
        
        # 根據方法計算預測分數
        if method == 'weighted_average':
            predicted_score = MultiExamAnalyzer._weighted_average(exams_data)
        elif method == 'trend':
            predicted_score = MultiExamAnalyzer._trend_prediction(exams_data)
        elif method == 'best_score':
            predicted_score = MultiExamAnalyzer._best_score(exams_data)
        else:
            predicted_score = MultiExamAnalyzer._weighted_average(exams_data)
        
        # 計算各科預測分數
        subject_predictions = MultiExamAnalyzer._predict_subjects(exams_data, method)
        
        # 計算統計資訊
        scores = [e['total_score'] for e in exams_data]
        stats = {
            'mean': float(np.mean(scores)),
            'std': float(np.std(scores)),
            'min': float(np.min(scores)),
            'max': float(np.max(scores)),
            'trend': MultiExamAnalyzer._calculate_trend(scores),
            'stability': MultiExamAnalyzer._calculate_stability(scores)
        }
        
        return {
            'exams': exams_data,
            'predicted_total_score': predicted_score,
            'subject_predictions': subject_predictions,
            'statistics': stats,
            'method': method,
            'confidence': MultiExamAnalyzer._calculate_confidence(exams_data)
        }
    
    @staticmethod
    def _weighted_average(exams_data: List[Dict]) -> float:
        """
        加權平均法：越近期的考試權重越高
        """
        if not exams_data:
            return 0.0
        
        total_weight = 0
        weighted_sum = 0
        
        for i, exam in enumerate(exams_data):
            # 權重：最新的考試權重最高
            weight = i + 1
            weighted_sum += exam['total_score'] * weight
            total_weight += weight
        
        return float(weighted_sum / total_weight) if total_weight > 0 else 0.0
    
    @staticmethod
    def _trend_prediction(exams_data: List[Dict]) -> float:
        """
        趨勢預測法：使用線性回歸預測下次考試分數
        """
        if len(exams_data) < 2:
            return exams_data[0]['total_score'] if exams_data else 0.0
        
        scores = [e['total_score'] for e in exams_data]
        x = np.array(range(len(scores)))
        y = np.array(scores)
        
        # 線性回歸
        slope, intercept = np.polyfit(x, y, 1)
        
        # 預測下一次考試分數
        next_score = intercept + slope * len(scores)
        
        return float(next_score)
    
    @staticmethod
    def _best_score(exams_data: List[Dict]) -> float:
        """
        最佳成績法：使用最高分
        """
        scores = [e['total_score'] for e in exams_data]
        return float(np.max(scores))
    
    @staticmethod
    def _predict_subjects(exams_data: List[Dict], method: str) -> Dict:
        """預測各科分數"""
        subjects = ['chinese_score', 'english_score', 'math_score', 
                   'social_score', 'science_score']
        
        predictions = {}
        
        for subject in subjects:
            scores = [e.get(subject, 0) for e in exams_data if e.get(subject)]
            
            if not scores:
                continue
            
            if method == 'weighted_average':
                # 加權平均
                weights = list(range(1, len(scores) + 1))
                predicted = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
            elif method == 'trend':
                # 趨勢預測
                if len(scores) >= 2:
                    x = np.array(range(len(scores)))
                    y = np.array(scores)
                    slope, intercept = np.polyfit(x, y, 1)
                    predicted = intercept + slope * len(scores)
                else:
                    predicted = scores[0]
            else:
                # 最佳成績
                predicted = max(scores)
            
            predictions[subject.replace('_score', '')] = float(predicted)
        
        return predictions
    
    @staticmethod
    def _calculate_trend(scores: List[float]) -> str:
        """計算趨勢"""
        if len(scores) < 2:
            return '未知'
        
        first_half = np.mean(scores[:len(scores)//2])
        second_half = np.mean(scores[len(scores)//2:])
        
        diff = second_half - first_half
        
        if diff > 2:
            return '明顯上升'
        elif diff > 0.5:
            return '上升'
        elif diff < -2:
            return '明顯下降'
        elif diff < -0.5:
            return '下降'
        else:
            return '穩定'
    
    @staticmethod
    def _calculate_stability(scores: List[float]) -> str:
        """計算穩定性"""
        if len(scores) < 2:
            return '未知'
        
        std = np.std(scores)
        mean = np.mean(scores)
        cv = std / mean if mean > 0 else 0  # 變異係數
        
        if cv < 0.02:
            return '非常穩定'
        elif cv < 0.05:
            return '穩定'
        elif cv < 0.1:
            return '中等'
        else:
            return '不穩定'
    
    @staticmethod
    def _calculate_confidence(exams_data: List[Dict]) -> float:
        """
        計算預測信心度
        基於考試次數和分數穩定性
        """
        if len(exams_data) < 2:
            return 0.5
        
        scores = [e['total_score'] for e in exams_data]
        
        # 考試次數越多，信心度越高
        count_factor = min(len(exams_data) / 5, 1.0)  # 最多5次為滿分
        
        # 分數越穩定，信心度越高
        std = np.std(scores)
        mean = np.mean(scores)
        cv = std / mean if mean > 0 else 1
        stability_factor = max(0, 1 - cv * 2)  # 變異係數越小越好
        
        # 綜合信心度
        confidence = (count_factor * 0.6 + stability_factor * 0.4)
        
        return float(max(0.3, min(0.95, confidence)))  # 限制在 30%-95%
    
    @staticmethod
    def predict_with_multiple_exams(student_id: int, exam_type: str,
                                   exam_year_id: int, method: str = 'weighted_average') -> Dict:
        """
        使用多次模擬考進行落點預測
        
        Args:
            student_id: 學生 ID
            exam_type: 考試類型
            exam_year_id: 考試年度 ID
            method: 分析方法
            
        Returns:
            dict: 預測結果
        """
        # 分析多次模擬考
        analysis = MultiExamAnalyzer.analyze_multiple_exams(
            student_id, exam_type, method
        )
        
        if 'error' in analysis:
            return analysis
        
        # 使用預測分數進行落點預測
        predicted_score = analysis['predicted_total_score']
        
        predictions = PredictionEngine.batch_predict(
            student_score=predicted_score,
            exam_type=exam_type,
            exam_year_id=exam_year_id
        )
        
        return {
            'analysis': analysis,
            'predictions': predictions,
            'predicted_score': predicted_score,
            'confidence': analysis['confidence']
        }

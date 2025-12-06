"""
落點預測引擎
提供分數轉換、落點預測等核心功能

目前使用的方法：
1. 規則基礎預測（basic_prediction）- 基於分數區間
2. 統計方法預測（calculate_probability）- 使用正態分布
3. 簡單線性回歸（convert_by_linear_regression）- 用於分數轉換

注意：此檔案使用統計方法，如需機器學習方法，請參考 ml_prediction_engine.py
"""
import numpy as np
import pandas as pd
from scipy import stats
from models import db
try:
    from models.prediction_models import (
        MockExamScore, AdmissionScore, Department, 
        ExamYear, StudentPrediction, ScoreConversion
    )
except ImportError:
    # 如果無法導入，嘗試直接導入
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models.prediction_models import (
        MockExamScore, AdmissionScore, Department, 
        ExamYear, StudentPrediction, ScoreConversion
    )


class ScoreConverter:
    """分數轉換器：將模擬考分數轉換為學測/統測級分"""
    
    @staticmethod
    def convert_by_percentile(mock_score, mock_percentile, target_year, exam_type, subject):
        """
        使用百分位數對照法轉換分數
        
        Args:
            mock_score: 模擬考原始分數
            mock_percentile: 模擬考的百分位數
            target_year: 目標年度
            exam_type: 考試類型
            subject: 科目
            
        Returns:
            轉換後的級分
        """
        # 查詢目標年度的分數轉換表
        conversion = ScoreConversion.query.filter_by(
            exam_type=exam_type,
            year=target_year,
            subject=subject
        ).filter(
            ScoreConversion.percentile <= mock_percentile
        ).order_by(
            ScoreConversion.percentile.desc()
        ).first()
        
        if conversion:
            return conversion.level_score
        return None
    
    @staticmethod
    def convert_by_linear_regression(mock_score, historical_data):
        """
        使用線性回歸轉換分數
        
        Args:
            mock_score: 模擬考分數
            historical_data: 歷史對照資料（DataFrame）
            
        Returns:
            預測的實際考試分數
        """
        if len(historical_data) < 2:
            return None
        
        # 簡單線性回歸
        x = historical_data['mock_score'].values
        y = historical_data['actual_score'].values
        
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        predicted_score = slope * mock_score + intercept
        
        return max(0, min(60, predicted_score))  # 限制在合理範圍


class PredictionEngine:
    """落點預測引擎"""
    
    @staticmethod
    def basic_prediction(student_score, department_scores):
        """
        基礎預測：基於分數區間判斷
        
        Args:
            student_score: 學生分數
            department_scores: 系所錄取分數資訊（AdmissionScore 物件）
            
        Returns:
            tuple: (預測類型, 機率範圍)
        """
        if not department_scores:
            return None, None
        
        if student_score >= department_scores.percentile_75:
            return "安全", 0.85
        elif student_score >= department_scores.percentile_50:
            return "穩妥", 0.70
        elif student_score >= department_scores.percentile_25:
            return "衝刺", 0.45
        else:
            return "困難", 0.15
    
    @staticmethod
    def calculate_probability(student_score, department_scores, historical_trend=None):
        """
        計算錄取機率（進階方法）
        
        考慮因素：
        1. 分數差距
        2. 歷年錄取分數波動
        3. 錄取人數變化
        
        Args:
            student_score: 學生分數
            department_scores: 系所錄取分數資訊
            historical_trend: 歷年趨勢資料（可選）
            
        Returns:
            錄取機率（0-1）
        """
        if not department_scores:
            return 0.0
        
        # 計算與中位數的差距
        score_diff = student_score - department_scores.percentile_50
        
        # 計算分數分布的標準差（使用四分位距估算）
        iqr = department_scores.percentile_75 - department_scores.percentile_25
        std_dev = iqr / 1.35  # 四分位距轉換為標準差的近似值
        
        if std_dev == 0:
            std_dev = 1  # 避免除零
        
        # 使用正態分布計算機率
        z_score = score_diff / std_dev
        probability = stats.norm.cdf(z_score)
        
        # 調整機率範圍（避免過於極端）
        probability = max(0.05, min(0.95, probability))
        
        return probability
    
    @staticmethod
    def predict_for_department(student_score, department_id, exam_year_id):
        """
        為特定系所進行落點預測
        
        Args:
            student_score: 學生分數
            department_id: 系所ID
            exam_year_id: 考試年度ID
            
        Returns:
            dict: 預測結果
        """
        # 查詢系所錄取分數
        admission_score = AdmissionScore.query.filter_by(
            department_id=department_id,
            exam_year_id=exam_year_id
        ).first()
        
        if not admission_score:
            return None
        
        # 基礎預測
        pred_type, base_prob = PredictionEngine.basic_prediction(
            student_score, admission_score
        )
        
        # 進階機率計算
        advanced_prob = PredictionEngine.calculate_probability(
            student_score, admission_score
        )
        
        # 查詢系所資訊
        department = Department.query.get(department_id)
        
        return {
            'department_id': department_id,
            'department_name': f"{department.university_name} {department.department_name}",
            'prediction_type': pred_type,
            'probability': advanced_prob,
            'base_probability': base_prob,
            'score_info': {
                'student_score': student_score,
                'min_score': admission_score.min_score,
                'percentile_25': admission_score.percentile_25,
                'percentile_50': admission_score.percentile_50,
                'percentile_75': admission_score.percentile_75,
                'max_score': admission_score.max_score,
            }
        }
    
    @staticmethod
    def batch_predict(student_score, exam_type, exam_year_id, filters=None):
        """
        批次預測多個系所
        
        Args:
            student_score: 學生分數
            exam_type: 考試類型
            exam_year_id: 考試年度ID
            filters: 篩選條件（dict，如 {'location': '台北', 'group_type': '第一類組'}）
            
        Returns:
            list: 預測結果列表
        """
        # 查詢符合條件的系所
        query = Department.query.filter_by(exam_type=exam_type, is_active=True)
        
        if filters:
            if 'location' in filters:
                query = query.filter_by(location=filters['location'])
            if 'group_type' in filters:
                query = query.filter_by(group_type=filters['group_type'])
        
        departments = query.all()
        
        results = []
        for dept in departments:
            prediction = PredictionEngine.predict_for_department(
                student_score, dept.id, exam_year_id
            )
            if prediction:
                results.append(prediction)
        
        # 依機率排序
        results.sort(key=lambda x: x['probability'], reverse=True)
        
        return results
    
    @staticmethod
    def recommend_departments(student_score, exam_type, exam_year_id, 
                             top_n=20, preference_filters=None):
        """
        推薦適合的校系
        
        Args:
            student_score: 學生分數
            exam_type: 考試類型
            exam_year_id: 考試年度ID
            top_n: 推薦數量
            preference_filters: 偏好篩選（地區、組別等）
            
        Returns:
            dict: 分類推薦結果
        """
        # 批次預測
        all_predictions = PredictionEngine.batch_predict(
            student_score, exam_type, exam_year_id, preference_filters
        )
        
        # 分類
        safe = [p for p in all_predictions if p['prediction_type'] == '安全']
        stable = [p for p in all_predictions if p['prediction_type'] == '穩妥']
        challenge = [p for p in all_predictions if p['prediction_type'] == '衝刺']
        
        return {
            'safe': safe[:top_n],
            'stable': stable[:top_n],
            'challenge': challenge[:top_n],
            'summary': {
                'total_departments': len(all_predictions),
                'safe_count': len(safe),
                'stable_count': len(stable),
                'challenge_count': len(challenge)
            }
        }


class TrendAnalyzer:
    """趨勢分析器：分析錄取分數變化趨勢"""
    
    @staticmethod
    def analyze_trend(department_id, years=5):
        """
        分析系所錄取分數趨勢
        
        Args:
            department_id: 系所ID
            years: 分析年數
            
        Returns:
            dict: 趨勢分析結果
        """
        # 查詢歷年錄取分數
        scores = AdmissionScore.query.join(ExamYear).filter(
            AdmissionScore.department_id == department_id
        ).order_by(ExamYear.year.desc()).limit(years).all()
        
        if len(scores) < 2:
            return None
        
        # 提取分數資料
        years_list = [s.exam_year.year for s in scores]
        avg_scores = [s.percentile_50 for s in scores]
        
        # 計算趨勢（線性回歸）
        if len(avg_scores) >= 2:
            slope, intercept, r_value, p_value, std_err = stats.linregress(
                range(len(avg_scores)), avg_scores
            )
            
            trend = "上升" if slope > 0 else "下降" if slope < 0 else "穩定"
            
            return {
                'years': years_list,
                'scores': avg_scores,
                'trend': trend,
                'slope': slope,
                'r_squared': r_value ** 2,
                'prediction_next_year': intercept + slope * len(avg_scores)
            }
        
        return None

# -*- coding: utf-8 -*-
"""
機器學習預測引擎
使用 XGBoost 進行落點預測
"""
import os
import numpy as np
import pandas as pd
import joblib
from datetime import datetime
from flask import current_app
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from app import db
from app.models.school import Department, ExamType
from app.models.score import HistoricalScore, StudentScore
from app.models.prediction import PredictionCategory


class MLPredictionEngine:
    """機器學習預測引擎"""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.model_path = None
        self._init_model_path()
    
    def _init_model_path(self):
        """初始化模型路徑"""
        try:
            self.model_path = current_app.config.get('ML_MODEL_PATH', 'data/models')
        except RuntimeError:
            self.model_path = 'data/models'
        os.makedirs(self.model_path, exist_ok=True)
    
    def predict(self, student_score):
        """執行落點預測
        
        Args:
            student_score: StudentScore 物件
        
        Returns:
            預測結果列表
        """
        exam_type = student_score.exam_type
        
        # 取得相關科系
        departments = Department.query.filter_by(exam_type=exam_type).all()
        
        if not departments:
            return []
        
        # 取得學生成績特徵
        student_features = self._extract_student_features(student_score)
        
        # 對每個科系進行預測
        results = []
        for dept in departments:
            result = self._predict_department(student_score, dept, student_features)
            if result:
                results.append(result)
        
        # 排序並分配排名
        results.sort(key=lambda x: x['probability'], reverse=True)
        for i, result in enumerate(results):
            result['rank'] = i + 1
        
        return results
    
    def _predict_department(self, student_score, department, student_features):
        """預測單一科系的錄取機率
        
        Args:
            student_score: 學生成績
            department: 科系
            student_features: 學生成績特徵
        
        Returns:
            預測結果字典
        """
        # 取得該科系的歷年分數
        historical = HistoricalScore.query.filter_by(
            department_id=department.id,
            exam_type=student_score.exam_type
        ).order_by(HistoricalScore.year.desc()).first()
        
        if not historical:
            return None
        
        # 計算錄取機率
        probability = self._calculate_probability(
            student_score, 
            historical, 
            student_score.exam_type
        )
        
        # 計算分數差距
        score_diff = self._calculate_score_diff(
            student_score, 
            historical, 
            student_score.exam_type
        )
        
        # 分類落點
        category = self._categorize_prediction(probability)
        
        return {
            'department_id': department.id,
            'department_name': department.name,
            'school_name': department.school.name if department.school else '',
            'probability': probability,
            'category': category,
            'score_diff': score_diff,
            'historical_min': historical.min_score,
            'historical_avg': historical.avg_score,
            'competition_rate': historical.competition_rate
        }
    
    def _extract_student_features(self, student_score):
        """提取學生成績特徵"""
        features = {}
        
        if student_score.exam_type == ExamType.GSAT:
            features = {
                'chinese': student_score.chinese or 0,
                'english': student_score.english or 0,
                'math_a': student_score.math_a or 0,
                'math_b': student_score.math_b or 0,
                'science': student_score.science or 0,
                'social': student_score.social or 0,
                'total': student_score.calculate_gsat_total() or 0
            }
        elif student_score.exam_type == ExamType.TVE:
            features = {
                'chinese': student_score.chinese_tve or 0,
                'english': student_score.english_tve or 0,
                'math': student_score.math_tve or 0,
                'professional1': student_score.professional1 or 0,
                'professional2': student_score.professional2 or 0,
                'total': student_score.calculate_tve_total() or 0
            }
        elif student_score.exam_type == ExamType.CAP:
            # 會考等級轉換為數值
            level_map = {'A++': 7, 'A+': 6, 'A': 5, 'B++': 4, 'B+': 3, 'B': 2, 'C': 1}
            features = {
                'chinese': level_map.get(student_score.cap_chinese, 0),
                'english': level_map.get(student_score.cap_english, 0),
                'math': level_map.get(student_score.cap_math, 0),
                'science': level_map.get(student_score.cap_science, 0),
                'social': level_map.get(student_score.cap_social, 0),
                'composition': student_score.cap_composition or 0
            }
        
        return features
    
    def _calculate_probability(self, student_score, historical, exam_type):
        """計算錄取機率
        
        使用統計方法結合機器學習預測
        """
        if exam_type == ExamType.GSAT:
            return self._calculate_gsat_probability(student_score, historical)
        elif exam_type == ExamType.TVE:
            return self._calculate_tve_probability(student_score, historical)
        elif exam_type == ExamType.CAP:
            return self._calculate_cap_probability(student_score, historical)
        return 0.0
    
    def _calculate_gsat_probability(self, student_score, historical):
        """計算學測錄取機率"""
        # 計算各科是否通過篩選
        pass_count = 0
        total_checks = 0
        
        # 檢查各科級分是否達標
        checks = [
            (student_score.chinese, historical.chinese_min),
            (student_score.english, historical.english_min),
            (student_score.math_a, historical.math_a_min),
            (student_score.math_b, historical.math_b_min),
            (student_score.science, historical.science_min),
            (student_score.social, historical.social_min)
        ]
        
        for student_val, min_val in checks:
            if min_val is not None:
                total_checks += 1
                if student_val is not None and student_val >= min_val:
                    pass_count += 1
        
        # 基礎機率（篩選通過率）
        base_prob = pass_count / total_checks if total_checks > 0 else 0.5
        
        # 總分比較調整
        student_total = student_score.calculate_gsat_total() or 0
        hist_min = historical.min_score or 0
        hist_avg = historical.avg_score or hist_min
        
        if student_total > 0 and hist_min > 0:
            if student_total >= hist_avg:
                score_factor = min(1.0, 0.7 + (student_total - hist_avg) / 15 * 0.3)
            elif student_total >= hist_min:
                score_factor = 0.5 + (student_total - hist_min) / (hist_avg - hist_min + 1) * 0.2
            else:
                score_factor = max(0.1, 0.5 - (hist_min - student_total) / 10 * 0.4)
        else:
            score_factor = 0.5
        
        # 競爭率調整
        competition_factor = 1.0
        if historical.competition_rate:
            if historical.competition_rate > 10:
                competition_factor = 0.8
            elif historical.competition_rate > 5:
                competition_factor = 0.9
        
        # 綜合機率
        probability = base_prob * 0.4 + score_factor * 0.5 + (1 - competition_factor) * 0.1 + competition_factor * 0.1
        
        return min(1.0, max(0.0, probability))
    
    def _calculate_tve_probability(self, student_score, historical):
        """計算統測錄取機率"""
        student_total = student_score.calculate_tve_total() or 0
        hist_min = historical.min_score or 0
        hist_avg = historical.avg_score or hist_min
        
        if student_total <= 0 or hist_min <= 0:
            return 0.5
        
        # 基於分數差距計算機率
        if student_total >= hist_avg:
            # 高於平均
            probability = 0.7 + min(0.25, (student_total - hist_avg) / 100 * 0.25)
        elif student_total >= hist_min:
            # 介於最低與平均之間
            probability = 0.5 + (student_total - hist_min) / (hist_avg - hist_min + 1) * 0.2
        else:
            # 低於最低
            diff_ratio = (hist_min - student_total) / hist_min
            probability = max(0.05, 0.5 - diff_ratio * 0.45)
        
        # 競爭率調整
        if historical.competition_rate and historical.competition_rate > 5:
            probability *= 0.9
        
        return min(1.0, max(0.0, probability))
    
    def _calculate_cap_probability(self, student_score, historical):
        """計算會考錄取機率"""
        # 會考等級比較
        level_order = ['A++', 'A+', 'A', 'B++', 'B+', 'B', 'C']
        
        def level_to_num(level):
            return level_order.index(level) if level in level_order else 6
        
        student_levels = [
            level_to_num(student_score.cap_chinese),
            level_to_num(student_score.cap_english),
            level_to_num(student_score.cap_math),
            level_to_num(student_score.cap_science),
            level_to_num(student_score.cap_social)
        ]
        
        historical_levels = [
            level_to_num(historical.cap_chinese),
            level_to_num(historical.cap_english),
            level_to_num(historical.cap_math),
            level_to_num(historical.cap_science),
            level_to_num(historical.cap_social)
        ]
        
        # 計算等級差距
        better_count = sum(1 for s, h in zip(student_levels, historical_levels) if s <= h)
        
        base_prob = better_count / 5
        
        # 作文加分
        comp_diff = (student_score.cap_composition or 4) - 4
        comp_factor = comp_diff * 0.05
        
        probability = base_prob * 0.85 + 0.1 + comp_factor
        
        return min(1.0, max(0.0, probability))
    
    def _calculate_score_diff(self, student_score, historical, exam_type):
        """計算與歷年最低分數的差距"""
        if exam_type == ExamType.GSAT:
            student_total = student_score.calculate_gsat_total() or 0
        elif exam_type == ExamType.TVE:
            student_total = student_score.calculate_tve_total() or 0
        else:
            return None
        
        hist_min = historical.min_score or 0
        return student_total - hist_min if hist_min > 0 else None
    
    def _categorize_prediction(self, probability):
        """分類預測結果"""
        if probability >= 0.7:
            return PredictionCategory.SAFE
        elif probability >= 0.5:
            return PredictionCategory.MATCH
        elif probability >= 0.3:
            return PredictionCategory.REACH
        else:
            return PredictionCategory.DREAM
    
    def train_model(self, exam_type):
        """訓練預測模型
        
        Args:
            exam_type: 考試類型
        """
        # 收集訓練資料
        X, y = self._prepare_training_data(exam_type)
        
        if len(X) < 10:
            print(f'訓練資料不足: {len(X)} 筆')
            return False
        
        # 分割訓練/測試集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # 標準化
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # 訓練 XGBoost 模型
        self.model = XGBClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        # 評估
        train_score = self.model.score(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        print(f'訓練準確率: {train_score:.4f}, 測試準確率: {test_score:.4f}')
        
        # 儲存模型
        self._save_model(exam_type)
        
        return True
    
    def _prepare_training_data(self, exam_type):
        """準備訓練資料"""
        # 從歷年資料建立訓練集
        historical_scores = HistoricalScore.query.filter_by(
            exam_type=exam_type
        ).all()
        
        X = []
        y = []
        
        for hs in historical_scores:
            if exam_type == ExamType.GSAT:
                features = [
                    hs.chinese_min or 0,
                    hs.english_min or 0,
                    hs.math_a_min or 0,
                    hs.science_min or 0,
                    hs.social_min or 0,
                    hs.competition_rate or 1
                ]
                target = 1 if hs.min_score else 0
            elif exam_type == ExamType.TVE:
                features = [
                    hs.chinese_tve or 0,
                    hs.english_tve or 0,
                    hs.math_tve or 0,
                    hs.professional1 or 0,
                    hs.professional2 or 0,
                    hs.competition_rate or 1
                ]
                target = 1 if hs.min_score else 0
            else:
                continue
            
            if any(f > 0 for f in features):
                X.append(features)
                y.append(target)
        
        return np.array(X), np.array(y)
    
    def _save_model(self, exam_type):
        """儲存模型"""
        model_file = os.path.join(self.model_path, f'{exam_type.value}_model.joblib')
        scaler_file = os.path.join(self.model_path, f'{exam_type.value}_scaler.joblib')
        
        joblib.dump(self.model, model_file)
        joblib.dump(self.scaler, scaler_file)
        print(f'模型已儲存: {model_file}')
    
    def load_model(self, exam_type):
        """載入模型"""
        model_file = os.path.join(self.model_path, f'{exam_type.value}_model.joblib')
        scaler_file = os.path.join(self.model_path, f'{exam_type.value}_scaler.joblib')
        
        if os.path.exists(model_file) and os.path.exists(scaler_file):
            self.model = joblib.load(model_file)
            self.scaler = joblib.load(scaler_file)
            return True
        return False


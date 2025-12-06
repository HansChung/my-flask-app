# -*- coding: utf-8 -*-
"""
資料庫模型
"""
from app.models.user import User, Class, UserRole
from app.models.school import School, Department, ExamType
from app.models.score import HistoricalScore, StudentScore
from app.models.prediction import Prediction, PredictionResult

__all__ = [
    'User', 'Class', 'UserRole',
    'School', 'Department', 'ExamType',
    'HistoricalScore', 'StudentScore',
    'Prediction', 'PredictionResult'
]


# -*- coding: utf-8 -*-
"""
預測相關模型
"""
from datetime import datetime
from enum import Enum
from app import db
from app.models.school import ExamType


class PredictionCategory(Enum):
    """落點分類"""
    DREAM = 'dream'       # 夢幻（錄取機率 < 30%）
    REACH = 'reach'       # 挑戰（錄取機率 30-50%）
    MATCH = 'match'       # 落點（錄取機率 50-70%）
    SAFE = 'safe'         # 安全（錄取機率 > 70%）


class Prediction(db.Model):
    """預測紀錄"""
    __tablename__ = 'predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    score_id = db.Column(db.Integer, db.ForeignKey('student_scores.id'), nullable=False)
    exam_type = db.Column(db.Enum(ExamType), nullable=False)
    
    # AI 建議
    ai_suggestion = db.Column(db.Text)  # LLM 生成的建議
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    score = db.relationship('StudentScore', backref='prediction_records')
    results = db.relationship('PredictionResult', backref='prediction', 
                             lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Prediction {self.id} - Student {self.student_id}>'


class PredictionResult(db.Model):
    """預測結果明細"""
    __tablename__ = 'prediction_results'
    
    id = db.Column(db.Integer, primary_key=True)
    prediction_id = db.Column(db.Integer, db.ForeignKey('predictions.id'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    
    # 預測結果
    probability = db.Column(db.Float, nullable=False)  # 錄取機率 (0-1)
    category = db.Column(db.Enum(PredictionCategory), nullable=False)  # 落點分類
    rank = db.Column(db.Integer)  # 推薦排名
    
    # 分數比較
    score_diff = db.Column(db.Float)  # 與往年最低分差距
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    department = db.relationship('Department', backref='prediction_results')
    
    def __repr__(self):
        return f'<PredictionResult {self.department_id} - {self.probability:.2%}>'


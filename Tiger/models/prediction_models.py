"""
落點預測系統的資料模型
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import db
from datetime import datetime

class ExamYear(db.Model):
    """考試年度表"""
    __tablename__ = 'exam_years'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_type = db.Column(db.String(20), nullable=False)  # '學測' 或 '統測'
    year = db.Column(db.Integer, nullable=False)
    total_students = db.Column(db.Integer)  # 總考生數
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    admission_scores = db.relationship('AdmissionScore', backref='exam_year', lazy=True)
    
    def __repr__(self):
        return f'<ExamYear {self.year} {self.exam_type}>'


class Department(db.Model):
    """校系資訊表"""
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    university_name = db.Column(db.String(100), nullable=False)
    department_name = db.Column(db.String(200), nullable=False)
    exam_type = db.Column(db.String(20), nullable=False)  # '學測' 或 '統測'
    group_type = db.Column(db.String(50))  # 組別（學測）/ 群別（統測）
    location = db.Column(db.String(50))  # 地區
    is_active = db.Column(db.Boolean, default=True)  # 是否招生中
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    admission_scores = db.relationship('AdmissionScore', backref='department', lazy=True)
    student_predictions = db.relationship('StudentPrediction', backref='department', lazy=True)
    
    def __repr__(self):
        return f'<Department {self.university_name} {self.department_name}>'


class AdmissionScore(db.Model):
    """錄取分數表"""
    __tablename__ = 'admission_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    exam_year_id = db.Column(db.Integer, db.ForeignKey('exam_years.id'), nullable=False)
    
    # 分數資訊
    min_score = db.Column(db.Float)  # 最低錄取分數
    max_score = db.Column(db.Float)  # 最高錄取分數
    avg_score = db.Column(db.Float)  # 平均錄取分數
    percentile_25 = db.Column(db.Float)  # 25百分位數
    percentile_50 = db.Column(db.Float)  # 50百分位數（中位數）
    percentile_75 = db.Column(db.Float)  # 75百分位數
    admission_count = db.Column(db.Integer)  # 錄取人數
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<AdmissionScore Department:{self.department_id} Year:{self.exam_year_id}>'


class MockExamScore(db.Model):
    """模擬考成績表"""
    __tablename__ = 'mock_exam_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    exam_type = db.Column(db.String(20), nullable=False)  # '學測' 或 '統測'
    exam_name = db.Column(db.String(100))  # 模擬考名稱（如：北模、中模等）
    exam_date = db.Column(db.Date)
    
    # 學測科目分數
    chinese_score = db.Column(db.Float)
    english_score = db.Column(db.Float)
    math_score = db.Column(db.Float)
    social_score = db.Column(db.Float)  # 社會（學測）
    science_score = db.Column(db.Float)  # 自然（學測）
    
    # 統測專業科目分數
    professional_score_1 = db.Column(db.Float)
    professional_score_2 = db.Column(db.Float)
    professional_score_3 = db.Column(db.Float)
    
    # 總分與級分
    total_score = db.Column(db.Float)
    level_score = db.Column(db.Float)  # 級分（轉換後）
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    student = db.relationship('User', backref='mock_exam_scores')
    predictions = db.relationship('StudentPrediction', backref='mock_exam', lazy=True)
    
    def __repr__(self):
        return f'<MockExamScore Student:{self.student_id} {self.exam_name}>'


class StudentPrediction(db.Model):
    """學生落點記錄表"""
    __tablename__ = 'student_predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    mock_exam_id = db.Column(db.Integer, db.ForeignKey('mock_exam_scores.id'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    
    # 預測結果
    prediction_type = db.Column(db.String(20))  # '安全'/'穩妥'/'衝刺'/'困難'
    probability = db.Column(db.Float)  # 錄取機率（0-100%）
    predicted_score = db.Column(db.Float)  # 預測分數
    rank_prediction = db.Column(db.Integer)  # 預測排名
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    student = db.relationship('User', backref='predictions')
    
    def __repr__(self):
        return f'<StudentPrediction Student:{self.student_id} Department:{self.department_id}>'


class ScoreConversion(db.Model):
    """分數轉換規則表"""
    __tablename__ = 'score_conversions'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_type = db.Column(db.String(20), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    subject = db.Column(db.String(50), nullable=False)  # 科目名稱
    raw_score = db.Column(db.Float, nullable=False)  # 原始分數
    level_score = db.Column(db.Integer)  # 級分
    percentile = db.Column(db.Float)  # 百分位數
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<ScoreConversion {self.exam_type} {self.year} {self.subject}>'

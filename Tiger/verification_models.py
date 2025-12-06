"""
錄取結果驗證資料模型
"""
from models import db
from datetime import datetime

class AdmissionResult(db.Model):
    """錄取結果記錄表"""
    __tablename__ = 'admission_results'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prediction_id = db.Column(db.Integer, db.ForeignKey('student_predictions.id'), nullable=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    exam_year_id = db.Column(db.Integer, db.ForeignKey('exam_years.id'), nullable=False)
    
    # 錄取結果
    is_admitted = db.Column(db.Boolean, nullable=False)  # 是否錄取
    actual_score = db.Column(db.Float)  # 實際錄取分數（如果知道）
    predicted_score = db.Column(db.Float)  # 預測分數
    predicted_probability = db.Column(db.Float)  # 預測機率
    
    # 驗證資訊
    accuracy = db.Column(db.Float)  # 預測準確度（分數差距）
    prediction_error = db.Column(db.Float)  # 預測誤差
    
    # 備註
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    student = db.relationship('User', backref='admission_results')
    department = db.relationship('Department', backref='admission_results')
    exam_year = db.relationship('ExamYear', backref='admission_results')
    prediction = db.relationship('StudentPrediction', backref='admission_result')

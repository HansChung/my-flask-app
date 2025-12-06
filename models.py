# 從 app 導入 db
from app import db
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

class User(UserMixin, db.Model):
    """使用者模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)
    
    # 關聯
    exams = db.relationship('Exam', backref='user', lazy=True, cascade='all, delete-orphan')
    predictions = db.relationship('Prediction', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """設定密碼"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """檢查密碼"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Exam(db.Model):
    """模擬考記錄模型"""
    __tablename__ = 'exams'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exam_type = db.Column(db.String(20), nullable=False)  # '學測' or '統測'
    exam_name = db.Column(db.String(100))  # 模擬考名稱
    exam_date = db.Column(db.Date, nullable=False)
    
    # 成績（JSON 格式儲存）
    scores = db.Column(db.Text, nullable=False)  # JSON string
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 關聯
    predictions = db.relationship('Prediction', backref='exam', lazy=True)
    
    def get_scores(self):
        """取得成績字典"""
        return json.loads(self.scores) if self.scores else {}
    
    def set_scores(self, scores_dict):
        """設定成績"""
        self.scores = json.dumps(scores_dict, ensure_ascii=False)
    
    def __repr__(self):
        return f'<Exam {self.exam_type} - {self.exam_date}>'


class AdmissionData(db.Model):
    """歷年錄取資料模型"""
    __tablename__ = 'admission_data'
    
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, nullable=False, index=True)
    exam_type = db.Column(db.String(20), nullable=False, index=True)
    school_name = db.Column(db.String(100), nullable=False, index=True)
    department_name = db.Column(db.String(200), nullable=False)
    admission_method = db.Column(db.String(50))
    
    # 錄取分數
    min_score = db.Column(db.Integer)
    avg_score = db.Column(db.Float)
    max_score = db.Column(db.Integer)
    
    # 各科級分（JSON）
    subject_scores = db.Column(db.Text)
    
    # 同分參酌順序（JSON）
    tie_breaking_order = db.Column(db.Text)
    
    # 其他資訊
    quota = db.Column(db.Integer)
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_year_exam_school', 'year', 'exam_type', 'school_name'),
    )
    
    def get_subject_scores(self):
        """取得各科級分"""
        return json.loads(self.subject_scores) if self.subject_scores else {}
    
    def set_subject_scores(self, scores_dict):
        """設定各科級分"""
        self.subject_scores = json.dumps(scores_dict, ensure_ascii=False)
    
    def get_tie_breaking_order(self):
        """取得同分參酌順序"""
        return json.loads(self.tie_breaking_order) if self.tie_breaking_order else []
    
    def __repr__(self):
        return f'<AdmissionData {self.year} {self.school_name} {self.department_name}>'


class ScoreDistribution(db.Model):
    """成績分布模型（用於百分位數轉換）"""
    __tablename__ = 'score_distribution'
    
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, nullable=False, index=True)
    exam_type = db.Column(db.String(20), nullable=False, index=True)
    percentile = db.Column(db.Float, nullable=False)
    total_score = db.Column(db.Integer, nullable=False)
    subject_scores = db.Column(db.Text)
    
    __table_args__ = (
        db.Index('idx_year_exam_percentile', 'year', 'exam_type', 'percentile'),
    )
    
    def get_subject_scores(self):
        """取得各科級分"""
        return json.loads(self.subject_scores) if self.subject_scores else {}
    
    def __repr__(self):
        return f'<ScoreDistribution {self.year} {self.exam_type} P{self.percentile}>'


class Prediction(db.Model):
    """預測記錄模型"""
    __tablename__ = 'predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    predicted_schools = db.Column(db.Text, nullable=False)
    prediction_method = db.Column(db.String(50), default='score_mapping')
    prediction_params = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_predicted_schools(self):
        """取得預測校系"""
        return json.loads(self.predicted_schools) if self.predicted_schools else {}
    
    def set_predicted_schools(self, schools_dict):
        """設定預測校系"""
        self.predicted_schools = json.dumps(schools_dict, ensure_ascii=False)
    
    def __repr__(self):
        return f'<Prediction {self.id} for User {self.user_id}>'

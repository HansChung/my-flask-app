# -*- coding: utf-8 -*-
"""
成績相關模型
"""
from datetime import datetime
from app import db
from app.models.school import ExamType


class HistoricalScore(db.Model):
    """歷年錄取分數"""
    __tablename__ = 'historical_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    year = db.Column(db.Integer, nullable=False, index=True)  # 學年度
    exam_type = db.Column(db.Enum(ExamType), nullable=False)
    admission_type = db.Column(db.String(50))  # 入學管道
    
    # 錄取分數
    min_score = db.Column(db.Float)  # 最低錄取分數
    avg_score = db.Column(db.Float)  # 平均錄取分數
    max_score = db.Column(db.Float)  # 最高錄取分數
    
    # 學測各科級分（15級分制）
    chinese_min = db.Column(db.Integer)      # 國文
    english_min = db.Column(db.Integer)      # 英文
    math_a_min = db.Column(db.Integer)       # 數學A
    math_b_min = db.Column(db.Integer)       # 數學B
    science_min = db.Column(db.Integer)      # 自然
    social_min = db.Column(db.Integer)       # 社會
    
    # 統測各科分數
    chinese_tve = db.Column(db.Float)        # 國文
    english_tve = db.Column(db.Float)        # 英文
    math_tve = db.Column(db.Float)           # 數學
    professional1 = db.Column(db.Float)      # 專業科目一
    professional2 = db.Column(db.Float)      # 專業科目二
    
    # 會考各科等級（A++, A+, A, B++, B+, B, C）
    cap_chinese = db.Column(db.String(5))
    cap_english = db.Column(db.String(5))
    cap_math = db.Column(db.String(5))
    cap_science = db.Column(db.String(5))
    cap_social = db.Column(db.String(5))
    cap_composition = db.Column(db.Integer)  # 作文級分
    
    # 統計資訊
    applicants = db.Column(db.Integer)       # 報名人數
    admitted = db.Column(db.Integer)         # 錄取人數
    competition_rate = db.Column(db.Float)   # 競爭率
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<HistoricalScore {self.year} - {self.department_id}>'


class StudentScore(db.Model):
    """學生成績"""
    __tablename__ = 'student_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exam_type = db.Column(db.Enum(ExamType), nullable=False)
    exam_name = db.Column(db.String(100))  # 考試名稱（如：第一次模擬考）
    exam_date = db.Column(db.Date)
    
    # 學測成績（15級分制）
    chinese = db.Column(db.Integer)          # 國文
    english = db.Column(db.Integer)          # 英文
    math_a = db.Column(db.Integer)           # 數學A
    math_b = db.Column(db.Integer)           # 數學B
    science = db.Column(db.Integer)          # 自然
    social = db.Column(db.Integer)           # 社會
    
    # 統測成績
    chinese_tve = db.Column(db.Float)        # 國文
    english_tve = db.Column(db.Float)        # 英文
    math_tve = db.Column(db.Float)           # 數學
    professional1 = db.Column(db.Float)      # 專業科目一
    professional2 = db.Column(db.Float)      # 專業科目二
    tve_category = db.Column(db.String(50))  # 統測群類別
    
    # 會考成績
    cap_chinese = db.Column(db.String(5))
    cap_english = db.Column(db.String(5))
    cap_math = db.Column(db.String(5))
    cap_science = db.Column(db.String(5))
    cap_social = db.Column(db.String(5))
    cap_composition = db.Column(db.Integer)  # 作文級分
    
    # 總分/百分比
    total_score = db.Column(db.Float)
    percentile = db.Column(db.Float)         # 百分比排名
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calculate_gsat_total(self):
        """計算學測總級分"""
        scores = [self.chinese, self.english, self.math_a or self.math_b, 
                  self.science, self.social]
        valid_scores = [s for s in scores if s is not None]
        return sum(valid_scores) if valid_scores else None
    
    def calculate_tve_total(self):
        """計算統測總分"""
        scores = [self.chinese_tve, self.english_tve, self.math_tve,
                  self.professional1, self.professional2]
        if all(s is not None for s in scores):
            # 統測加權計算：國英數各1倍，專業科目各2倍
            return (self.chinese_tve + self.english_tve + self.math_tve + 
                    self.professional1 * 2 + self.professional2 * 2)
        return None
    
    def __repr__(self):
        return f'<StudentScore {self.student_id} - {self.exam_name}>'


# -*- coding: utf-8 -*-
"""
學校與科系模型
"""
from datetime import datetime
from enum import Enum
from app import db


class ExamType(Enum):
    """考試類型"""
    GSAT = 'gsat'  # 學測
    AST = 'ast'    # 分科測驗
    TVE = 'tve'    # 統測
    CAP = 'cap'    # 會考


class SchoolType(Enum):
    """學校類型"""
    UNIVERSITY = 'university'       # 一般大學
    TECH_UNIVERSITY = 'tech_univ'   # 科技大學
    TECH_COLLEGE = 'tech_college'   # 技術學院
    JUNIOR_COLLEGE = 'junior'       # 專科
    HIGH_SCHOOL = 'high_school'     # 高中
    VOCATIONAL = 'vocational'       # 高職


class School(db.Model):
    """學校模型"""
    __tablename__ = 'schools'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)  # 學校代碼
    name = db.Column(db.String(100), nullable=False, index=True)
    short_name = db.Column(db.String(20))  # 簡稱
    school_type = db.Column(db.Enum(SchoolType), nullable=False)
    is_public = db.Column(db.Boolean, default=True)  # 公立/私立
    city = db.Column(db.String(20))  # 所在城市
    address = db.Column(db.String(200))
    website = db.Column(db.String(200))
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 關聯
    departments = db.relationship('Department', backref='school', lazy='dynamic')
    
    def __repr__(self):
        return f'<School {self.name}>'


class Department(db.Model):
    """科系模型"""
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), nullable=False, index=True)  # 科系代碼
    name = db.Column(db.String(100), nullable=False, index=True)
    school_id = db.Column(db.Integer, db.ForeignKey('schools.id'), nullable=False)
    
    # 招生資訊
    exam_type = db.Column(db.Enum(ExamType), nullable=False)  # 適用考試類型
    admission_type = db.Column(db.String(50))  # 入學管道（個人申請、分發入學等）
    quota = db.Column(db.Integer)  # 招生名額
    
    # 篩選條件
    required_subjects = db.Column(db.JSON)  # 必考科目
    weighted_subjects = db.Column(db.JSON)  # 加權科目
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 關聯
    historical_scores = db.relationship('HistoricalScore', backref='department', lazy='dynamic')
    
    def __repr__(self):
        return f'<Department {self.school.name} - {self.name}>'


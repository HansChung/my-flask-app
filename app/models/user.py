# -*- coding: utf-8 -*-
"""
使用者相關模型
"""
from datetime import datetime
from enum import Enum
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


class UserRole(Enum):
    """使用者角色"""
    STUDENT = 'student'
    TEACHER = 'teacher'
    ADMIN = 'admin'


# 學生-班級關聯表
student_class = db.Table('student_class',
    db.Column('student_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('class_id', db.Integer, db.ForeignKey('classes.id'), primary_key=True)
)


class User(UserMixin, db.Model):
    """使用者模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(64), nullable=False)
    role = db.Column(db.Enum(UserRole), default=UserRole.STUDENT, nullable=False)
    
    # 學生專用欄位
    student_id = db.Column(db.String(20))  # 學號
    grade = db.Column(db.Integer)  # 年級
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # 關聯
    classes = db.relationship('Class', secondary=student_class, 
                              backref=db.backref('students', lazy='dynamic'))
    managed_classes = db.relationship('Class', backref='teacher', 
                                      lazy='dynamic', foreign_keys='Class.teacher_id')
    scores = db.relationship('StudentScore', backref='student', lazy='dynamic')
    predictions = db.relationship('Prediction', backref='student', lazy='dynamic')
    
    def set_password(self, password):
        """設定密碼"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """驗證密碼"""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """是否為管理員"""
        return self.role == UserRole.ADMIN
    
    def is_teacher(self):
        """是否為老師"""
        return self.role == UserRole.TEACHER or self.role == UserRole.ADMIN
    
    def is_student(self):
        """是否為學生"""
        return self.role == UserRole.STUDENT
    
    def __repr__(self):
        return f'<User {self.username}>'


class Class(db.Model):
    """班級模型"""
    __tablename__ = 'classes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    grade = db.Column(db.Integer, nullable=False)  # 年級
    school_year = db.Column(db.Integer, nullable=False)  # 學年度
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # 時間戳記
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Class {self.name}>'


@login_manager.user_loader
def load_user(user_id):
    """載入使用者"""
    return User.query.get(int(user_id))


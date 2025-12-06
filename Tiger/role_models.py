"""
角色系統資料模型
"""
from models import db
from datetime import datetime
from flask_login import UserMixin

class Role(db.Model):
    """角色表"""
    __tablename__ = 'roles'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)  # 'student', 'teacher', 'parent', 'admin'
    display_name = db.Column(db.String(50), nullable=False)  # '學生', '老師', '家長', '管理者'
    permissions = db.Column(db.Text)  # JSON 格式的權限列表
    
    def __repr__(self):
        return f'<Role {self.display_name}>'

class UserRole(db.Model):
    """使用者角色關聯表"""
    __tablename__ = 'user_roles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    user = db.relationship('User', backref='user_roles')
    role = db.relationship('Role', backref='user_roles')

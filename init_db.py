#!/usr/bin/env python3
"""
資料庫初始化腳本
用於建立資料庫表和匯入範例資料
"""

from app import app, db
from models import User, Exam, AdmissionData, ScoreDistribution, Prediction

def init_database():
    """初始化資料庫"""
    with app.app_context():
        # 建立所有資料表
        db.create_all()
        print("✓ 資料庫表已建立")
        
        # 檢查是否有管理員帳號
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', email='admin@example.com', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("✓ 預設管理員帳號已建立（username: admin, password: admin123）")
        else:
            print("ℹ 管理員帳號已存在")
        
        print("\n資料庫初始化完成！")

if __name__ == '__main__':
    init_database()

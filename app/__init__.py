# -*- coding: utf-8 -*-
"""
Flask Application Factory
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()


def create_app(config_name='default'):
    """建立 Flask 應用程式"""
    app = Flask(__name__)
    
    # 載入設定
    from app.config import config
    app.config.from_object(config[config_name])
    
    # 初始化擴展
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    
    # 設定登入
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '請先登入'
    login_manager.login_message_category = 'warning'
    
    # 註冊藍圖
    from app.routes.auth import auth_bp
    from app.routes.student import student_bp
    from app.routes.teacher import teacher_bp
    from app.routes.admin import admin_bp
    from app.routes.main import main_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    # 建立資料庫表格
    with app.app_context():
        db.create_all()
    
    return app


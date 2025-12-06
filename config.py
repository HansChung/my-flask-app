import os
from datetime import timedelta

class Config:
    """應用程式配置"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///admission_prediction.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 會話設定
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    # 檔案上傳設定
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    UPLOAD_FOLDER = 'uploads'

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

# -*- coding: utf-8 -*-
"""
應用程式設定
"""
import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """基礎設定"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # 資料庫設定
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(os.path.dirname(basedir), 'instance', 'exam_prediction.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session 設定
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # Ollama LLM 設定
    OLLAMA_BASE_URL = os.environ.get('OLLAMA_BASE_URL') or 'http://163.13.42.189:11434'
    OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL') or 'gpt-oss:20b'
    
    # 上傳檔案設定
    UPLOAD_FOLDER = os.path.join(os.path.dirname(basedir), 'data', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # ML 模型路徑
    ML_MODEL_PATH = os.path.join(os.path.dirname(basedir), 'data', 'models')
    
    # 爬蟲資料路徑
    SCRAPER_DATA_PATH = os.path.join(os.path.dirname(basedir), 'data', 'scraped')


class DevelopmentConfig(Config):
    """開發環境設定"""
    DEBUG = True


class ProductionConfig(Config):
    """生產環境設定"""
    DEBUG = False
    

class TestingConfig(Config):
    """測試環境設定"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


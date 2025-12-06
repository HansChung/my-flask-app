from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config
import os

# 初始化擴展（必須在 create_app 外定義，以便其他模組導入）
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '請先登入以使用此功能'

def create_app(config_name=None):
    """應用程式工廠函數"""
    app = Flask(__name__)
    
    # 載入配置
    config_name = config_name or os.getenv('FLASK_ENV', 'development')
    app.config.from_object(config[config_name])
    
    # 初始化擴展
    db.init_app(app)
    login_manager.init_app(app)
    
    # 設定 user_loader（必須在 db.init_app 之後，因為需要導入 models）
    @login_manager.user_loader
    def load_user(user_id):
        """載入使用者"""
        from models import User
        return User.query.get(int(user_id))
    
    # 註冊藍圖
    from routes.auth import auth_bp
    from routes.main import main_bp
    from routes.exam import exam_bp
    from routes.prediction import prediction_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(exam_bp, url_prefix='/exam')
    app.register_blueprint(prediction_bp, url_prefix='/prediction')
    
    # 建立資料庫表（必須在導入 models 之後）
    with app.app_context():
        from models import User, Exam, AdmissionData, ScoreDistribution, Prediction
        db.create_all()
    
    return app

# 建立應用程式實例
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

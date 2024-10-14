from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///your_database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# 導入模型
from models import User  # 確保這行在 db 和 migrate 初始化之後

# ... 其他路由和代碼 ...

def update_users():
    with app.app_context():
        users = User.query.all()
        for user in users:
            if not user.email:
                user.email = f"{user.username}@example.com"  # 或其他默認值
        db.session.commit()

if __name__ == "__main__":
    update_users()
    print("用戶更新完成")

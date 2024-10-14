from app import app, db
from flask_migrate import Migrate, upgrade, init, migrate

migrate = Migrate(app, db)

with app.app_context():
    db.create_all()
    print("資料表創建成功！")

print("資料庫初始化完成！")
from flask import Blueprint, render_template
from flask_login import login_required, current_user

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """首頁"""
    return render_template('index.html')

@main_bp.route('/dashboard')
@login_required
def dashboard():
    """使用者儀表板"""
    from models import Exam, Prediction
    
    # 取得使用者最近的模擬考記錄
    recent_exams = Exam.query.filter_by(user_id=current_user.id)\
        .order_by(Exam.exam_date.desc())\
        .limit(5).all()
    
    # 取得最近的預測記錄
    recent_predictions = Prediction.query.filter_by(user_id=current_user.id)\
        .order_by(Prediction.created_at.desc())\
        .limit(5).all()
    
    return render_template('dashboard.html', 
                         recent_exams=recent_exams,
                         recent_predictions=recent_predictions)

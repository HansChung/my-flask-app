from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app import db
from models import Exam, AdmissionData, Prediction, ScoreDistribution
from datetime import datetime
import json

prediction_bp = Blueprint('prediction', __name__)

def calculate_total_score(scores, exam_type):
    """計算總級分"""
    if exam_type == '學測':
        # 學測：國、英、數A或數B、自然、社會（選最高分）
        math_score = max(scores.get('math_a', 0), scores.get('math_b', 0))
        return scores.get('chinese', 0) + scores.get('english', 0) + \
               math_score + scores.get('natural', 0) + scores.get('social', 0)
    else:  # 統測
        return scores.get('chinese', 0) + scores.get('english', 0) + \
               scores.get('math', 0) + scores.get('professional_1', 0) + \
               scores.get('professional_2', 0)


def predict_schools(exam, method='score_mapping'):
    """
    預測校系
    
    Args:
        exam: Exam 物件
        method: 預測方法 ('score_mapping' 或 'percentile')
    
    Returns:
        dict: {
            'safe': [...],      # 安全校系（錄取機率 > 80%）
            'try': [...],       # 可嘗試校系（40-80%）
            'difficult': [...], # 困難校系（20-40%）
            'dream': [...]      # 夢幻校系（< 20%）
        }
    """
    scores = exam.get_scores()
    total_score = calculate_total_score(scores, exam.exam_type)
    
    # 查詢去年相同考試類型的錄取資料
    last_year = datetime.now().year - 1
    admission_records = AdmissionData.query.filter_by(
        year=last_year,
        exam_type=exam.exam_type
    ).all()
    
    safe_schools = []
    try_schools = []
    difficult_schools = []
    dream_schools = []
    
    for record in admission_records:
        if not record.min_score:
            continue
        
        score_diff = total_score - record.min_score
        
        # 計算錄取機率（簡化版）
        if score_diff >= 3:
            probability = 0.9  # 安全
            safe_schools.append({
                'school': record.school_name,
                'department': record.department_name,
                'min_score': record.min_score,
                'avg_score': record.avg_score,
                'score_diff': score_diff,
                'probability': probability,
                'admission_method': record.admission_method
            })
        elif score_diff >= 1:
            probability = 0.6  # 可嘗試
            try_schools.append({
                'school': record.school_name,
                'department': record.department_name,
                'min_score': record.min_score,
                'avg_score': record.avg_score,
                'score_diff': score_diff,
                'probability': probability,
                'admission_method': record.admission_method
            })
        elif score_diff >= -2:
            probability = 0.3  # 困難
            difficult_schools.append({
                'school': record.school_name,
                'department': record.department_name,
                'min_score': record.min_score,
                'avg_score': record.avg_score,
                'score_diff': score_diff,
                'probability': probability,
                'admission_method': record.admission_method
            })
        else:
            probability = 0.1  # 夢幻
            dream_schools.append({
                'school': record.school_name,
                'department': record.department_name,
                'min_score': record.min_score,
                'avg_score': record.avg_score,
                'score_diff': score_diff,
                'probability': probability,
                'admission_method': record.admission_method
            })
    
    # 依分數差異排序
    safe_schools.sort(key=lambda x: x['score_diff'], reverse=True)
    try_schools.sort(key=lambda x: x['score_diff'], reverse=True)
    difficult_schools.sort(key=lambda x: x['score_diff'], reverse=True)
    dream_schools.sort(key=lambda x: x['score_diff'], reverse=True)
    
    return {
        'safe': safe_schools[:20],  # 限制數量
        'try': try_schools[:20],
        'difficult': difficult_schools[:20],
        'dream': dream_schools[:10]
    }


@prediction_bp.route('/predict/<int:exam_id>')
@login_required
def predict(exam_id):
    """進行落點預測"""
    exam = Exam.query.get_or_404(exam_id)
    
    # 檢查權限
    if exam.user_id != current_user.id:
        flash('無權限存取此記錄', 'error')
        return redirect(url_for('exam.list'))
    
    # 執行預測
    prediction_result = predict_schools(exam)
    
    # 儲存預測記錄
    prediction = Prediction(
        user_id=current_user.id,
        exam_id=exam.id,
        prediction_method='score_mapping'
    )
    prediction.set_predicted_schools(prediction_result)
    
    try:
        db.session.add(prediction)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash('預測記錄儲存失敗', 'warning')
    
    return render_template('prediction/result.html', 
                         exam=exam,
                         prediction=prediction_result)


@prediction_bp.route('/history')
@login_required
def history():
    """預測歷史記錄"""
    predictions = Prediction.query.filter_by(user_id=current_user.id)\
        .order_by(Prediction.created_at.desc()).all()
    return render_template('prediction/history.html', predictions=predictions)


@prediction_bp.route('/result/<int:prediction_id>')
@login_required
def result_detail(prediction_id):
    """預測結果詳情"""
    prediction = Prediction.query.get_or_404(prediction_id)
    
    # 檢查權限
    if prediction.user_id != current_user.id:
        flash('無權限存取此記錄', 'error')
        return redirect(url_for('prediction.history'))
    
    exam = Exam.query.get(prediction.exam_id)
    prediction_result = prediction.get_predicted_schools()
    
    return render_template('prediction/result.html',
                         exam=exam,
                         prediction=prediction_result)

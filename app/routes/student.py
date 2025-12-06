# -*- coding: utf-8 -*-
"""
學生路由
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models.user import User
from app.models.school import ExamType, Department
from app.models.score import StudentScore
from app.models.prediction import Prediction, PredictionResult
from app.services.ml_engine import MLPredictionEngine
from app.services.llm_service import LLMService
from app.services.pdf_generator import PDFGenerator

student_bp = Blueprint('student', __name__)


def student_required(f):
    """學生權限裝飾器"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    """學生儀表板"""
    # 取得最近成績
    recent_scores = StudentScore.query.filter_by(
        student_id=current_user.id
    ).order_by(StudentScore.created_at.desc()).limit(5).all()
    
    # 取得最近預測
    recent_predictions = Prediction.query.filter_by(
        student_id=current_user.id
    ).order_by(Prediction.created_at.desc()).limit(5).all()
    
    return render_template('student/dashboard.html',
                          recent_scores=recent_scores,
                          recent_predictions=recent_predictions)


@student_bp.route('/scores')
@login_required
@student_required
def scores():
    """成績列表"""
    all_scores = StudentScore.query.filter_by(
        student_id=current_user.id
    ).order_by(StudentScore.exam_date.desc()).all()
    
    return render_template('student/scores.html', scores=all_scores)


@student_bp.route('/scores/add', methods=['GET', 'POST'])
@login_required
@student_required
def add_score():
    """新增成績"""
    if request.method == 'POST':
        exam_type = request.form.get('exam_type')
        exam_name = request.form.get('exam_name')
        exam_date = request.form.get('exam_date')
        
        score = StudentScore(
            student_id=current_user.id,
            exam_type=ExamType(exam_type),
            exam_name=exam_name,
            exam_date=datetime.strptime(exam_date, '%Y-%m-%d').date() if exam_date else None
        )
        
        # 根據考試類型設定成績
        if exam_type == 'gsat':
            score.chinese = int(request.form.get('chinese', 0)) or None
            score.english = int(request.form.get('english', 0)) or None
            score.math_a = int(request.form.get('math_a', 0)) or None
            score.math_b = int(request.form.get('math_b', 0)) or None
            score.science = int(request.form.get('science', 0)) or None
            score.social = int(request.form.get('social', 0)) or None
            score.total_score = score.calculate_gsat_total()
        elif exam_type == 'tve':
            score.chinese_tve = float(request.form.get('chinese_tve', 0)) or None
            score.english_tve = float(request.form.get('english_tve', 0)) or None
            score.math_tve = float(request.form.get('math_tve', 0)) or None
            score.professional1 = float(request.form.get('professional1', 0)) or None
            score.professional2 = float(request.form.get('professional2', 0)) or None
            score.tve_category = request.form.get('tve_category')
            score.total_score = score.calculate_tve_total()
        elif exam_type == 'cap':
            score.cap_chinese = request.form.get('cap_chinese')
            score.cap_english = request.form.get('cap_english')
            score.cap_math = request.form.get('cap_math')
            score.cap_science = request.form.get('cap_science')
            score.cap_social = request.form.get('cap_social')
            score.cap_composition = int(request.form.get('cap_composition', 0)) or None
        
        db.session.add(score)
        db.session.commit()
        
        flash('成績已新增', 'success')
        return redirect(url_for('student.scores'))
    
    return render_template('student/add_score.html')


@student_bp.route('/scores/<int:score_id>')
@login_required
@student_required
def view_score(score_id):
    """查看成績"""
    score = StudentScore.query.get_or_404(score_id)
    if score.student_id != current_user.id:
        flash('無權限查看此成績', 'danger')
        return redirect(url_for('student.scores'))
    
    return render_template('student/view_score.html', score=score)


@student_bp.route('/scores/<int:score_id>/delete', methods=['POST'])
@login_required
@student_required
def delete_score(score_id):
    """刪除成績"""
    score = StudentScore.query.get_or_404(score_id)
    if score.student_id != current_user.id:
        flash('無權限刪除此成績', 'danger')
        return redirect(url_for('student.scores'))
    
    db.session.delete(score)
    db.session.commit()
    
    flash('成績已刪除', 'success')
    return redirect(url_for('student.scores'))


@student_bp.route('/predict', methods=['GET', 'POST'])
@login_required
@student_required
def predict():
    """落點預測"""
    if request.method == 'POST':
        score_id = request.form.get('score_id')
        score = StudentScore.query.get_or_404(score_id)
        
        if score.student_id != current_user.id:
            flash('無權限使用此成績', 'danger')
            return redirect(url_for('student.predict'))
        
        # 執行預測
        ml_engine = MLPredictionEngine()
        prediction_results = ml_engine.predict(score)
        
        # 建立預測紀錄
        prediction = Prediction(
            student_id=current_user.id,
            score_id=score_id,
            exam_type=score.exam_type
        )
        db.session.add(prediction)
        db.session.flush()
        
        # 儲存預測結果
        for result in prediction_results:
            pred_result = PredictionResult(
                prediction_id=prediction.id,
                department_id=result['department_id'],
                probability=result['probability'],
                category=result['category'],
                rank=result['rank'],
                score_diff=result.get('score_diff')
            )
            db.session.add(pred_result)
        
        # 生成 AI 建議
        llm_service = LLMService()
        ai_suggestion = llm_service.generate_suggestion(score, prediction_results)
        prediction.ai_suggestion = ai_suggestion
        
        db.session.commit()
        
        flash('預測完成！', 'success')
        return redirect(url_for('student.view_prediction', prediction_id=prediction.id))
    
    # 取得學生成績列表
    scores = StudentScore.query.filter_by(
        student_id=current_user.id
    ).order_by(StudentScore.created_at.desc()).all()
    
    return render_template('student/predict.html', scores=scores)


@student_bp.route('/predictions')
@login_required
@student_required
def predictions():
    """預測紀錄列表"""
    all_predictions = Prediction.query.filter_by(
        student_id=current_user.id
    ).order_by(Prediction.created_at.desc()).all()
    
    return render_template('student/predictions.html', predictions=all_predictions)


@student_bp.route('/predictions/<int:prediction_id>')
@login_required
@student_required
def view_prediction(prediction_id):
    """查看預測結果"""
    prediction = Prediction.query.get_or_404(prediction_id)
    if prediction.student_id != current_user.id:
        flash('無權限查看此預測', 'danger')
        return redirect(url_for('student.predictions'))
    
    results = prediction.results.order_by(PredictionResult.rank).all()
    
    return render_template('student/view_prediction.html',
                          prediction=prediction,
                          results=results)


@student_bp.route('/predictions/<int:prediction_id>/pdf')
@login_required
@student_required
def export_pdf(prediction_id):
    """匯出 PDF 報告"""
    prediction = Prediction.query.get_or_404(prediction_id)
    if prediction.student_id != current_user.id:
        flash('無權限匯出此報告', 'danger')
        return redirect(url_for('student.predictions'))
    
    pdf_generator = PDFGenerator()
    pdf_content = pdf_generator.generate_report(current_user, prediction)
    
    from flask import Response
    return Response(
        pdf_content,
        mimetype='application/pdf',
        headers={
            'Content-Disposition': f'attachment; filename=prediction_report_{prediction_id}.pdf'
        }
    )


@student_bp.route('/api/regenerate-suggestion/<int:prediction_id>', methods=['POST'])
@login_required
@student_required
def regenerate_suggestion(prediction_id):
    """重新生成 AI 建議"""
    prediction = Prediction.query.get_or_404(prediction_id)
    if prediction.student_id != current_user.id:
        return jsonify({'error': '無權限'}), 403
    
    # 取得預測結果
    results = [{'department_id': r.department_id, 
                'probability': r.probability,
                'category': r.category.value} 
               for r in prediction.results]
    
    # 重新生成建議
    llm_service = LLMService()
    ai_suggestion = llm_service.generate_suggestion(prediction.score, results)
    prediction.ai_suggestion = ai_suggestion
    db.session.commit()
    
    return jsonify({'suggestion': ai_suggestion})


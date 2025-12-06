from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app import db
from models import Exam
from datetime import datetime

exam_bp = Blueprint('exam', __name__)

@exam_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """新增模擬考成績"""
    if request.method == 'POST':
        exam_type = request.form.get('exam_type')
        exam_name = request.form.get('exam_name', '').strip()
        exam_date_str = request.form.get('exam_date')
        
        # 驗證
        if not exam_type or exam_type not in ['學測', '統測']:
            flash('請選擇考試類型', 'error')
            return render_template('exam/add.html')
        
        if not exam_date_str:
            flash('請選擇考試日期', 'error')
            return render_template('exam/add.html')
        
        try:
            exam_date = datetime.strptime(exam_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('日期格式錯誤', 'error')
            return render_template('exam/add.html')
        
        # 取得成績
        scores = {}
        if exam_type == '學測':
            scores = {
                'chinese': int(request.form.get('chinese', 0) or 0),
                'english': int(request.form.get('english', 0) or 0),
                'math_a': int(request.form.get('math_a', 0) or 0),
                'math_b': int(request.form.get('math_b', 0) or 0),
                'natural': int(request.form.get('natural', 0) or 0),
                'social': int(request.form.get('social', 0) or 0),
            }
        else:  # 統測
            scores = {
                'chinese': int(request.form.get('chinese', 0) or 0),
                'english': int(request.form.get('english', 0) or 0),
                'math': int(request.form.get('math', 0) or 0),
                'professional_1': int(request.form.get('professional_1', 0) or 0),
                'professional_2': int(request.form.get('professional_2', 0) or 0),
            }
        
        # 建立考試記錄
        exam = Exam(
            user_id=current_user.id,
            exam_type=exam_type,
            exam_name=exam_name,
            exam_date=exam_date
        )
        exam.set_scores(scores)
        
        try:
            db.session.add(exam)
            db.session.commit()
            flash('模擬考成績已成功記錄', 'success')
            return redirect(url_for('exam.list'))
        except Exception as e:
            db.session.rollback()
            flash('記錄失敗，請稍後再試', 'error')
    
    return render_template('exam/add.html')


@exam_bp.route('/list')
@login_required
def list():
    """模擬考成績列表"""
    exams = Exam.query.filter_by(user_id=current_user.id)\
        .order_by(Exam.exam_date.desc()).all()
    return render_template('exam/list.html', exams=exams)


@exam_bp.route('/<int:exam_id>')
@login_required
def detail(exam_id):
    """模擬考成績詳情"""
    exam = Exam.query.get_or_404(exam_id)
    
    # 檢查權限
    if exam.user_id != current_user.id:
        flash('無權限存取此記錄', 'error')
        return redirect(url_for('exam.list'))
    
    return render_template('exam/detail.html', exam=exam)


@exam_bp.route('/<int:exam_id>/delete', methods=['POST'])
@login_required
def delete(exam_id):
    """刪除模擬考記錄"""
    exam = Exam.query.get_or_404(exam_id)
    
    # 檢查權限
    if exam.user_id != current_user.id:
        flash('無權限刪除此記錄', 'error')
        return redirect(url_for('exam.list'))
    
    try:
        db.session.delete(exam)
        db.session.commit()
        flash('記錄已刪除', 'success')
    except Exception as e:
        db.session.rollback()
        flash('刪除失敗', 'error')
    
    return redirect(url_for('exam.list'))

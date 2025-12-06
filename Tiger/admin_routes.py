"""
管理介面路由
提供資料管理功能
"""
from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db
from models.prediction_models import (
    ExamYear, Department, AdmissionScore, 
    ScoreConversion, MockExamScore, StudentPrediction
)
from werkzeug.utils import secure_filename
import csv
import io
import os

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def check_admin():
    """檢查是否為管理員（簡化版，實際應該有管理員角色）"""
    # 這裡可以加入管理員檢查邏輯
    # 目前先允許所有登入使用者
    return current_user.is_authenticated


@admin_bp.route('/')
@login_required
def admin_dashboard():
    """管理介面主頁"""
    if not check_admin():
        flash('您沒有權限訪問管理介面', 'error')
        return redirect(url_for('dashboard'))
    
    # 統計資料
    stats = {
        'total_departments': Department.query.count(),
        'total_exam_years': ExamYear.query.count(),
        'total_admission_scores': AdmissionScore.query.count(),
        'total_mock_exams': MockExamScore.query.count(),
        'total_predictions': StudentPrediction.query.count(),
    }
    
    return render_template('admin/dashboard.html', stats=stats)


@admin_bp.route('/departments')
@login_required
def manage_departments():
    """系所資料管理"""
    if not check_admin():
        flash('您沒有權限訪問管理介面', 'error')
        return redirect(url_for('dashboard'))
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    exam_type = request.args.get('exam_type', '')
    location = request.args.get('location', '')
    
    query = Department.query
    
    if exam_type:
        query = query.filter_by(exam_type=exam_type)
    if location:
        query = query.filter_by(location=location)
    
    departments = query.order_by(Department.university_name, Department.department_name).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/departments.html', 
                         departments=departments,
                         exam_type=exam_type,
                         location=location)


@admin_bp.route('/departments/add', methods=['GET', 'POST'])
@login_required
def add_department():
    """新增系所"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    if request.method == 'POST':
        data = request.json
        try:
            department = Department(
                university_name=data['university_name'],
                department_name=data['department_name'],
                exam_type=data['exam_type'],
                group_type=data.get('group_type', ''),
                location=data.get('location', ''),
                is_active=data.get('is_active', True)
            )
            db.session.add(department)
            db.session.commit()
            return jsonify({'success': True, 'id': department.id}), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 400
    
    return render_template('admin/department_form.html')


@admin_bp.route('/departments/<int:dept_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_department(dept_id):
    """編輯系所"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    department = Department.query.get_or_404(dept_id)
    
    if request.method == 'POST':
        data = request.json
        try:
            department.university_name = data['university_name']
            department.department_name = data['department_name']
            department.exam_type = data['exam_type']
            department.group_type = data.get('group_type', '')
            department.location = data.get('location', '')
            department.is_active = data.get('is_active', True)
            db.session.commit()
            return jsonify({'success': True}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 400
    
    return jsonify({
        'id': department.id,
        'university_name': department.university_name,
        'department_name': department.department_name,
        'exam_type': department.exam_type,
        'group_type': department.group_type,
        'location': department.location,
        'is_active': department.is_active
    })


@admin_bp.route('/departments/<int:dept_id>/delete', methods=['POST'])
@login_required
def delete_department(dept_id):
    """刪除系所"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    department = Department.query.get_or_404(dept_id)
    
    try:
        db.session.delete(department)
        db.session.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@admin_bp.route('/scores')
@login_required
def manage_scores():
    """錄取分數管理"""
    if not check_admin():
        flash('您沒有權限訪問管理介面', 'error')
        return redirect(url_for('dashboard'))
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    department_id = request.args.get('department_id', type=int)
    exam_year_id = request.args.get('exam_year_id', type=int)
    
    query = AdmissionScore.query
    
    if department_id:
        query = query.filter_by(department_id=department_id)
    if exam_year_id:
        query = query.filter_by(exam_year_id=exam_year_id)
    
    scores = query.join(Department).join(ExamYear).order_by(
        ExamYear.year.desc(), Department.university_name
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    departments = Department.query.filter_by(is_active=True).all()
    exam_years = ExamYear.query.order_by(ExamYear.year.desc()).all()
    
    return render_template('admin/scores.html',
                         scores=scores,
                         departments=departments,
                         exam_years=exam_years,
                         department_id=department_id,
                         exam_year_id=exam_year_id)


@admin_bp.route('/scores/add', methods=['POST'])
@login_required
def add_score():
    """新增錄取分數"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    data = request.json
    try:
        score = AdmissionScore(
            department_id=data['department_id'],
            exam_year_id=data['exam_year_id'],
            min_score=float(data.get('min_score', 0)),
            max_score=float(data.get('max_score', 0)),
            avg_score=float(data.get('avg_score', 0)),
            percentile_25=float(data.get('percentile_25', 0)),
            percentile_50=float(data.get('percentile_50', 0)),
            percentile_75=float(data.get('percentile_75', 0)),
            admission_count=int(data.get('admission_count', 0))
        )
        db.session.add(score)
        db.session.commit()
        return jsonify({'success': True, 'id': score.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@admin_bp.route('/scores/<int:score_id>/edit', methods=['POST'])
@login_required
def edit_score(score_id):
    """編輯錄取分數"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    score = AdmissionScore.query.get_or_404(score_id)
    data = request.json
    
    try:
        score.min_score = float(data.get('min_score', 0))
        score.max_score = float(data.get('max_score', 0))
        score.avg_score = float(data.get('avg_score', 0))
        score.percentile_25 = float(data.get('percentile_25', 0))
        score.percentile_50 = float(data.get('percentile_50', 0))
        score.percentile_75 = float(data.get('percentile_75', 0))
        score.admission_count = int(data.get('admission_count', 0))
        db.session.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@admin_bp.route('/scores/<int:score_id>/delete', methods=['POST'])
@login_required
def delete_score(score_id):
    """刪除錄取分數"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    score = AdmissionScore.query.get_or_404(score_id)
    
    try:
        db.session.delete(score)
        db.session.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@admin_bp.route('/exam_years')
@login_required
def manage_exam_years():
    """考試年度管理"""
    if not check_admin():
        flash('您沒有權限訪問管理介面', 'error')
        return redirect(url_for('dashboard'))
    
    exam_years = ExamYear.query.order_by(ExamYear.year.desc()).all()
    return render_template('admin/exam_years.html', exam_years=exam_years)


@admin_bp.route('/exam_years/add', methods=['POST'])
@login_required
def add_exam_year():
    """新增考試年度"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    data = request.json
    try:
        exam_year = ExamYear(
            exam_type=data['exam_type'],
            year=int(data['year']),
            total_students=int(data.get('total_students', 0))
        )
        db.session.add(exam_year)
        db.session.commit()
        return jsonify({'success': True, 'id': exam_year.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@admin_bp.route('/import', methods=['GET', 'POST'])
@login_required
def import_data():
    """資料匯入介面"""
    if not check_admin():
        flash('您沒有權限訪問管理介面', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        import_type = request.form.get('import_type')
        csv_file = request.files.get('csv_file')
        
        if not csv_file:
            flash('請選擇 CSV 檔案', 'error')
            return redirect(url_for('admin.import_data'))
        
        try:
            # 讀取 CSV
            stream = io.StringIO(csv_file.stream.read().decode('utf-8'))
            reader = csv.DictReader(stream)
            
            imported_count = 0
            error_count = 0
            
            if import_type == 'departments':
                for row in reader:
                    try:
                        existing = Department.query.filter_by(
                            university_name=row['university_name'],
                            department_name=row['department_name'],
                            exam_type=row['exam_type']
                        ).first()
                        
                        if existing:
                            continue
                        
                        dept = Department(
                            university_name=row['university_name'],
                            department_name=row['department_name'],
                            exam_type=row['exam_type'],
                            group_type=row.get('group_type', ''),
                            location=row.get('location', ''),
                            is_active=True
                        )
                        db.session.add(dept)
                        imported_count += 1
                    except Exception as e:
                        error_count += 1
                        continue
                
            elif import_type == 'scores':
                for row in reader:
                    try:
                        dept = Department.query.filter_by(
                            university_name=row['university_name'],
                            department_name=row['department_name'],
                            exam_type=row['exam_type']
                        ).first()
                        
                        if not dept:
                            error_count += 1
                            continue
                        
                        year = int(row['year'])
                        exam_year = ExamYear.query.filter_by(
                            exam_type=row['exam_type'],
                            year=year
                        ).first()
                        
                        if not exam_year:
                            exam_year = ExamYear(
                                exam_type=row['exam_type'],
                                year=year,
                                total_students=0
                            )
                            db.session.add(exam_year)
                            db.session.flush()
                        
                        existing = AdmissionScore.query.filter_by(
                            department_id=dept.id,
                            exam_year_id=exam_year.id
                        ).first()
                        
                        if existing:
                            existing.min_score = float(row.get('min_score', 0))
                            existing.max_score = float(row.get('max_score', 0))
                            existing.avg_score = float(row.get('avg_score', 0))
                            existing.percentile_25 = float(row.get('percentile_25', 0))
                            existing.percentile_50 = float(row.get('percentile_50', 0))
                            existing.percentile_75 = float(row.get('percentile_75', 0))
                            existing.admission_count = int(row.get('admission_count', 0))
                        else:
                            score = AdmissionScore(
                                department_id=dept.id,
                                exam_year_id=exam_year.id,
                                min_score=float(row.get('min_score', 0)),
                                max_score=float(row.get('max_score', 0)),
                                avg_score=float(row.get('avg_score', 0)),
                                percentile_25=float(row.get('percentile_25', 0)),
                                percentile_50=float(row.get('percentile_50', 0)),
                                percentile_75=float(row.get('percentile_75', 0)),
                                admission_count=int(row.get('admission_count', 0))
                            )
                            db.session.add(score)
                        
                        imported_count += 1
                    except Exception as e:
                        error_count += 1
                        continue
            
            db.session.commit()
            flash(f'匯入成功：{imported_count} 筆，錯誤：{error_count} 筆', 'success')
            
        except Exception as e:
            db.session.rollback()
            flash(f'匯入失敗：{str(e)}', 'error')
        
        return redirect(url_for('admin.import_data'))
    
    return render_template('admin/import.html')


@admin_bp.route('/user_management')
@login_required
def user_management():
    """使用者管理頁面"""
    if not check_admin():
        flash('您沒有權限訪問管理介面', 'error')
        return redirect(url_for('dashboard'))
    
    return render_template('admin/user_management.html')


@admin_bp.route('/api/users', methods=['GET'])
@login_required
def get_users():
    """取得使用者列表"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        search = request.args.get('search', '')
        role = request.args.get('role', '')
        
        query = User.query
        
        if search:
            query = query.filter(
                (User.username.contains(search)) |
                (User.real_name.contains(search)) |
                (User.email.contains(search)) |
                (User.student_id.contains(search))
            )
        
        if role:
            query = query.filter_by(role=role)
        
        users = query.paginate(page=page, per_page=per_page, error_out=False)
        
        results = []
        for user in users.items:
            results.append({
                'id': user.id,
                'username': user.username,
                'real_name': user.real_name,
                'email': user.email,
                'role': user.role,
                'student_id': user.student_id,
                'parent_of_student_id': user.parent_of_student_id
            })
        
        return jsonify({
            'success': True,
            'users': results,
            'total': users.total,
            'page': page,
            'pages': users.pages
        }), 200
        
    except Exception as e:
        logger.error(f"取得使用者列表失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/stats')
@login_required
def get_stats():
    """取得統計資料 API"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    stats = {
        'total_departments': Department.query.count(),
        'total_exam_years': ExamYear.query.count(),
        'total_admission_scores': AdmissionScore.query.count(),
        'total_mock_exams': MockExamScore.query.count(),
        'total_predictions': StudentPrediction.query.count(),
        'departments_by_type': {},
        'departments_by_location': {}
    }
    
    # 按考試類型統計
    for exam_type in ['學測', '統測']:
        stats['departments_by_type'][exam_type] = Department.query.filter_by(
            exam_type=exam_type, is_active=True
        ).count()
    
    # 按地區統計
    locations = db.session.query(Department.location).distinct().all()
    for loc in locations:
        if loc[0]:
            stats['departments_by_location'][loc[0]] = Department.query.filter_by(
                location=loc[0], is_active=True
            ).count()
    
    return jsonify(stats)

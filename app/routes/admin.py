# -*- coding: utf-8 -*-
"""
管理員路由
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import pandas as pd
from app import db
from app.models.user import User, Class, UserRole
from app.models.school import School, Department, SchoolType, ExamType
from app.models.score import HistoricalScore
from app.services.scraper import ScraperService

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """管理員權限裝飾器"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('需要管理員權限', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """管理員儀表板"""
    stats = {
        'total_users': User.query.count(),
        'total_students': User.query.filter_by(role=UserRole.STUDENT).count(),
        'total_teachers': User.query.filter_by(role=UserRole.TEACHER).count(),
        'total_classes': Class.query.count(),
        'total_schools': School.query.count(),
        'total_departments': Department.query.count(),
        'total_historical_scores': HistoricalScore.query.count()
    }
    
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html', 
                          stats=stats,
                          recent_users=recent_users)


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """使用者管理"""
    page = request.args.get('page', 1, type=int)
    role = request.args.get('role')
    search = request.args.get('search', '')
    
    query = User.query
    if role:
        query = query.filter_by(role=UserRole(role))
    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) | 
            (User.username.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%'))
        )
    
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/users.html', users=users, search=search)


@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    """編輯使用者"""
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.name = request.form.get('name', user.name)
        user.email = request.form.get('email', user.email)
        user.role = UserRole(request.form.get('role', user.role.value))
        
        if user.role == UserRole.STUDENT:
            user.student_id = request.form.get('student_id')
            user.grade = int(request.form.get('grade')) if request.form.get('grade') else None
        
        db.session.commit()
        flash('使用者已更新', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/edit_user.html', user=user)


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """刪除使用者"""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能刪除自己', 'danger')
        return redirect(url_for('admin.users'))
    
    db.session.delete(user)
    db.session.commit()
    flash('使用者已刪除', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/schools')
@login_required
@admin_required
def schools():
    """學校管理"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    school_type = request.args.get('type')
    
    query = School.query
    if search:
        query = query.filter(School.name.ilike(f'%{search}%'))
    if school_type:
        query = query.filter_by(school_type=SchoolType(school_type))
    
    schools = query.order_by(School.name).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/schools.html', schools=schools, search=search)


@admin_bp.route('/schools/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_school():
    """新增學校"""
    if request.method == 'POST':
        school = School(
            code=request.form.get('code'),
            name=request.form.get('name'),
            short_name=request.form.get('short_name'),
            school_type=SchoolType(request.form.get('school_type')),
            is_public=request.form.get('is_public') == 'true',
            city=request.form.get('city'),
            address=request.form.get('address'),
            website=request.form.get('website')
        )
        
        db.session.add(school)
        db.session.commit()
        flash('學校已新增', 'success')
        return redirect(url_for('admin.schools'))
    
    return render_template('admin/add_school.html')


@admin_bp.route('/schools/<int:school_id>')
@login_required
@admin_required
def view_school(school_id):
    """查看學校"""
    school = School.query.get_or_404(school_id)
    departments = school.departments.all()
    
    return render_template('admin/view_school.html', 
                          school=school, 
                          departments=departments)


@admin_bp.route('/schools/<int:school_id>/add-department', methods=['GET', 'POST'])
@login_required
@admin_required
def add_department(school_id):
    """新增科系"""
    school = School.query.get_or_404(school_id)
    
    if request.method == 'POST':
        department = Department(
            code=request.form.get('code'),
            name=request.form.get('name'),
            school_id=school_id,
            exam_type=ExamType(request.form.get('exam_type')),
            admission_type=request.form.get('admission_type'),
            quota=int(request.form.get('quota')) if request.form.get('quota') else None
        )
        
        db.session.add(department)
        db.session.commit()
        flash('科系已新增', 'success')
        return redirect(url_for('admin.view_school', school_id=school_id))
    
    return render_template('admin/add_department.html', school=school)


@admin_bp.route('/data/import', methods=['GET', 'POST'])
@login_required
@admin_required
def import_data():
    """匯入資料"""
    if request.method == 'POST':
        data_type = request.form.get('data_type')
        file = request.files.get('file')
        
        if not file:
            flash('請選擇檔案', 'danger')
            return redirect(url_for('admin.import_data'))
        
        try:
            if file.filename.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            if data_type == 'schools':
                _import_schools(df)
            elif data_type == 'departments':
                _import_departments(df)
            elif data_type == 'historical_scores':
                _import_historical_scores(df)
            
            flash('資料匯入成功', 'success')
        except Exception as e:
            flash(f'匯入失敗：{str(e)}', 'danger')
        
        return redirect(url_for('admin.import_data'))
    
    return render_template('admin/import_data.html')


@admin_bp.route('/scraper')
@login_required
@admin_required
def scraper():
    """爬蟲管理"""
    return render_template('admin/scraper.html')


@admin_bp.route('/api/scraper/run', methods=['POST'])
@login_required
@admin_required
def run_scraper():
    """執行爬蟲"""
    source = request.json.get('source')
    year = request.json.get('year')
    exam_type = request.json.get('exam_type')
    
    try:
        scraper = ScraperService()
        result = scraper.scrape(source=source, year=year, exam_type=exam_type)
        return jsonify({'success': True, 'message': f'已爬取 {result} 筆資料'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


def _import_schools(df):
    """匯入學校資料"""
    for _, row in df.iterrows():
        school = School.query.filter_by(code=row['code']).first()
        if not school:
            school = School(
                code=row['code'],
                name=row['name'],
                short_name=row.get('short_name'),
                school_type=SchoolType(row.get('school_type', 'university')),
                is_public=row.get('is_public', True),
                city=row.get('city'),
                address=row.get('address'),
                website=row.get('website')
            )
            db.session.add(school)
    db.session.commit()


def _import_departments(df):
    """匯入科系資料"""
    for _, row in df.iterrows():
        school = School.query.filter_by(code=row['school_code']).first()
        if school:
            dept = Department.query.filter_by(
                code=row['code'], 
                school_id=school.id
            ).first()
            if not dept:
                dept = Department(
                    code=row['code'],
                    name=row['name'],
                    school_id=school.id,
                    exam_type=ExamType(row.get('exam_type', 'gsat')),
                    admission_type=row.get('admission_type'),
                    quota=row.get('quota')
                )
                db.session.add(dept)
    db.session.commit()


def _import_historical_scores(df):
    """匯入歷年分數"""
    for _, row in df.iterrows():
        dept = Department.query.filter_by(code=row['department_code']).first()
        if dept:
            score = HistoricalScore(
                department_id=dept.id,
                year=row['year'],
                exam_type=ExamType(row.get('exam_type', 'gsat')),
                admission_type=row.get('admission_type'),
                min_score=row.get('min_score'),
                avg_score=row.get('avg_score'),
                max_score=row.get('max_score'),
                applicants=row.get('applicants'),
                admitted=row.get('admitted'),
                competition_rate=row.get('competition_rate')
            )
            db.session.add(score)
    db.session.commit()


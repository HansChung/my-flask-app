# -*- coding: utf-8 -*-
"""
認證路由
"""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models.user import User, UserRole

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """登入"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember', False)
        
        user = User.query.filter_by(username=username).first()
        
        if user is None or not user.check_password(password):
            flash('帳號或密碼錯誤', 'danger')
            return redirect(url_for('auth.login'))
        
        login_user(user, remember=remember)
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        next_page = request.args.get('next')
        if next_page:
            return redirect(next_page)
        
        flash('登入成功！', 'success')
        return redirect(url_for('main.index'))
    
    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """註冊"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        name = request.form.get('name')
        role = request.form.get('role', 'student')
        student_id = request.form.get('student_id')
        grade = request.form.get('grade')
        
        # 驗證
        if password != confirm_password:
            flash('密碼不一致', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(username=username).first():
            flash('帳號已存在', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email 已被使用', 'danger')
            return redirect(url_for('auth.register'))
        
        # 建立使用者
        user = User(
            username=username,
            email=email,
            name=name,
            role=UserRole(role) if role in ['student', 'teacher'] else UserRole.STUDENT,
            student_id=student_id if role == 'student' else None,
            grade=int(grade) if grade and role == 'student' else None
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('註冊成功！請登入', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """登出"""
    logout_user()
    flash('已登出', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """個人資料"""
    if request.method == 'POST':
        current_user.name = request.form.get('name', current_user.name)
        current_user.email = request.form.get('email', current_user.email)
        
        if current_user.is_student():
            current_user.student_id = request.form.get('student_id', current_user.student_id)
            grade = request.form.get('grade')
            current_user.grade = int(grade) if grade else current_user.grade
        
        # 修改密碼
        new_password = request.form.get('new_password')
        if new_password:
            current_password = request.form.get('current_password')
            if not current_user.check_password(current_password):
                flash('目前密碼錯誤', 'danger')
                return redirect(url_for('auth.profile'))
            current_user.set_password(new_password)
        
        db.session.commit()
        flash('個人資料已更新', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html')


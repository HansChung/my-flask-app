"""
角色權限裝飾器
"""
from functools import wraps
from flask import abort, jsonify
from flask_login import current_user


def role_required(*roles):
    """
    角色權限裝飾器
    
    使用範例：
    @role_required('admin', 'teacher')
    def admin_function():
        pass
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(403)
            
            if current_user.role not in roles:
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def student_required(f):
    """學生專用"""
    @wraps(f)
    @role_required('student')
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


def teacher_required(f):
    """老師專用"""
    @wraps(f)
    @role_required('teacher', 'admin')
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


def parent_required(f):
    """家長專用"""
    @wraps(f)
    @role_required('parent', 'admin')
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """管理者專用"""
    @wraps(f)
    @role_required('admin')
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function

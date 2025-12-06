"""
進階功能路由
"""
from flask import Blueprint, request, jsonify, render_template, send_file
from flask_login import login_required, current_user
from models import db
from advanced_features import (
    DepartmentComparator, TrendAnalyzer, 
    VolunteerSimulator, ProgressTracker, DataExporter
)
from datetime import datetime
import io
import os
import tempfile
import logging

logger = logging.getLogger(__name__)

advanced_bp = Blueprint('advanced', __name__, url_prefix='/advanced')


@advanced_bp.route('/compare')
@login_required
def compare_departments():
    """校系比較頁面"""
    return render_template('advanced/compare.html')


@advanced_bp.route('/api/compare', methods=['POST'])
@login_required
def api_compare():
    """
    校系比較 API
    
    請求格式：
    {
        "department_ids": [1, 2, 3],
        "exam_year_id": 1,
        "student_score": 55.0  // 可選
    }
    """
    try:
        data = request.json
        department_ids = data.get('department_ids', [])
        exam_year_id = data.get('exam_year_id')
        student_score = data.get('student_score')
        
        if not department_ids or not exam_year_id:
            return jsonify({'error': '缺少必要參數'}), 400
        
        if student_score:
            result = DepartmentComparator.compare_with_student_score(
                department_ids, student_score, exam_year_id
            )
        else:
            result = DepartmentComparator.compare_departments(
                department_ids, exam_year_id
            )
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@advanced_bp.route('/trend/<int:department_id>')
@login_required
def department_trend(department_id):
    """系所趨勢分析 API"""
    try:
        years = request.args.get('years', 5, type=int)
        result = TrendAnalyzer.analyze_department_trend(department_id, years)
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@advanced_bp.route('/simulate')
@login_required
def simulate_volunteer():
    """志願選填模擬頁面"""
    return render_template('advanced/simulate.html')


@advanced_bp.route('/api/simulate', methods=['POST'])
@login_required
def api_simulate():
    """
    志願選填模擬 API
    
    請求格式：
    {
        "student_score": 55.0,
        "department_ids": [1, 2, 3],
        "exam_year_id": 1,
        "selection_order": [1, 2, 3]  // 可選，選填順序
    }
    """
    try:
        data = request.json
        student_score = data.get('student_score')
        department_ids = data.get('department_ids', [])
        exam_year_id = data.get('exam_year_id')
        selection_order = data.get('selection_order')
        
        if not all([student_score, department_ids, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        result = VolunteerSimulator.simulate_volunteer_selection(
            student_score, department_ids, exam_year_id, selection_order
        )
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@advanced_bp.route('/progress')
@login_required
def track_progress():
    """進步追蹤頁面"""
    return render_template('advanced/progress.html')


@advanced_bp.route('/api/progress', methods=['GET'])
@login_required
def api_progress():
    """進步追蹤 API"""
    try:
        exam_type = request.args.get('exam_type')
        result = ProgressTracker.track_student_progress(
            current_user.id, exam_type
        )
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@advanced_bp.route('/api/export/predictions', methods=['GET'])
@login_required
def export_predictions():
    """匯出預測記錄為 CSV"""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as tmp_file:
            tmp_path = tmp_file.name
        
        success = DataExporter.export_predictions_to_csv(current_user.id, tmp_path)
        
        if not success:
            return jsonify({'error': '匯出失敗'}), 500
        
        return send_file(
            tmp_path,
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'預測記錄_{datetime.now().strftime("%Y%m%d")}.csv'
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@advanced_bp.route('/api/export/comparison', methods=['POST'])
@login_required
def export_comparison():
    """匯出比較結果為 Excel"""
    try:
        data = request.json
        comparison_data = data.get('comparison_data')
        
        if not comparison_data:
            return jsonify({'error': '缺少比較資料'}), 400
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_file:
            tmp_path = tmp_file.name
        
        success = DataExporter.export_comparison_to_excel(comparison_data, tmp_path)
        
        if not success:
            return jsonify({'error': '匯出失敗'}), 500
        
        return send_file(
            tmp_path,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'系所比較_{datetime.now().strftime("%Y%m%d")}.xlsx'
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

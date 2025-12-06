"""
報告生成路由
"""
from flask import Blueprint, request, jsonify, send_file
from flask_login import login_required, current_user
from report_generator import ReportGenerator
from prediction_engine import PredictionEngine
from advanced_features import DepartmentComparator
from datetime import datetime
import tempfile
import os
import logging

logger = logging.getLogger(__name__)

report_bp = Blueprint('report', __name__, url_prefix='/report')


@report_bp.route('/api/prediction_report', methods=['POST'])
@login_required
def generate_prediction_report():
    """
    生成預測報告 PDF
    
    請求格式：
    {
        "student_score": 55.0,
        "exam_year_id": 1,
        "exam_type": "學測",
        "student_name": "學生姓名"  // 可選
    }
    """
    try:
        data = request.json
        student_score = data.get('student_score')
        exam_year_id = data.get('exam_year_id')
        exam_type = data.get('exam_type', '學測')
        student_name = data.get('student_name', current_user.username)
        
        if not all([student_score, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        # 取得預測結果
        predictions = PredictionEngine.batch_predict(
            student_score=student_score,
            exam_type=exam_type,
            exam_year_id=exam_year_id
        )
        
        # 取得年度
        from models.prediction_models import ExamYear
        exam_year_obj = ExamYear.query.get(exam_year_id)
        exam_year = exam_year_obj.year if exam_year_obj else exam_year_id
        
        # 生成 PDF
        pdf_bytes = ReportGenerator.generate_prediction_report(
            student_name=student_name,
            student_score=student_score,
            predictions=predictions[:30],  # 最多30個
            exam_year=exam_year,
            exam_type=exam_type
        )
        
        # 儲存暫存檔案
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(pdf_bytes)
            tmp_path = tmp_file.name
        
        return send_file(
            tmp_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'落點預測報告_{student_name}_{datetime.now().strftime("%Y%m%d")}.pdf'
        )
        
    except ImportError as e:
        return jsonify({'error': 'PDF 生成功能需要安裝 reportlab 套件'}), 500
    except Exception as e:
        logger.error(f"生成報告失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@report_bp.route('/api/comparison_report', methods=['POST'])
@login_required
def generate_comparison_report():
    """
    生成校系比較報告 PDF
    
    請求格式：
    {
        "student_score": 55.0,
        "department_ids": [1, 2, 3],
        "exam_year_id": 1
    }
    """
    try:
        data = request.json
        student_score = data.get('student_score')
        department_ids = data.get('department_ids', [])
        exam_year_id = data.get('exam_year_id')
        
        if not all([student_score, department_ids, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        # 取得比較資料
        comparison_data = DepartmentComparator.compare_with_student_score(
            department_ids, student_score, exam_year_id
        )
        
        if 'error' in comparison_data:
            return jsonify({'error': comparison_data['error']}), 404
        
        # 生成 PDF
        pdf_bytes = ReportGenerator.generate_comparison_report(
            comparison_data=comparison_data,
            student_score=student_score
        )
        
        # 儲存暫存檔案
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(pdf_bytes)
            tmp_path = tmp_file.name
        
        return send_file(
            tmp_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'校系比較報告_{datetime.now().strftime("%Y%m%d")}.pdf'
        )
        
    except ImportError as e:
        return jsonify({'error': 'PDF 生成功能需要安裝 reportlab 套件'}), 500
    except Exception as e:
        logger.error(f"生成報告失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

"""
落點預測系統的 API 路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from models import db
try:
    from models.prediction_models import (
        MockExamScore, AdmissionScore, Department, 
        ExamYear, StudentPrediction, ScoreConversion
    )
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models.prediction_models import (
        MockExamScore, AdmissionScore, Department, 
        ExamYear, StudentPrediction, ScoreConversion
    )

try:
    from prediction_engine import PredictionEngine, ScoreConverter, TrendAnalyzer
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from prediction_engine import PredictionEngine, ScoreConverter, TrendAnalyzer

from datetime import datetime
import logging

logger = logging.getLogger(__name__)

prediction_bp = Blueprint('prediction', __name__, url_prefix='/prediction')


@prediction_bp.route('/')
@login_required
def prediction_index():
    """落點預測主頁"""
    return render_template('prediction/index.html')


@prediction_bp.route('/api/upload_mock_exam', methods=['POST'])
@login_required
def upload_mock_exam():
    """
    上傳模擬考成績
    
    請求格式：
    {
        "exam_type": "學測",
        "exam_name": "北模",
        "exam_date": "2024-01-15",
        "chinese_score": 85,
        "english_score": 90,
        "math_score": 88,
        "social_score": 82,
        "science_score": 80
    }
    """
    try:
        data = request.json
        
        # 驗證必填欄位
        required_fields = ['exam_type', 'exam_name']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'缺少必填欄位: {field}'}), 400
        
        # 計算總分（學測）
        if data['exam_type'] == '學測':
            total_score = (
                data.get('chinese_score', 0) +
                data.get('english_score', 0) +
                data.get('math_score', 0) +
                data.get('social_score', 0) +
                data.get('science_score', 0)
            )
        else:
            # 統測計算方式
            total_score = (
                data.get('chinese_score', 0) +
                data.get('english_score', 0) +
                data.get('math_score', 0) +
                data.get('professional_score_1', 0) +
                data.get('professional_score_2', 0)
            )
        
        # 建立模擬考成績記錄
        mock_exam = MockExamScore(
            student_id=current_user.id,
            exam_type=data['exam_type'],
            exam_name=data['exam_name'],
            exam_date=datetime.strptime(data.get('exam_date', datetime.now().date().isoformat()), '%Y-%m-%d').date() if data.get('exam_date') else None,
            chinese_score=data.get('chinese_score'),
            english_score=data.get('english_score'),
            math_score=data.get('math_score'),
            social_score=data.get('social_score'),
            science_score=data.get('science_score'),
            professional_score_1=data.get('professional_score_1'),
            professional_score_2=data.get('professional_score_2'),
            professional_score_3=data.get('professional_score_3'),
            total_score=total_score
        )
        
        db.session.add(mock_exam)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'mock_exam_id': mock_exam.id,
            'message': '模擬考成績已上傳'
        }), 201
        
    except Exception as e:
        logger.error(f"上傳模擬考成績錯誤: {str(e)}")
        db.session.rollback()
        return jsonify({'error': f'上傳失敗: {str(e)}'}), 500


@prediction_bp.route('/api/analyze', methods=['POST'])
@login_required
def analyze_prediction():
    """
    分析落點預測
    
    請求格式：
    {
        "mock_exam_id": 1,
        "exam_year_id": 1,  // 對照的年度（通常是去年）
        "filters": {
            "location": "台北",
            "group_type": "第一類組"
        }
    }
    """
    try:
        data = request.json
        mock_exam_id = data.get('mock_exam_id')
        exam_year_id = data.get('exam_year_id')
        filters = data.get('filters', {})
        
        if not mock_exam_id or not exam_year_id:
            return jsonify({'error': '缺少必要參數'}), 400
        
        # 查詢模擬考成績
        mock_exam = MockExamScore.query.get(mock_exam_id)
        if not mock_exam or mock_exam.student_id != current_user.id:
            return jsonify({'error': '找不到模擬考成績記錄'}), 404
        
        # 取得學生總分（這裡簡化處理，實際應該轉換為級分）
        student_score = mock_exam.total_score
        
        # 執行批次預測
        predictions = PredictionEngine.batch_predict(
            student_score=student_score,
            exam_type=mock_exam.exam_type,
            exam_year_id=exam_year_id,
            filters=filters
        )
        
        # 儲存預測結果（可選）
        for pred in predictions[:50]:  # 只儲存前50個
            existing = StudentPrediction.query.filter_by(
                student_id=current_user.id,
                mock_exam_id=mock_exam_id,
                department_id=pred['department_id']
            ).first()
            
            if not existing:
                prediction_record = StudentPrediction(
                    student_id=current_user.id,
                    mock_exam_id=mock_exam_id,
                    department_id=pred['department_id'],
                    prediction_type=pred['prediction_type'],
                    probability=pred['probability'],
                    predicted_score=pred['score_info']['student_score']
                )
                db.session.add(prediction_record)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'predictions': predictions,
            'total_count': len(predictions)
        }), 200
        
    except Exception as e:
        logger.error(f"落點分析錯誤: {str(e)}")
        db.session.rollback()
        return jsonify({'error': f'分析失敗: {str(e)}'}), 500


@prediction_bp.route('/api/recommend', methods=['POST'])
@login_required
def recommend_departments():
    """
    推薦適合的校系
    
    請求格式：
    {
        "mock_exam_id": 1,
        "exam_year_id": 1,
        "top_n": 20,
        "preferences": {
            "location": "台北",
            "group_type": "第一類組"
        }
    }
    """
    try:
        data = request.json
        mock_exam_id = data.get('mock_exam_id')
        exam_year_id = data.get('exam_year_id')
        top_n = data.get('top_n', 20)
        preferences = data.get('preferences', {})
        
        if not mock_exam_id or not exam_year_id:
            return jsonify({'error': '缺少必要參數'}), 400
        
        # 查詢模擬考成績
        mock_exam = MockExamScore.query.get(mock_exam_id)
        if not mock_exam or mock_exam.student_id != current_user.id:
            return jsonify({'error': '找不到模擬考成績記錄'}), 404
        
        # 取得推薦
        recommendations = PredictionEngine.recommend_departments(
            student_score=mock_exam.total_score,
            exam_type=mock_exam.exam_type,
            exam_year_id=exam_year_id,
            top_n=top_n,
            preference_filters=preferences
        )
        
        return jsonify({
            'success': True,
            'recommendations': recommendations
        }), 200
        
    except Exception as e:
        logger.error(f"校系推薦錯誤: {str(e)}")
        return jsonify({'error': f'推薦失敗: {str(e)}'}), 500


@prediction_bp.route('/api/history', methods=['GET'])
@login_required
def get_prediction_history():
    """查詢歷史預測記錄"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # 查詢該學生的預測記錄
        predictions = StudentPrediction.query.filter_by(
            student_id=current_user.id
        ).order_by(
            StudentPrediction.created_at.desc()
        ).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        results = []
        for pred in predictions.items:
            results.append({
                'id': pred.id,
                'department_name': pred.department.university_name + ' ' + pred.department.department_name,
                'prediction_type': pred.prediction_type,
                'probability': pred.probability,
                'created_at': pred.created_at.isoformat()
            })
        
        return jsonify({
            'success': True,
            'predictions': results,
            'total': predictions.total,
            'page': page,
            'per_page': per_page,
            'pages': predictions.pages
        }), 200
        
    except Exception as e:
        logger.error(f"查詢歷史記錄錯誤: {str(e)}")
        return jsonify({'error': f'查詢失敗: {str(e)}'}), 500


@prediction_bp.route('/api/departments', methods=['GET'])
@login_required
def get_departments():
    """查詢系所列表"""
    try:
        exam_type = request.args.get('exam_type')
        location = request.args.get('location')
        group_type = request.args.get('group_type')
        
        query = Department.query.filter_by(is_active=True)
        
        if exam_type:
            query = query.filter_by(exam_type=exam_type)
        if location:
            query = query.filter_by(location=location)
        if group_type:
            query = query.filter_by(group_type=group_type)
        
        departments = query.limit(100).all()
        
        results = [{
            'id': dept.id,
            'university_name': dept.university_name,
            'department_name': dept.department_name,
            'location': dept.location,
            'group_type': dept.group_type
        } for dept in departments]
        
        return jsonify({
            'success': True,
            'departments': results,
            'total': len(results)
        }), 200
        
    except Exception as e:
        logger.error(f"查詢系所列表錯誤: {str(e)}")
        return jsonify({'error': f'查詢失敗: {str(e)}'}), 500


@prediction_bp.route('/api/trend/<int:department_id>', methods=['GET'])
@login_required
def get_department_trend(department_id):
    """查詢系所錄取分數趨勢"""
    try:
        years = request.args.get('years', 5, type=int)
        
        trend = TrendAnalyzer.analyze_trend(department_id, years)
        
        if not trend:
            return jsonify({'error': '資料不足，無法分析趨勢'}), 404
        
        return jsonify({
            'success': True,
            'trend': trend
        }), 200
        
    except Exception as e:
        logger.error(f"查詢趨勢錯誤: {str(e)}")
        return jsonify({'error': f'查詢失敗: {str(e)}'}), 500


@prediction_bp.route('/api/mock_exams', methods=['GET'])
@login_required
def get_mock_exams():
    """查詢學生的模擬考記錄"""
    try:
        mock_exams = MockExamScore.query.filter_by(
            student_id=current_user.id
        ).order_by(
            MockExamScore.exam_date.desc()
        ).all()
        
        results = [{
            'id': exam.id,
            'exam_type': exam.exam_type,
            'exam_name': exam.exam_name,
            'exam_date': exam.exam_date.isoformat() if exam.exam_date else None,
            'total_score': exam.total_score,
            'level_score': exam.level_score,
            'created_at': exam.created_at.isoformat()
        } for exam in mock_exams]
        
        return jsonify({
            'success': True,
            'mock_exams': results
        }), 200
        
    except Exception as e:
        logger.error(f"查詢模擬考記錄錯誤: {str(e)}")
        return jsonify({'error': f'查詢失敗: {str(e)}'}), 500

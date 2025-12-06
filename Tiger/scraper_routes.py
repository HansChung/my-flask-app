"""
爬蟲管理路由
提供爬蟲功能的 Web 介面
"""
from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
from app import create_app
from scraper import ExamCenterScraper, ScraperManager
import logging

logger = logging.getLogger(__name__)

scraper_bp = Blueprint('scraper', __name__, url_prefix='/scraper')


def check_admin():
    """檢查是否為管理員"""
    return current_user.is_authenticated


@scraper_bp.route('/')
@login_required
def scraper_index():
    """爬蟲管理頁面"""
    if not check_admin():
        flash('您沒有權限訪問此功能', 'error')
        return redirect(url_for('dashboard'))
    
    return render_template('admin/scraper.html')


@scraper_bp.route('/api/scrape_website', methods=['POST'])
@login_required
def scrape_website():
    """
    從網站爬取資料
    
    請求格式：
    {
        "exam_type": "學測",
        "year": 2023,
        "url": "https://..."  // 可選，自訂 URL
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        exam_type = data.get('exam_type', '學測')
        year = data.get('year')
        custom_url = data.get('url')
        
        scraper = ExamCenterScraper()
        
        if custom_url:
            scraper.base_url = custom_url
        
        # 執行爬取
        results = scraper.scrape_admission_scores(exam_type, year)
        
        if not results:
            return jsonify({
                'success': False,
                'message': '未找到資料，請檢查網站結構或 URL',
                'count': 0
            }), 200
        
        # 儲存資料
        app = create_app()
        manager = ScraperManager(app)
        save_result = manager.save_scraped_data(results, exam_type, year)
        
        return jsonify({
            'success': True,
            'message': f'成功爬取並儲存 {save_result["total"]} 筆資料',
            'count': save_result['total'],
            'saved': save_result['saved'],
            'updated': save_result['updated'],
            'errors': save_result['errors']
        }), 200
        
    except Exception as e:
        logger.error(f"爬取網站資料時發生錯誤: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@scraper_bp.route('/api/scrape_file', methods=['POST'])
@login_required
def scrape_file():
    """
    從檔案爬取資料
    
    支援上傳 Excel 或 CSV 檔案
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        exam_type = request.form.get('exam_type', '學測')
        year = request.form.get('year', type=int)
        
        if 'file' not in request.files:
            return jsonify({'error': '請選擇檔案'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': '請選擇檔案'}), 400
        
        # 儲存暫存檔案
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
            file.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        try:
            scraper = ExamCenterScraper()
            results = scraper.scrape_from_file(tmp_path, exam_type, year)
            
            if not results:
                return jsonify({
                    'success': False,
                    'message': '無法解析檔案，請檢查格式',
                    'count': 0
                }), 200
            
            # 儲存資料
            app = create_app()
            manager = ScraperManager(app)
            save_result = manager.save_scraped_data(results, exam_type, year)
            
            return jsonify({
                'success': True,
                'message': f'成功解析並儲存 {save_result["total"]} 筆資料',
                'count': save_result['total'],
                'saved': save_result['saved'],
                'updated': save_result['updated'],
                'errors': save_result['errors']
            }), 200
            
        finally:
            # 刪除暫存檔案
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        
    except Exception as e:
        logger.error(f"處理檔案時發生錯誤: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@scraper_bp.route('/api/scrape_url', methods=['POST'])
@login_required
def scrape_url():
    """
    從 URL 爬取資料（支援檔案下載）
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        url = data.get('url')
        exam_type = data.get('exam_type', '學測')
        year = data.get('year')
        
        if not url:
            return jsonify({'error': '請提供 URL'}), 400
        
        scraper = ExamCenterScraper()
        results = scraper.scrape_from_file(url, exam_type, year)
        
        if not results:
            return jsonify({
                'success': False,
                'message': '無法從 URL 取得資料',
                'count': 0
            }), 200
        
        # 儲存資料
        app = create_app()
        manager = ScraperManager(app)
        save_result = manager.save_scraped_data(results, exam_type, year)
        
        return jsonify({
            'success': True,
            'message': f'成功從 URL 爬取並儲存 {save_result["total"]} 筆資料',
            'count': save_result['total'],
            'saved': save_result['saved'],
            'updated': save_result['updated'],
            'errors': save_result['errors']
        }), 200
        
    except Exception as e:
        logger.error(f"從 URL 爬取資料時發生錯誤: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

"""
大考中心資料爬蟲
自動爬取學測/統測錄取分數資料
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import logging
from datetime import datetime
from models import db
from models.prediction_models import (
    ExamYear, Department, AdmissionScore
)
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExamCenterScraper:
    """大考中心資料爬蟲"""
    
    def __init__(self, base_url=None):
        """
        初始化爬蟲
        
        Args:
            base_url: 大考中心網站基礎 URL
        """
        self.base_url = base_url or "https://www.ceec.edu.tw"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def scrape_admission_scores(self, exam_type='學測', year=None):
        """
        爬取錄取分數資料
        
        Args:
            exam_type: 考試類型（'學測' 或 '統測'）
            year: 年度（如果為 None，則爬取最新年度）
            
        Returns:
            list: 錄取分數資料列表
        """
        if year is None:
            year = datetime.now().year
        
        logger.info(f"開始爬取 {year}年 {exam_type} 錄取分數資料...")
        
        # 這裡需要根據實際的大考中心網站結構調整
        # 以下是範例結構，實際需要根據網站調整
        
        try:
            # 範例：假設大考中心有公開的 API 或資料頁面
            # 實際使用時需要查看大考中心網站的實際結構
            
            # 方法一：如果有公開 API
            # response = self.session.get(f"{self.base_url}/api/admission-scores/{year}/{exam_type}")
            
            # 方法二：爬取網頁
            url = self._get_data_url(exam_type, year)
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # 解析 HTML 或 JSON
            if response.headers.get('content-type', '').startswith('application/json'):
                data = response.json()
                return self._parse_json_data(data, exam_type, year)
            else:
                soup = BeautifulSoup(response.content, 'html.parser')
                return self._parse_html_data(soup, exam_type, year)
                
        except Exception as e:
            logger.error(f"爬取資料時發生錯誤: {str(e)}")
            return []
    
    def _get_data_url(self, exam_type, year):
        """
        取得資料頁面 URL
        
        注意：這需要根據大考中心實際網站結構調整
        """
        # 大考中心可能的 URL 結構（需要實際確認）
        if exam_type == '學測':
            # 學測錄取分數查詢頁面
            return f"{self.base_url}/GSAT/AdmissionScore/{year}"
        else:
            # 統測錄取分數查詢頁面
            return f"{self.base_url}/TechTest/AdmissionScore/{year}"
    
    def _parse_html_data(self, soup, exam_type, year):
        """
        解析 HTML 資料
        
        注意：這需要根據實際網頁結構調整
        """
        results = []
        
        # 範例：假設資料在表格中
        tables = soup.find_all('table')
        
        for table in tables:
            rows = table.find_all('tr')
            
            # 跳過標題行
            for row in rows[1:]:
                cols = row.find_all(['td', 'th'])
                
                if len(cols) < 5:
                    continue
                
                try:
                    # 根據實際表格結構解析
                    # 這裡是範例結構，需要根據實際調整
                    data = {
                        'university_name': cols[0].get_text(strip=True),
                        'department_name': cols[1].get_text(strip=True),
                        'exam_type': exam_type,
                        'year': year,
                        'min_score': self._parse_score(cols[2].get_text(strip=True)),
                        'max_score': self._parse_score(cols[3].get_text(strip=True)),
                        'avg_score': self._parse_score(cols[4].get_text(strip=True)),
                        'percentile_25': self._parse_score(cols[5].get_text(strip=True)) if len(cols) > 5 else None,
                        'percentile_50': self._parse_score(cols[6].get_text(strip=True)) if len(cols) > 6 else None,
                        'percentile_75': self._parse_score(cols[7].get_text(strip=True)) if len(cols) > 7 else None,
                        'admission_count': self._parse_int(cols[8].get_text(strip=True)) if len(cols) > 8 else None,
                    }
                    
                    results.append(data)
                    
                except Exception as e:
                    logger.warning(f"解析資料行時發生錯誤: {str(e)}")
                    continue
        
        return results
    
    def _parse_json_data(self, data, exam_type, year):
        """
        解析 JSON 資料
        """
        results = []
        
        # 根據實際 JSON 結構解析
        if isinstance(data, list):
            for item in data:
                results.append({
                    'university_name': item.get('university_name', ''),
                    'department_name': item.get('department_name', ''),
                    'exam_type': exam_type,
                    'year': year,
                    'min_score': item.get('min_score', 0),
                    'max_score': item.get('max_score', 0),
                    'avg_score': item.get('avg_score', 0),
                    'percentile_25': item.get('percentile_25'),
                    'percentile_50': item.get('percentile_50'),
                    'percentile_75': item.get('percentile_75'),
                    'admission_count': item.get('admission_count'),
                })
        
        return results
    
    def _parse_score(self, text):
        """解析分數字串"""
        if not text or text == '-':
            return None
        
        # 移除空白和特殊字元
        text = re.sub(r'[^\d.]', '', text)
        
        try:
            return float(text)
        except:
            return None
    
    def _parse_int(self, text):
        """解析整數字串"""
        if not text or text == '-':
            return None
        
        text = re.sub(r'[^\d]', '', text)
        
        try:
            return int(text)
        except:
            return None
    
    def scrape_from_file(self, file_path, exam_type='學測', year=None):
        """
        從檔案爬取資料（如果大考中心提供下載檔案）
        
        Args:
            file_path: 檔案路徑或 URL
            exam_type: 考試類型
            year: 年度
        """
        if year is None:
            year = datetime.now().year
        
        logger.info(f"從檔案讀取 {year}年 {exam_type} 資料: {file_path}")
        
        try:
            # 如果是 URL，先下載
            if file_path.startswith('http'):
                response = self.session.get(file_path, timeout=30)
                response.raise_for_status()
                
                # 根據檔案類型處理
                if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                    df = pd.read_excel(response.content)
                elif file_path.endswith('.csv'):
                    df = pd.read_csv(io.StringIO(response.text))
                else:
                    logger.error(f"不支援的檔案格式: {file_path}")
                    return []
            else:
                # 本地檔案
                if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                    df = pd.read_excel(file_path)
                elif file_path.endswith('.csv'):
                    df = pd.read_csv(file_path)
                else:
                    logger.error(f"不支援的檔案格式: {file_path}")
                    return []
            
            # 轉換為標準格式
            results = []
            for _, row in df.iterrows():
                data = {
                    'university_name': str(row.get('大學名稱', row.get('university_name', ''))),
                    'department_name': str(row.get('系所名稱', row.get('department_name', ''))),
                    'exam_type': exam_type,
                    'year': year,
                    'min_score': self._safe_float(row.get('最低分', row.get('min_score'))),
                    'max_score': self._safe_float(row.get('最高分', row.get('max_score'))),
                    'avg_score': self._safe_float(row.get('平均分', row.get('avg_score'))),
                    'percentile_25': self._safe_float(row.get('25百分位', row.get('percentile_25'))),
                    'percentile_50': self._safe_float(row.get('50百分位', row.get('percentile_50'))),
                    'percentile_75': self._safe_float(row.get('75百分位', row.get('percentile_75'))),
                    'admission_count': self._safe_int(row.get('錄取人數', row.get('admission_count'))),
                }
                results.append(data)
            
            return results
            
        except Exception as e:
            logger.error(f"讀取檔案時發生錯誤: {str(e)}")
            return []
    
    def _safe_float(self, value):
        """安全轉換為浮點數"""
        if pd.isna(value) or value == '' or value == '-':
            return None
        try:
            return float(value)
        except:
            return None
    
    def _safe_int(self, value):
        """安全轉換為整數"""
        if pd.isna(value) or value == '' or value == '-':
            return None
        try:
            return int(float(value))
        except:
            return None


class ScraperManager:
    """爬蟲管理器：處理資料儲存和更新"""
    
    def __init__(self, app=None):
        self.app = app
    
    def save_scraped_data(self, data_list, exam_type, year):
        """
        儲存爬取的資料到資料庫
        
        Args:
            data_list: 資料列表
            exam_type: 考試類型
            year: 年度
        """
        if not self.app:
            logger.error("應用程式未初始化")
            return
        
        with self.app.app_context():
            # 確保考試年度存在
            exam_year = ExamYear.query.filter_by(
                exam_type=exam_type,
                year=year
            ).first()
            
            if not exam_year:
                exam_year = ExamYear(
                    exam_type=exam_type,
                    year=year,
                    total_students=0
                )
                db.session.add(exam_year)
                db.session.flush()
            
            saved_count = 0
            updated_count = 0
            error_count = 0
            
            for data in data_list:
                try:
                    # 查找或建立系所
                    department = Department.query.filter_by(
                        university_name=data['university_name'],
                        department_name=data['department_name'],
                        exam_type=exam_type
                    ).first()
                    
                    if not department:
                        department = Department(
                            university_name=data['university_name'],
                            department_name=data['department_name'],
                            exam_type=exam_type,
                            group_type=data.get('group_type', ''),
                            location=data.get('location', ''),
                            is_active=True
                        )
                        db.session.add(department)
                        db.session.flush()
                    
                    # 查找或更新錄取分數
                    admission_score = AdmissionScore.query.filter_by(
                        department_id=department.id,
                        exam_year_id=exam_year.id
                    ).first()
                    
                    if admission_score:
                        # 更新現有記錄
                        admission_score.min_score = data.get('min_score')
                        admission_score.max_score = data.get('max_score')
                        admission_score.avg_score = data.get('avg_score')
                        admission_score.percentile_25 = data.get('percentile_25')
                        admission_score.percentile_50 = data.get('percentile_50')
                        admission_score.percentile_75 = data.get('percentile_75')
                        admission_score.admission_count = data.get('admission_count')
                        updated_count += 1
                    else:
                        # 建立新記錄
                        admission_score = AdmissionScore(
                            department_id=department.id,
                            exam_year_id=exam_year.id,
                            min_score=data.get('min_score'),
                            max_score=data.get('max_score'),
                            avg_score=data.get('avg_score'),
                            percentile_25=data.get('percentile_25'),
                            percentile_50=data.get('percentile_50'),
                            percentile_75=data.get('percentile_75'),
                            admission_count=data.get('admission_count')
                        )
                        db.session.add(admission_score)
                        saved_count += 1
                    
                except Exception as e:
                    logger.error(f"儲存資料時發生錯誤: {data.get('university_name', '')} {data.get('department_name', '')} - {str(e)}")
                    error_count += 1
                    continue
            
            db.session.commit()
            
            logger.info(f"資料儲存完成：新增 {saved_count} 筆，更新 {updated_count} 筆，錯誤 {error_count} 筆")
            
            return {
                'saved': saved_count,
                'updated': updated_count,
                'errors': error_count,
                'total': len(data_list)
            }


def scrape_from_ceec_website(exam_type='學測', year=None):
    """
    從大考中心網站爬取資料的便捷函數
    
    注意：此函數需要根據大考中心實際網站結構調整
    """
    scraper = ExamCenterScraper()
    return scraper.scrape_admission_scores(exam_type, year)


def scrape_from_file(file_path, exam_type='學測', year=None):
    """
    從檔案爬取資料的便捷函數
    """
    scraper = ExamCenterScraper()
    return scraper.scrape_from_file(file_path, exam_type, year)

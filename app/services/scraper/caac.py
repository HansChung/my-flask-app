# -*- coding: utf-8 -*-
"""
甄選委員會 (caac.cac.edu.tw) 爬蟲
爬取個人申請資料
"""
import re
from datetime import datetime
from app import db
from app.models.school import School, Department, SchoolType, ExamType
from app.models.score import HistoricalScore
from app.services.scraper.base import BaseScraper


class CAACscraper(BaseScraper):
    """甄選委員會爬蟲"""
    
    BASE_URL = 'https://www.caac.cac.edu.tw'
    
    def __init__(self):
        super().__init__()
        self.current_year = datetime.now().year - 1911
    
    def scrape(self, year=None, exam_type=None):
        """爬取甄選委員會資料
        
        Args:
            year: 學年度（民國年）
            exam_type: 考試類型
        
        Returns:
            爬取的資料筆數
        """
        year = year or self.current_year - 1
        count = 0
        
        try:
            # 爬取篩選標準頁面
            count += self._scrape_screening_standards(year)
            
            # 爬取分發結果
            count += self._scrape_distribution_results(year)
        
        except Exception as e:
            print(f'爬取甄選委員會失敗: {e}')
        
        return count
    
    def _scrape_screening_standards(self, year):
        """爬取篩選標準"""
        count = 0
        
        # 篩選標準頁面 URL
        # 實際 URL 需要根據網站結構調整
        url = f'{self.BASE_URL}/apply/{year}/standard'
        soup = self.get_page(url, use_selenium=True)
        
        if not soup:
            return count
        
        # 解析表格資料
        tables = soup.select('table.data-table, table.standard-table')
        
        for table in tables:
            rows = table.select('tbody tr')
            for row in rows:
                try:
                    data = self._parse_screening_row(row)
                    if data:
                        self._save_screening_data(data, year)
                        count += 1
                except Exception as e:
                    print(f'解析篩選標準行失敗: {e}')
                    
        return count
    
    def _scrape_distribution_results(self, year):
        """爬取分發結果"""
        count = 0
        
        url = f'{self.BASE_URL}/apply/{year}/result'
        soup = self.get_page(url, use_selenium=True)
        
        if not soup:
            return count
        
        # 解析分發結果
        result_items = soup.select('.result-item, tr.result-row')
        
        for item in result_items:
            try:
                data = self._parse_result_item(item)
                if data:
                    self._save_result_data(data, year)
                    count += 1
            except Exception as e:
                print(f'解析分發結果失敗: {e}')
        
        return count
    
    def _parse_screening_row(self, row):
        """解析篩選標準行"""
        cells = row.select('td')
        if len(cells) < 6:
            return None
        
        try:
            return {
                'school_name': cells[0].get_text(strip=True),
                'dept_name': cells[1].get_text(strip=True),
                'dept_code': cells[2].get_text(strip=True) if len(cells) > 2 else '',
                'chinese': self._parse_level(cells[3].get_text(strip=True)) if len(cells) > 3 else None,
                'english': self._parse_level(cells[4].get_text(strip=True)) if len(cells) > 4 else None,
                'math': self._parse_level(cells[5].get_text(strip=True)) if len(cells) > 5 else None,
                'science': self._parse_level(cells[6].get_text(strip=True)) if len(cells) > 6 else None,
                'social': self._parse_level(cells[7].get_text(strip=True)) if len(cells) > 7 else None,
                'total_min': self._parse_score(cells[8].get_text(strip=True)) if len(cells) > 8 else None
            }
        except Exception as e:
            print(f'解析行資料失敗: {e}')
            return None
    
    def _parse_result_item(self, item):
        """解析分發結果項目"""
        cells = item.select('td') if item.name == 'tr' else item.select('.cell')
        if len(cells) < 4:
            return None
        
        try:
            return {
                'school_name': cells[0].get_text(strip=True),
                'dept_name': cells[1].get_text(strip=True),
                'applicants': self._parse_int(cells[2].get_text(strip=True)),
                'admitted': self._parse_int(cells[3].get_text(strip=True)),
                'min_score': self._parse_score(cells[4].get_text(strip=True)) if len(cells) > 4 else None
            }
        except Exception as e:
            print(f'解析結果項目失敗: {e}')
            return None
    
    def _save_screening_data(self, data, year):
        """儲存篩選標準資料"""
        # 取得或建立學校
        school = School.query.filter_by(name=data['school_name']).first()
        if not school:
            school = School(
                code=self._generate_code(data['school_name']),
                name=data['school_name'],
                school_type=SchoolType.UNIVERSITY
            )
            db.session.add(school)
            db.session.flush()
        
        # 取得或建立科系
        department = Department.query.filter_by(
            school_id=school.id,
            name=data['dept_name']
        ).first()
        
        if not department:
            department = Department(
                code=data.get('dept_code') or self._generate_code(data['dept_name']),
                name=data['dept_name'],
                school_id=school.id,
                exam_type=ExamType.GSAT,
                admission_type='個人申請'
            )
            db.session.add(department)
            db.session.flush()
        
        # 儲存或更新歷年分數
        score = HistoricalScore.query.filter_by(
            department_id=department.id,
            year=year,
            exam_type=ExamType.GSAT,
            admission_type='個人申請'
        ).first()
        
        if not score:
            score = HistoricalScore(
                department_id=department.id,
                year=year,
                exam_type=ExamType.GSAT,
                admission_type='個人申請'
            )
            db.session.add(score)
        
        # 更新篩選標準
        score.chinese_min = data.get('chinese')
        score.english_min = data.get('english')
        score.math_a_min = data.get('math')
        score.science_min = data.get('science')
        score.social_min = data.get('social')
        score.min_score = data.get('total_min')
        
        db.session.commit()
    
    def _save_result_data(self, data, year):
        """儲存分發結果資料"""
        school = School.query.filter_by(name=data['school_name']).first()
        if not school:
            return
        
        department = Department.query.filter_by(
            school_id=school.id,
            name=data['dept_name']
        ).first()
        
        if not department:
            return
        
        score = HistoricalScore.query.filter_by(
            department_id=department.id,
            year=year,
            exam_type=ExamType.GSAT
        ).first()
        
        if score:
            score.applicants = data.get('applicants')
            score.admitted = data.get('admitted')
            if score.applicants and score.admitted:
                score.competition_rate = score.applicants / score.admitted
            if data.get('min_score'):
                score.min_score = data['min_score']
            db.session.commit()
    
    def _parse_level(self, text):
        """解析級分"""
        if not text or text in ['--', '-', 'x', 'X', '']:
            return None
        match = re.search(r'(\d+)', text)
        return int(match.group(1)) if match else None
    
    def _parse_score(self, text):
        """解析分數"""
        if not text or text in ['--', '-', 'x', 'X', '']:
            return None
        match = re.search(r'([\d.]+)', text)
        return float(match.group(1)) if match else None
    
    def _parse_int(self, text):
        """解析整數"""
        if not text:
            return None
        match = re.search(r'(\d+)', text.replace(',', ''))
        return int(match.group(1)) if match else None
    
    def _generate_code(self, name):
        """生成代碼"""
        import hashlib
        return hashlib.md5(name.encode()).hexdigest()[:10]


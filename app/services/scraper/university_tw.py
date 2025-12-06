# -*- coding: utf-8 -*-
"""
大學問 (universitytw.com) 爬蟲
爬取學測落點資料
"""
import re
from datetime import datetime
from app import db
from app.models.school import School, Department, SchoolType, ExamType
from app.models.score import HistoricalScore
from app.services.scraper.base import BaseScraper


class UniversityTWScraper(BaseScraper):
    """大學問爬蟲"""
    
    BASE_URL = 'https://university.1111.com.tw'
    
    def __init__(self):
        super().__init__()
        self.current_year = datetime.now().year - 1911  # 民國年
    
    def scrape(self, year=None, exam_type=None):
        """爬取大學問資料
        
        Args:
            year: 學年度（民國年）
            exam_type: 考試類型（此爬蟲主要針對學測）
        
        Returns:
            爬取的資料筆數
        """
        year = year or self.current_year - 1  # 預設爬去年的資料
        count = 0
        
        try:
            # 爬取學校列表
            schools_data = self._scrape_schools()
            
            for school_data in schools_data:
                # 爬取該學校的科系與落點
                dept_count = self._scrape_school_departments(school_data, year)
                count += dept_count
                self.delay(2, 4)
        
        except Exception as e:
            print(f'爬取大學問失敗: {e}')
        
        return count
    
    def _scrape_schools(self):
        """爬取學校列表"""
        schools = []
        
        # 模擬爬取學校列表頁面
        # 實際實作時需要分析網站結構
        url = f'{self.BASE_URL}/univ/list'
        soup = self.get_page(url)
        
        if not soup:
            return schools
        
        # 解析學校列表
        # 這裡是範例結構，需要根據實際網站調整
        school_items = soup.select('.school-item, .university-card')
        
        for item in school_items:
            try:
                name_elem = item.select_one('.school-name, .univ-name, a')
                link_elem = item.select_one('a[href]')
                
                if name_elem and link_elem:
                    schools.append({
                        'name': name_elem.get_text(strip=True),
                        'url': link_elem.get('href'),
                        'code': self._extract_school_code(link_elem.get('href'))
                    })
            except Exception as e:
                print(f'解析學校項目失敗: {e}')
        
        return schools
    
    def _scrape_school_departments(self, school_data, year):
        """爬取學校科系與落點資料"""
        count = 0
        
        # 取得或建立學校
        school = self._get_or_create_school(school_data)
        if not school:
            return count
        
        # 爬取科系頁面
        url = school_data.get('url')
        if not url:
            return count
        
        if not url.startswith('http'):
            url = f'{self.BASE_URL}{url}'
        
        soup = self.get_page(url)
        if not soup:
            return count
        
        # 解析科系列表
        dept_items = soup.select('.department-item, .dept-row, tr[data-dept]')
        
        for item in dept_items:
            try:
                dept_data = self._parse_department(item, year)
                if dept_data:
                    self._save_department_score(school, dept_data, year)
                    count += 1
            except Exception as e:
                print(f'解析科系失敗: {e}')
        
        return count
    
    def _parse_department(self, item, year):
        """解析科系資料"""
        try:
            name_elem = item.select_one('.dept-name, td:first-child')
            score_elem = item.select_one('.score, .min-score, td.score')
            
            if not name_elem:
                return None
            
            data = {
                'name': name_elem.get_text(strip=True),
                'code': self._generate_dept_code(name_elem.get_text(strip=True)),
                'min_score': None,
                'avg_score': None
            }
            
            if score_elem:
                score_text = score_elem.get_text(strip=True)
                scores = re.findall(r'[\d.]+', score_text)
                if scores:
                    data['min_score'] = float(scores[0])
                    if len(scores) > 1:
                        data['avg_score'] = float(scores[1])
            
            return data
        except Exception as e:
            print(f'解析科系資料失敗: {e}')
            return None
    
    def _get_or_create_school(self, school_data):
        """取得或建立學校"""
        code = school_data.get('code', '')
        name = school_data.get('name', '')
        
        if not name:
            return None
        
        school = School.query.filter_by(name=name).first()
        if not school:
            school = School(
                code=code or self._generate_school_code(name),
                name=name,
                school_type=SchoolType.UNIVERSITY,
                is_public=self._is_public_school(name)
            )
            db.session.add(school)
            db.session.flush()
        
        return school
    
    def _save_department_score(self, school, dept_data, year):
        """儲存科系落點資料"""
        # 取得或建立科系
        department = Department.query.filter_by(
            school_id=school.id,
            name=dept_data['name']
        ).first()
        
        if not department:
            department = Department(
                code=dept_data['code'],
                name=dept_data['name'],
                school_id=school.id,
                exam_type=ExamType.GSAT,
                admission_type='個人申請'
            )
            db.session.add(department)
            db.session.flush()
        
        # 儲存歷年分數
        existing = HistoricalScore.query.filter_by(
            department_id=department.id,
            year=year,
            exam_type=ExamType.GSAT
        ).first()
        
        if not existing:
            score = HistoricalScore(
                department_id=department.id,
                year=year,
                exam_type=ExamType.GSAT,
                admission_type='個人申請',
                min_score=dept_data.get('min_score'),
                avg_score=dept_data.get('avg_score')
            )
            db.session.add(score)
        
        db.session.commit()
    
    def _extract_school_code(self, url):
        """從 URL 提取學校代碼"""
        if url:
            match = re.search(r'/(\d+)', url)
            if match:
                return match.group(1)
        return ''
    
    def _generate_school_code(self, name):
        """生成學校代碼"""
        import hashlib
        return hashlib.md5(name.encode()).hexdigest()[:8]
    
    def _generate_dept_code(self, name):
        """生成科系代碼"""
        import hashlib
        return hashlib.md5(name.encode()).hexdigest()[:10]
    
    def _is_public_school(self, name):
        """判斷是否為公立學校"""
        private_keywords = ['私立', '文化', '銘傳', '淡江', '東吳', '輔仁', 
                          '中原', '逢甲', '元智', '世新', '實踐', '大同']
        return not any(kw in name for kw in private_keywords)


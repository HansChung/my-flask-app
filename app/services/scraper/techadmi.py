# -*- coding: utf-8 -*-
"""
技專校院招生委員會 (techadmi.edu.tw) 爬蟲
爬取統測資料
"""
import re
from datetime import datetime
from app import db
from app.models.school import School, Department, SchoolType, ExamType
from app.models.score import HistoricalScore
from app.services.scraper.base import BaseScraper


class TechadmiScraper(BaseScraper):
    """技專校院招生委員會爬蟲"""
    
    BASE_URL = 'https://www.techadmi.edu.tw'
    
    # 統測群類別
    TVE_CATEGORIES = [
        '機械群', '動力機械群', '電機與電子群電機類', '電機與電子群資電類',
        '化工群', '土木與建築群', '設計群', '工程與管理類',
        '商業與管理群', '外語群英語類', '外語群日語類',
        '餐旅群', '家政群幼保類', '家政群生活應用類',
        '農業群', '食品群', '衛生與護理類', '藝術群影視類'
    ]
    
    def __init__(self):
        super().__init__()
        self.current_year = datetime.now().year - 1911
    
    def scrape(self, year=None, exam_type=None):
        """爬取技專校院資料
        
        Args:
            year: 學年度（民國年）
            exam_type: 考試類型
        
        Returns:
            爬取的資料筆數
        """
        year = year or self.current_year - 1
        count = 0
        
        try:
            # 爬取各群類的分發結果
            for category in self.TVE_CATEGORIES:
                cat_count = self._scrape_category(year, category)
                count += cat_count
                self.delay(2, 4)
        
        except Exception as e:
            print(f'爬取技專校院失敗: {e}')
        
        return count
    
    def _scrape_category(self, year, category):
        """爬取特定群類的資料"""
        count = 0
        
        # 分發結果頁面 URL
        # 實際 URL 需要根據網站結構調整
        url = f'{self.BASE_URL}/apply/{year}/result/{category}'
        soup = self.get_page(url, use_selenium=True)
        
        if not soup:
            return count
        
        # 解析學校與科系資料
        school_sections = soup.select('.school-section, .college-block')
        
        for section in school_sections:
            try:
                school_data = self._parse_school_section(section, category)
                if school_data:
                    self._save_tve_data(school_data, year, category)
                    count += len(school_data.get('departments', []))
            except Exception as e:
                print(f'解析學校區塊失敗: {e}')
        
        return count
    
    def _parse_school_section(self, section, category):
        """解析學校區塊"""
        school_name_elem = section.select_one('.school-name, h3, .title')
        if not school_name_elem:
            return None
        
        school_name = school_name_elem.get_text(strip=True)
        departments = []
        
        # 解析科系列表
        dept_rows = section.select('tr, .dept-item')
        
        for row in dept_rows:
            dept_data = self._parse_tve_department(row)
            if dept_data:
                departments.append(dept_data)
        
        return {
            'school_name': school_name,
            'departments': departments
        }
    
    def _parse_tve_department(self, row):
        """解析統測科系資料"""
        cells = row.select('td') if row.name == 'tr' else row.select('.cell')
        if len(cells) < 3:
            return None
        
        try:
            return {
                'name': cells[0].get_text(strip=True),
                'code': cells[1].get_text(strip=True) if len(cells) > 1 else '',
                'quota': self._parse_int(cells[2].get_text(strip=True)) if len(cells) > 2 else None,
                'admitted': self._parse_int(cells[3].get_text(strip=True)) if len(cells) > 3 else None,
                'min_score': self._parse_score(cells[4].get_text(strip=True)) if len(cells) > 4 else None,
                'avg_score': self._parse_score(cells[5].get_text(strip=True)) if len(cells) > 5 else None,
                'chinese': self._parse_score(cells[6].get_text(strip=True)) if len(cells) > 6 else None,
                'english': self._parse_score(cells[7].get_text(strip=True)) if len(cells) > 7 else None,
                'math': self._parse_score(cells[8].get_text(strip=True)) if len(cells) > 8 else None,
                'professional1': self._parse_score(cells[9].get_text(strip=True)) if len(cells) > 9 else None,
                'professional2': self._parse_score(cells[10].get_text(strip=True)) if len(cells) > 10 else None
            }
        except Exception as e:
            print(f'解析統測科系失敗: {e}')
            return None
    
    def _save_tve_data(self, school_data, year, category):
        """儲存統測資料"""
        # 取得或建立學校
        school = School.query.filter_by(name=school_data['school_name']).first()
        if not school:
            school = School(
                code=self._generate_code(school_data['school_name']),
                name=school_data['school_name'],
                school_type=self._determine_school_type(school_data['school_name'])
            )
            db.session.add(school)
            db.session.flush()
        
        for dept_data in school_data.get('departments', []):
            # 取得或建立科系
            department = Department.query.filter_by(
                school_id=school.id,
                name=dept_data['name']
            ).first()
            
            if not department:
                department = Department(
                    code=dept_data.get('code') or self._generate_code(dept_data['name']),
                    name=dept_data['name'],
                    school_id=school.id,
                    exam_type=ExamType.TVE,
                    admission_type='統測分發',
                    quota=dept_data.get('quota')
                )
                db.session.add(department)
                db.session.flush()
            
            # 儲存歷年分數
            score = HistoricalScore.query.filter_by(
                department_id=department.id,
                year=year,
                exam_type=ExamType.TVE
            ).first()
            
            if not score:
                score = HistoricalScore(
                    department_id=department.id,
                    year=year,
                    exam_type=ExamType.TVE,
                    admission_type='統測分發'
                )
                db.session.add(score)
            
            # 更新分數
            score.min_score = dept_data.get('min_score')
            score.avg_score = dept_data.get('avg_score')
            score.chinese_tve = dept_data.get('chinese')
            score.english_tve = dept_data.get('english')
            score.math_tve = dept_data.get('math')
            score.professional1 = dept_data.get('professional1')
            score.professional2 = dept_data.get('professional2')
            score.admitted = dept_data.get('admitted')
        
        db.session.commit()
    
    def _determine_school_type(self, name):
        """判斷學校類型"""
        if '科技大學' in name:
            return SchoolType.TECH_UNIVERSITY
        elif '技術學院' in name:
            return SchoolType.TECH_COLLEGE
        elif '專科' in name:
            return SchoolType.JUNIOR_COLLEGE
        else:
            return SchoolType.TECH_UNIVERSITY
    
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


# -*- coding: utf-8 -*-
"""
爬蟲服務模組
"""
from app.services.scraper.base import BaseScraper
from app.services.scraper.university_tw import UniversityTWScraper
from app.services.scraper.caac import CAACscraper
from app.services.scraper.techadmi import TechadmiScraper


class ScraperService:
    """爬蟲服務"""
    
    def __init__(self):
        self.scrapers = {
            'university_tw': UniversityTWScraper(),
            'caac': CAACscraper(),
            'techadmi': TechadmiScraper()
        }
    
    def scrape(self, source, year=None, exam_type=None):
        """執行爬蟲
        
        Args:
            source: 資料來源 (university_tw, caac, techadmi)
            year: 學年度
            exam_type: 考試類型 (gsat, tve, cap)
        
        Returns:
            爬取的資料筆數
        """
        if source not in self.scrapers:
            raise ValueError(f'不支援的資料來源: {source}')
        
        scraper = self.scrapers[source]
        return scraper.scrape(year=year, exam_type=exam_type)
    
    def scrape_all(self, year=None):
        """爬取所有來源"""
        total = 0
        for source, scraper in self.scrapers.items():
            try:
                count = scraper.scrape(year=year)
                total += count
            except Exception as e:
                print(f'爬取 {source} 失敗: {e}')
        return total


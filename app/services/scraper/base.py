# -*- coding: utf-8 -*-
"""
爬蟲基類
"""
import time
import random
import requests
from abc import ABC, abstractmethod
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


class BaseScraper(ABC):
    """爬蟲基類"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.driver = None
    
    def get_page(self, url, use_selenium=False):
        """取得網頁內容
        
        Args:
            url: 網址
            use_selenium: 是否使用 Selenium
        
        Returns:
            BeautifulSoup 物件
        """
        if use_selenium:
            return self._get_page_selenium(url)
        return self._get_page_requests(url)
    
    def _get_page_requests(self, url):
        """使用 requests 取得網頁"""
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            return BeautifulSoup(response.text, 'lxml')
        except Exception as e:
            print(f'請求失敗: {url}, 錯誤: {e}')
            return None
    
    def _get_page_selenium(self, url):
        """使用 Selenium 取得網頁"""
        if not self.driver:
            self._init_driver()
        
        try:
            self.driver.get(url)
            time.sleep(random.uniform(1, 3))  # 隨機延遲
            return BeautifulSoup(self.driver.page_source, 'lxml')
        except Exception as e:
            print(f'Selenium 請求失敗: {url}, 錯誤: {e}')
            return None
    
    def _init_driver(self):
        """初始化 Selenium WebDriver"""
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
    
    def close(self):
        """關閉資源"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def delay(self, min_sec=1, max_sec=3):
        """隨機延遲，避免被封鎖"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    @abstractmethod
    def scrape(self, year=None, exam_type=None):
        """執行爬蟲
        
        Args:
            year: 學年度
            exam_type: 考試類型
        
        Returns:
            爬取的資料筆數
        """
        pass
    
    def __del__(self):
        self.close()


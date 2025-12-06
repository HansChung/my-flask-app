# -*- coding: utf-8 -*-
"""
PDF 報告生成器
使用 WeasyPrint 生成 PDF 報告
"""
import os
from datetime import datetime
from io import BytesIO
from flask import render_template_string
from weasyprint import HTML, CSS
from app.models.school import ExamType
from app.models.prediction import PredictionCategory


class PDFGenerator:
    """PDF 報告生成器"""
    
    def __init__(self):
        self.css = self._get_default_css()
    
    def generate_report(self, user, prediction):
        """生成個人預測報告
        
        Args:
            user: User 物件
            prediction: Prediction 物件
        
        Returns:
            PDF 檔案內容 (bytes)
        """
        # 取得預測結果
        results = prediction.results.order_by('rank').all()
        score = prediction.score
        
        # 建立 HTML 內容
        html_content = self._build_report_html(user, prediction, score, results)
        
        # 生成 PDF
        html = HTML(string=html_content)
        pdf = html.write_pdf(stylesheets=[CSS(string=self.css)])
        
        return pdf
    
    def generate_class_report(self, cls):
        """生成班級報告
        
        Args:
            cls: Class 物件
        
        Returns:
            PDF 檔案內容 (bytes)
        """
        students = cls.students.all()
        
        # 建立 HTML 內容
        html_content = self._build_class_report_html(cls, students)
        
        # 生成 PDF
        html = HTML(string=html_content)
        pdf = html.write_pdf(stylesheets=[CSS(string=self.css)])
        
        return pdf
    
    def _build_report_html(self, user, prediction, score, results):
        """建立個人報告 HTML"""
        exam_type_name = self._get_exam_type_name(score.exam_type)
        
        # 分類結果
        safe_results = [r for r in results if r.category == PredictionCategory.SAFE]
        match_results = [r for r in results if r.category == PredictionCategory.MATCH]
        reach_results = [r for r in results if r.category == PredictionCategory.REACH]
        dream_results = [r for r in results if r.category == PredictionCategory.DREAM]
        
        html = f"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <title>落點預測報告 - {user.name}</title>
</head>
<body>
    <div class="report-container">
        <header>
            <h1>📊 {exam_type_name}落點預測報告</h1>
            <div class="report-info">
                <p><strong>學生姓名：</strong>{user.name}</p>
                <p><strong>學號：</strong>{user.student_id or '未填寫'}</p>
                <p><strong>報告日期：</strong>{datetime.now().strftime('%Y/%m/%d %H:%M')}</p>
            </div>
        </header>
        
        <section class="score-section">
            <h2>📝 成績資訊</h2>
            {self._build_score_table(score)}
        </section>
        
        <section class="prediction-section">
            <h2>🎯 落點預測結果</h2>
            
            <div class="category-block safe">
                <h3>✅ 安全志願（錄取機率 > 70%）</h3>
                {self._build_results_table(safe_results) if safe_results else '<p class="no-data">無符合條件的志願</p>'}
            </div>
            
            <div class="category-block match">
                <h3>🎯 落點志願（錄取機率 50-70%）</h3>
                {self._build_results_table(match_results) if match_results else '<p class="no-data">無符合條件的志願</p>'}
            </div>
            
            <div class="category-block reach">
                <h3>🚀 挑戰志願（錄取機率 30-50%）</h3>
                {self._build_results_table(reach_results[:10]) if reach_results else '<p class="no-data">無符合條件的志願</p>'}
            </div>
            
            <div class="category-block dream">
                <h3>⭐ 夢幻志願（錄取機率 < 30%）</h3>
                {self._build_results_table(dream_results[:5]) if dream_results else '<p class="no-data">無符合條件的志願</p>'}
            </div>
        </section>
        
        <section class="suggestion-section">
            <h2>💡 AI 選填建議</h2>
            <div class="suggestion-content">
                {self._format_suggestion(prediction.ai_suggestion) if prediction.ai_suggestion else '<p>建議生成中，請稍後...</p>'}
            </div>
        </section>
        
        <footer>
            <p>本報告由落點預測系統自動生成，僅供參考。</p>
            <p>實際錄取結果以各校放榜為準。</p>
        </footer>
    </div>
</body>
</html>
"""
        return html
    
    def _build_class_report_html(self, cls, students):
        """建立班級報告 HTML"""
        html = f"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <title>班級報告 - {cls.name}</title>
</head>
<body>
    <div class="report-container">
        <header>
            <h1>📊 班級落點預測報告</h1>
            <div class="report-info">
                <p><strong>班級：</strong>{cls.name}</p>
                <p><strong>學年度：</strong>{cls.school_year}</p>
                <p><strong>年級：</strong>{cls.grade}</p>
                <p><strong>學生人數：</strong>{len(students)} 人</p>
                <p><strong>報告日期：</strong>{datetime.now().strftime('%Y/%m/%d %H:%M')}</p>
            </div>
        </header>
        
        <section class="summary-section">
            <h2>📈 班級統計</h2>
            {self._build_class_summary(students)}
        </section>
        
        <section class="students-section">
            <h2>👥 學生列表</h2>
            {self._build_students_table(students)}
        </section>
        
        <footer>
            <p>本報告由落點預測系統自動生成，僅供參考。</p>
        </footer>
    </div>
</body>
</html>
"""
        return html
    
    def _build_score_table(self, score):
        """建立成績表格"""
        if score.exam_type == ExamType.GSAT:
            total = score.calculate_gsat_total() or 0
            return f"""
<table class="score-table">
    <tr>
        <th>科目</th>
        <th>國文</th>
        <th>英文</th>
        <th>數學A</th>
        <th>數學B</th>
        <th>自然</th>
        <th>社會</th>
        <th>總級分</th>
    </tr>
    <tr>
        <td>級分</td>
        <td>{score.chinese or '-'}</td>
        <td>{score.english or '-'}</td>
        <td>{score.math_a or '-'}</td>
        <td>{score.math_b or '-'}</td>
        <td>{score.science or '-'}</td>
        <td>{score.social or '-'}</td>
        <td><strong>{total}</strong></td>
    </tr>
</table>
"""
        elif score.exam_type == ExamType.TVE:
            total = score.calculate_tve_total() or 0
            return f"""
<table class="score-table">
    <tr>
        <th>科目</th>
        <th>國文</th>
        <th>英文</th>
        <th>數學</th>
        <th>專一</th>
        <th>專二</th>
        <th>加權總分</th>
    </tr>
    <tr>
        <td>分數</td>
        <td>{score.chinese_tve or '-'}</td>
        <td>{score.english_tve or '-'}</td>
        <td>{score.math_tve or '-'}</td>
        <td>{score.professional1 or '-'}</td>
        <td>{score.professional2 or '-'}</td>
        <td><strong>{total}</strong></td>
    </tr>
</table>
<p><strong>統測群類：</strong>{score.tve_category or '未指定'}</p>
"""
        elif score.exam_type == ExamType.CAP:
            return f"""
<table class="score-table">
    <tr>
        <th>科目</th>
        <th>國文</th>
        <th>英文</th>
        <th>數學</th>
        <th>自然</th>
        <th>社會</th>
        <th>作文</th>
    </tr>
    <tr>
        <td>等級/級分</td>
        <td>{score.cap_chinese or '-'}</td>
        <td>{score.cap_english or '-'}</td>
        <td>{score.cap_math or '-'}</td>
        <td>{score.cap_science or '-'}</td>
        <td>{score.cap_social or '-'}</td>
        <td>{score.cap_composition or '-'}</td>
    </tr>
</table>
"""
        return '<p>成績資料不完整</p>'
    
    def _build_results_table(self, results):
        """建立預測結果表格"""
        if not results:
            return '<p class="no-data">無資料</p>'
        
        rows = ''
        for r in results[:15]:  # 最多顯示 15 筆
            dept = r.department
            school_name = dept.school.name if dept and dept.school else '未知'
            dept_name = dept.name if dept else '未知'
            prob = r.probability * 100
            diff = f'{r.score_diff:+.1f}' if r.score_diff is not None else '-'
            
            rows += f"""
<tr>
    <td>{r.rank}</td>
    <td>{school_name}</td>
    <td>{dept_name}</td>
    <td>{prob:.1f}%</td>
    <td>{diff}</td>
</tr>
"""
        
        return f"""
<table class="results-table">
    <tr>
        <th>排名</th>
        <th>學校</th>
        <th>科系</th>
        <th>錄取機率</th>
        <th>分數差距</th>
    </tr>
    {rows}
</table>
"""
    
    def _build_class_summary(self, students):
        """建立班級統計"""
        # 這裡可以加入更多統計分析
        return f"""
<table class="summary-table">
    <tr>
        <th>項目</th>
        <th>數值</th>
    </tr>
    <tr>
        <td>總人數</td>
        <td>{len(students)} 人</td>
    </tr>
    <tr>
        <td>已完成預測</td>
        <td>{sum(1 for s in students if s.predictions.count() > 0)} 人</td>
    </tr>
    <tr>
        <td>已輸入成績</td>
        <td>{sum(1 for s in students if s.scores.count() > 0)} 人</td>
    </tr>
</table>
"""
    
    def _build_students_table(self, students):
        """建立學生列表表格"""
        rows = ''
        for s in students:
            latest_pred = s.predictions.order_by(None).first()
            latest_score = s.scores.order_by(None).first()
            
            rows += f"""
<tr>
    <td>{s.student_id or '-'}</td>
    <td>{s.name}</td>
    <td>{'有' if latest_score else '無'}</td>
    <td>{'有' if latest_pred else '無'}</td>
</tr>
"""
        
        return f"""
<table class="students-table">
    <tr>
        <th>學號</th>
        <th>姓名</th>
        <th>成績</th>
        <th>預測</th>
    </tr>
    {rows}
</table>
"""
    
    def _format_suggestion(self, suggestion):
        """格式化建議內容"""
        if not suggestion:
            return ''
        
        # 將 Markdown 標題轉換為 HTML
        lines = suggestion.split('\n')
        formatted = []
        
        for line in lines:
            if line.startswith('### '):
                formatted.append(f'<h4>{line[4:]}</h4>')
            elif line.startswith('## '):
                formatted.append(f'<h3>{line[3:]}</h3>')
            elif line.startswith('# '):
                formatted.append(f'<h2>{line[2:]}</h2>')
            elif line.startswith('- '):
                formatted.append(f'<li>{line[2:]}</li>')
            elif line.startswith('**') and line.endswith('**'):
                formatted.append(f'<p><strong>{line[2:-2]}</strong></p>')
            elif line.strip():
                formatted.append(f'<p>{line}</p>')
        
        return '\n'.join(formatted)
    
    def _get_exam_type_name(self, exam_type):
        """取得考試類型名稱"""
        names = {
            ExamType.GSAT: '學測',
            ExamType.AST: '分科測驗',
            ExamType.TVE: '統測',
            ExamType.CAP: '會考'
        }
        return names.get(exam_type, '考試')
    
    def _get_default_css(self):
        """取得預設 CSS 樣式"""
        return """
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&display=swap');

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Noto Sans TC', sans-serif;
    font-size: 12pt;
    line-height: 1.6;
    color: #333;
    background: #fff;
}

.report-container {
    max-width: 210mm;
    margin: 0 auto;
    padding: 20mm;
}

header {
    text-align: center;
    margin-bottom: 30px;
    padding-bottom: 20px;
    border-bottom: 2px solid #3498db;
}

header h1 {
    font-size: 24pt;
    color: #2c3e50;
    margin-bottom: 15px;
}

.report-info {
    text-align: left;
    background: #f8f9fa;
    padding: 15px;
    border-radius: 8px;
}

.report-info p {
    margin: 5px 0;
}

section {
    margin-bottom: 25px;
}

h2 {
    font-size: 16pt;
    color: #2c3e50;
    margin-bottom: 15px;
    padding-bottom: 8px;
    border-bottom: 1px solid #ddd;
}

h3 {
    font-size: 14pt;
    color: #34495e;
    margin-bottom: 10px;
}

h4 {
    font-size: 12pt;
    color: #555;
    margin-bottom: 8px;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 15px;
}

th, td {
    border: 1px solid #ddd;
    padding: 10px;
    text-align: center;
}

th {
    background: #3498db;
    color: white;
    font-weight: 500;
}

tr:nth-child(even) {
    background: #f8f9fa;
}

.score-table th {
    background: #2ecc71;
}

.results-table th {
    background: #9b59b6;
}

.category-block {
    margin-bottom: 20px;
    padding: 15px;
    border-radius: 8px;
}

.category-block.safe {
    background: #e8f5e9;
    border-left: 4px solid #4caf50;
}

.category-block.match {
    background: #e3f2fd;
    border-left: 4px solid #2196f3;
}

.category-block.reach {
    background: #fff3e0;
    border-left: 4px solid #ff9800;
}

.category-block.dream {
    background: #fce4ec;
    border-left: 4px solid #e91e63;
}

.suggestion-content {
    background: #f5f5f5;
    padding: 20px;
    border-radius: 8px;
    line-height: 1.8;
}

.suggestion-content h3 {
    margin-top: 15px;
    color: #2c3e50;
}

.suggestion-content h4 {
    margin-top: 10px;
    color: #34495e;
}

.suggestion-content li {
    margin-left: 20px;
    margin-bottom: 5px;
}

.no-data {
    color: #999;
    font-style: italic;
    text-align: center;
    padding: 10px;
}

footer {
    margin-top: 30px;
    padding-top: 15px;
    border-top: 1px solid #ddd;
    text-align: center;
    color: #666;
    font-size: 10pt;
}

@page {
    size: A4;
    margin: 15mm;
}

@media print {
    .report-container {
        padding: 0;
    }
    
    .category-block {
        page-break-inside: avoid;
    }
}
"""


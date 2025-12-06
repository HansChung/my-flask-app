"""
預測報告生成模組
生成 PDF 格式的詳細預測報告
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import datetime
import io
import logging

logger = logging.getLogger(__name__)

try:
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("reportlab 未安裝，PDF 報告功能將無法使用")


class ReportGenerator:
    """報告生成器"""
    
    @staticmethod
    def generate_prediction_report(student_name: str, student_score: float,
                                   predictions: list, exam_year: int,
                                   exam_type: str, output_path: str = None) -> bytes:
        """
        生成預測報告 PDF
        
        Args:
            student_name: 學生姓名
            student_score: 學生分數
            predictions: 預測結果列表
            exam_year: 考試年度
            exam_type: 考試類型
            output_path: 輸出檔案路徑（如果為 None，返回 bytes）
            
        Returns:
            bytes: PDF 檔案內容
        """
        if not REPORTLAB_AVAILABLE:
            raise ImportError("reportlab 未安裝，無法生成 PDF")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer if output_path is None else output_path,
                               pagesize=A4,
                               rightMargin=2*cm,
                               leftMargin=2*cm,
                               topMargin=2*cm,
                               bottomMargin=2*cm)
        
        story = []
        styles = getSampleStyleSheet()
        
        # 標題樣式
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#007bff'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # 標題
        story.append(Paragraph(f"{exam_type}落點預測報告", title_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 基本資訊
        info_data = [
            ['學生姓名', student_name],
            ['預測分數', f"{student_score:.1f}"],
            ['對照年度', f"{exam_year}年"],
            ['考試類型', exam_type],
            ['報告日期', datetime.now().strftime('%Y年%m月%d日')]
        ]
        
        info_table = Table(info_data, colWidths=[4*cm, 8*cm])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 1*cm))
        
        # 統計摘要
        safe_count = sum(1 for p in predictions if p.get('prediction_type') == '安全')
        stable_count = sum(1 for p in predictions if p.get('prediction_type') == '穩妥')
        challenge_count = sum(1 for p in predictions if p.get('prediction_type') == '衝刺')
        
        summary_data = [
            ['預測類型', '數量'],
            ['安全區（錄取機率 > 85%）', str(safe_count)],
            ['穩妥區（錄取機率 60-85%）', str(stable_count)],
            ['衝刺區（錄取機率 30-60%）', str(challenge_count)],
            ['總計', str(len(predictions))]
        ]
        
        summary_table = Table(summary_data, colWidths=[10*cm, 2*cm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#007bff')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        
        story.append(Paragraph("統計摘要", styles['Heading2']))
        story.append(summary_table)
        story.append(Spacer(1, 1*cm))
        
        # 詳細預測結果（分頁顯示，每頁最多10個）
        story.append(Paragraph("詳細預測結果", styles['Heading2']))
        story.append(Spacer(1, 0.5*cm))
        
        # 分類顯示
        categories = [
            ('安全區系所', [p for p in predictions if p.get('prediction_type') == '安全'][:10]),
            ('穩妥區系所', [p for p in predictions if p.get('prediction_type') == '穩妥'][:10]),
            ('衝刺區系所', [p for p in predictions if p.get('prediction_type') == '衝刺'][:10])
        ]
        
        for category_name, category_predictions in categories:
            if not category_predictions:
                continue
            
            story.append(Paragraph(category_name, styles['Heading3']))
            story.append(Spacer(1, 0.3*cm))
            
            # 建立表格
            table_data = [['系所名稱', '錄取機率', '最低分', '中位數', '最高分']]
            
            for pred in category_predictions:
                score_info = pred.get('score_info', {})
                table_data.append([
                    pred.get('department_name', '')[:30],  # 限制長度
                    f"{(pred.get('probability', 0) * 100):.1f}%",
                    f"{score_info.get('min_score', 0):.1f}",
                    f"{score_info.get('percentile_50', 0):.1f}",
                    f"{score_info.get('max_score', 0):.1f}"
                ])
            
            pred_table = Table(table_data, colWidths=[6*cm, 2*cm, 2*cm, 2*cm, 2*cm])
            pred_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6c757d')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
            ]))
            
            story.append(pred_table)
            story.append(Spacer(1, 0.5*cm))
        
        # 注意事項
        story.append(PageBreak())
        story.append(Paragraph("注意事項", styles['Heading2']))
        
        notes = [
            "本報告僅供參考，實際錄取結果可能因多種因素而不同",
            "預測準確度取決於資料的完整性和準確性",
            "建議結合多次模擬考成績進行綜合評估",
            "每年考試難度和錄取分數可能變化",
            "請以官方公布的錄取結果為準"
        ]
        
        for note in notes:
            story.append(Paragraph(f"• {note}", styles['Normal']))
            story.append(Spacer(1, 0.2*cm))
        
        # 生成 PDF
        doc.build(story)
        
        if output_path is None:
            buffer.seek(0)
            return buffer.getvalue()
        
        return None
    
    @staticmethod
    def generate_comparison_report(comparison_data: dict, student_score: float,
                                  output_path: str = None) -> bytes:
        """
        生成校系比較報告
        
        Args:
            comparison_data: 比較資料
            student_score: 學生分數
            output_path: 輸出檔案路徑
            
        Returns:
            bytes: PDF 檔案內容
        """
        if not REPORTLAB_AVAILABLE:
            raise ImportError("reportlab 未安裝，無法生成 PDF")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer if output_path is None else output_path,
                               pagesize=A4)
        
        story = []
        styles = getSampleStyleSheet()
        
        story.append(Paragraph("校系比較報告", styles['Heading1']))
        story.append(Spacer(1, 1*cm))
        
        # 比較表格
        table_data = [['系所名稱', '最低分', '25%', '中位數', '75%', '最高分']]
        
        for dept in comparison_data.get('departments', []):
            table_data.append([
                dept.get('department_name', '')[:25],
                f"{dept.get('min_score', 0):.1f}",
                f"{dept.get('percentile_25', 0):.1f}",
                f"{dept.get('percentile_50', 0):.1f}",
                f"{dept.get('percentile_75', 0):.1f}",
                f"{dept.get('max_score', 0):.1f}"
            ])
        
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(table)
        doc.build(story)
        
        if output_path is None:
            buffer.seek(0)
            return buffer.getvalue()
        
        return None

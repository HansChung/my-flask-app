"""
初始化落點預測系統的資料庫
建立必要的資料表並匯入範例資料
"""
from app import create_app
from models import db
from models.prediction_models import (
    ExamYear, Department, AdmissionScore, 
    ScoreConversion, MockExamScore, StudentPrediction
)
try:
    from verification_models import AdmissionResult
except ImportError:
    AdmissionResult = None

try:
    from notification_models import Notification
except ImportError:
    Notification = None

def init_prediction_database():
    """初始化預測系統資料庫"""
    app = create_app()
    
    with app.app_context():
        # 建立所有資料表
        db.create_all()
        print("✓ 資料表已建立")
        
        # 檢查是否已有資料
        if ExamYear.query.count() > 0:
            print("資料庫已有資料，跳過初始化")
            return
        
        # 建立範例考試年度
        exam_year_2023 = ExamYear(
            exam_type='學測',
            year=2023,
            total_students=120000
        )
        exam_year_2024 = ExamYear(
            exam_type='學測',
            year=2024,
            total_students=120000
        )
        
        db.session.add(exam_year_2023)
        db.session.add(exam_year_2024)
        db.session.commit()
        print("✓ 考試年度資料已建立")
        
        # 建立範例系所（這裡只建立幾個範例）
        departments_data = [
            {
                'university_name': '國立台灣大學',
                'department_name': '資訊工程學系',
                'exam_type': '學測',
                'group_type': '第二類組',
                'location': '台北'
            },
            {
                'university_name': '國立台灣大學',
                'department_name': '電機工程學系',
                'exam_type': '學測',
                'group_type': '第二類組',
                'location': '台北'
            },
            {
                'university_name': '國立清華大學',
                'department_name': '資訊工程學系',
                'exam_type': '學測',
                'group_type': '第二類組',
                'location': '新竹'
            },
            {
                'university_name': '國立成功大學',
                'department_name': '資訊工程學系',
                'exam_type': '學測',
                'group_type': '第二類組',
                'location': '台南'
            },
            {
                'university_name': '淡江大學',
                'department_name': '資訊工程學系',
                'exam_type': '學測',
                'group_type': '第二類組',
                'location': '新北'
            },
        ]
        
        departments = []
        for dept_data in departments_data:
            dept = Department(**dept_data)
            departments.append(dept)
            db.session.add(dept)
        
        db.session.commit()
        print(f"✓ 已建立 {len(departments)} 個範例系所")
        
        # 建立範例錄取分數（這裡使用假設資料）
        # 實際使用時應該匯入真實的歷年資料
        for dept in departments:
            # 2023年錄取分數
            score_2023 = AdmissionScore(
                department_id=dept.id,
                exam_year_id=exam_year_2023.id,
                min_score=50,
                max_score=60,
                avg_score=55,
                percentile_25=52,
                percentile_50=55,
                percentile_75=58,
                admission_count=50
            )
            db.session.add(score_2023)
            
            # 2024年錄取分數（假設略高）
            score_2024 = AdmissionScore(
                department_id=dept.id,
                exam_year_id=exam_year_2024.id,
                min_score=51,
                max_score=60,
                avg_score=56,
                percentile_25=53,
                percentile_50=56,
                percentile_75=59,
                admission_count=50
            )
            db.session.add(score_2024)
        
        db.session.commit()
        print("✓ 範例錄取分數資料已建立")
        
        # 建立分數轉換規則（範例）
        # 實際使用時應該匯入真實的轉換表
        conversion_data = []
        for level in range(1, 16):  # 學測級分 1-15
            for subject in ['國文', '英文', '數學', '社會', '自然']:
                # 假設的轉換規則（實際應該使用真實資料）
                raw_score = level * 4  # 簡化假設
                percentile = (level / 15) * 100
                
                conv = ScoreConversion(
                    exam_type='學測',
                    year=2024,
                    subject=subject,
                    raw_score=raw_score,
                    level_score=level,
                    percentile=percentile
                )
                conversion_data.append(conv)
                db.session.add(conv)
        
        db.session.commit()
        print(f"✓ 已建立 {len(conversion_data)} 筆分數轉換規則")
        
        # 建立其他資料表（如果存在）
        if AdmissionResult:
            print("✓ 錄取結果驗證表已建立")
        if Notification:
            print("✓ 通知表已建立")
        
        print("\n資料庫初始化完成！")
        print("\n注意事項：")
        print("1. 範例資料僅供測試使用")
        print("2. 實際使用前請匯入真實的歷年錄取分數資料")
        print("3. 分數轉換規則應該根據實際考試資料建立")


if __name__ == '__main__':
    init_prediction_database()

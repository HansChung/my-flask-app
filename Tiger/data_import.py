"""
資料匯入工具
用於匯入歷年錄取分數資料
"""
import csv
import sys
from app import create_app
from models import db
from models.prediction_models import (
    ExamYear, Department, AdmissionScore, ScoreConversion
)


def import_departments_from_csv(csv_file_path):
    """
    從 CSV 檔案匯入系所資料
    
    CSV 格式：
    university_name,department_name,exam_type,group_type,location
    國立台灣大學,資訊工程學系,學測,第二類組,台北
    """
    app = create_app()
    
    with app.app_context():
        imported_count = 0
        skipped_count = 0
        
        with open(csv_file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                # 檢查是否已存在
                existing = Department.query.filter_by(
                    university_name=row['university_name'],
                    department_name=row['department_name'],
                    exam_type=row['exam_type']
                ).first()
                
                if existing:
                    skipped_count += 1
                    continue
                
                department = Department(
                    university_name=row['university_name'],
                    department_name=row['department_name'],
                    exam_type=row['exam_type'],
                    group_type=row.get('group_type', ''),
                    location=row.get('location', ''),
                    is_active=True
                )
                
                db.session.add(department)
                imported_count += 1
        
        db.session.commit()
        print(f"✓ 匯入 {imported_count} 個系所，跳過 {skipped_count} 個重複項目")


def import_admission_scores_from_csv(csv_file_path):
    """
    從 CSV 檔案匯入錄取分數資料
    
    CSV 格式：
    university_name,department_name,exam_type,year,min_score,max_score,avg_score,percentile_25,percentile_50,percentile_75,admission_count
    國立台灣大學,資訊工程學系,學測,2023,50,60,55,52,55,58,50
    """
    app = create_app()
    
    with app.app_context():
        imported_count = 0
        error_count = 0
        
        with open(csv_file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                try:
                    # 查詢系所
                    department = Department.query.filter_by(
                        university_name=row['university_name'],
                        department_name=row['department_name'],
                        exam_type=row['exam_type']
                    ).first()
                    
                    if not department:
                        print(f"⚠ 找不到系所: {row['university_name']} {row['department_name']}")
                        error_count += 1
                        continue
                    
                    # 查詢或建立考試年度
                    year = int(row['year'])
                    exam_year = ExamYear.query.filter_by(
                        exam_type=row['exam_type'],
                        year=year
                    ).first()
                    
                    if not exam_year:
                        exam_year = ExamYear(
                            exam_type=row['exam_type'],
                            year=year,
                            total_students=0
                        )
                        db.session.add(exam_year)
                        db.session.flush()
                    
                    # 檢查是否已存在
                    existing = AdmissionScore.query.filter_by(
                        department_id=department.id,
                        exam_year_id=exam_year.id
                    ).first()
                    
                    if existing:
                        # 更新現有記錄
                        existing.min_score = float(row.get('min_score', 0))
                        existing.max_score = float(row.get('max_score', 0))
                        existing.avg_score = float(row.get('avg_score', 0))
                        existing.percentile_25 = float(row.get('percentile_25', 0))
                        existing.percentile_50 = float(row.get('percentile_50', 0))
                        existing.percentile_75 = float(row.get('percentile_75', 0))
                        existing.admission_count = int(row.get('admission_count', 0))
                    else:
                        # 建立新記錄
                        admission_score = AdmissionScore(
                            department_id=department.id,
                            exam_year_id=exam_year.id,
                            min_score=float(row.get('min_score', 0)),
                            max_score=float(row.get('max_score', 0)),
                            avg_score=float(row.get('avg_score', 0)),
                            percentile_25=float(row.get('percentile_25', 0)),
                            percentile_50=float(row.get('percentile_50', 0)),
                            percentile_75=float(row.get('percentile_75', 0)),
                            admission_count=int(row.get('admission_count', 0))
                        )
                        db.session.add(admission_score)
                    
                    imported_count += 1
                    
                except Exception as e:
                    print(f"⚠ 處理資料時發生錯誤: {row} - {str(e)}")
                    error_count += 1
                    continue
        
        db.session.commit()
        print(f"✓ 匯入 {imported_count} 筆錄取分數資料，{error_count} 筆錯誤")


def import_score_conversion_from_csv(csv_file_path):
    """
    從 CSV 檔案匯入分數轉換規則
    
    CSV 格式：
    exam_type,year,subject,raw_score,level_score,percentile
    學測,2024,國文,60,15,95.0
    """
    app = create_app()
    
    with app.app_context():
        imported_count = 0
        
        with open(csv_file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                # 檢查是否已存在
                existing = ScoreConversion.query.filter_by(
                    exam_type=row['exam_type'],
                    year=int(row['year']),
                    subject=row['subject'],
                    raw_score=float(row['raw_score'])
                ).first()
                
                if existing:
                    continue
                
                conversion = ScoreConversion(
                    exam_type=row['exam_type'],
                    year=int(row['year']),
                    subject=row['subject'],
                    raw_score=float(row['raw_score']),
                    level_score=int(row.get('level_score', 0)) if row.get('level_score') else None,
                    percentile=float(row.get('percentile', 0)) if row.get('percentile') else None
                )
                
                db.session.add(conversion)
                imported_count += 1
        
        db.session.commit()
        print(f"✓ 匯入 {imported_count} 筆分數轉換規則")


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("使用方法:")
        print("  python data_import.py departments <csv_file>")
        print("  python data_import.py scores <csv_file>")
        print("  python data_import.py conversion <csv_file>")
        sys.exit(1)
    
    command = sys.argv[1]
    csv_file = sys.argv[2]
    
    if command == 'departments':
        import_departments_from_csv(csv_file)
    elif command == 'scores':
        import_admission_scores_from_csv(csv_file)
    elif command == 'conversion':
        import_score_conversion_from_csv(csv_file)
    else:
        print(f"未知的命令: {command}")
        sys.exit(1)

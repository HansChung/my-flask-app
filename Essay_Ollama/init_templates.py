from app import app, db, Template

# 範文資料
templates_data = [
    {
        'title': '我的家人',
        'content': '我的家庭是一個溫暖的避風港...',
        'level': 'elementary',
        'category': 'narrative',
        'score': 95,
        'analysis': '這篇文章結構完整，描寫細膩...'
    },
    {
        'title': '環保與生活',
        'content': '近年來，環境保護議題日益受到重視...',
        'level': 'junior',
        'category': 'argumentative',
        'score': 92,
        'analysis': '本文論述清晰，論點具說服力...'
    },
    # 可以繼續添加更多範文
]

def init_templates():
    with app.app_context():
        # 清空現有範文
        Template.query.delete()
        
        # 新增範文
        for template_data in templates_data:
            template = Template(**template_data)
            db.session.add(template)
        
        db.session.commit()

if __name__ == '__main__':
    init_templates() 
import os

class Config:
    SECRET_KEY = 'your-secret-key'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///your_database.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = True
    # 其他配置...

    # Azure OpenAI 配置
    AZURE_OPENAI_ENDPOINT = 'https://aoai.az.tku.edu.tw/api/Chat/completions'
    AZURE_OPENAI_KEY = 'B4455261-8BD0-4B75-B3FA-C5F6B47FCA8A'
    AZURE_OPENAI_DEPLOYMENT = 'gpt-4o'

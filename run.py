#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
落點預測系統啟動檔案
"""
from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)


from PIL import Image

# 創建一個 1x1 的透明圖片
img = Image.new('RGBA', (1, 1), (0, 0, 0, 0))

# 保存為 PNG
img.save('static/favicon.png')

print("Favicon created successfully in the 'static' folder.")
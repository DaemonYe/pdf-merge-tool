from flask import Flask, render_template, request, send_file, flash, redirect, url_for
import PyPDF2
import os
import uuid
from werkzeug.utils import secure_filename

# 初始化 Flask 应用
app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # 用于 flash 消息加密，随便设个字符串

# 配置文件上传路径和允许的文件类型
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'pdf'}

# 如果文件夹不存在，自动创建
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 限制上传文件总大小为 50MB


# 检查文件扩展名是否合法
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# 主页路由：GET 显示页面，POST 处理合并请求
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # 1. 获取用户上传的所有 PDF 文件
        uploaded_files = request.files.getlist("pdfs")
        
        # 2. 验证是否上传了文件
        if not uploaded_files or uploaded_files[0].filename == '':
            flash('请至少上传一个PDF文件！', 'error')
            return redirect(url_for('index'))
        
        # 3. 验证文件格式
        for file in uploaded_files:
            if not allowed_file(file.filename):
                flash(f'文件 {file.filename} 不是PDF格式！', 'error')
                return redirect(url_for('index'))
        
        # 4. 创建 PDF 合并器对象
        merger = PyPDF2.PdfMerger()
        
        try:
            # 5. 逐个添加上传的 PDF 到合并器
            for file in uploaded_files:
                # 直接从内存流读取，不保存到磁盘（更快、更安全）
                merger.append(file.stream)
            
            # 6. 生成唯一的输出文件名
            output_filename = f"merged_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
            
            # 7. 写入合并后的 PDF 文件
            merger.write(output_path)
            merger.close()
            
            # 8. 返回文件供用户下载
            return send_file(
                output_path,
                as_attachment=True,
                download_name='合并后的文件.pdf',  # 下载时显示的文件名
                mimetype='application/pdf'
            )
        
        except Exception as e:
            # 处理可能的错误（文件损坏、格式问题等）
            flash(f'合并失败：{str(e)}', 'error')
            return redirect(url_for('index'))
    
    # GET 请求：直接显示上传页面
    return render_template('index.html')

# 【可选】定期清理临时文件的辅助函数
def cleanup_old_files(folder, max_age_seconds=3600):
    """删除超过指定时间的文件（默认1小时）"""
    import time
    now = time.time()
    for filename in os.listdir(folder):
        filepath = os.path.join(folder, filename)
        if os.path.isfile(filepath):
            if now - os.path.getmtime(filepath) > max_age_seconds:
                os.remove(filepath)


# 启动 Flask 应用
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))


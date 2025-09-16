from functools import wraps
from flask import request, jsonify, session, redirect, url_for, render_template

from werkzeug.security import check_password_hash, generate_password_hash

# 添加默认用户
USERS = {
    'admin': generate_password_hash('admin123')
}

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            if request.accept_mimetypes.best == 'application/json':
                return jsonify({'status': 'error', 'message': '需要登录'}), 401
            return redirect(url_for('main.login'))  # 重定向到登录页面
        return f(*args, **kwargs)
    return decorated_function

def init_auth_routes(bp):
    @bp.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'GET':
            return render_template('login.html')
            
        if request.method == 'POST':
            data = request.get_json()
            username = data.get('username')
            password = data.get('password')
            
            if username in USERS and check_password_hash(USERS[username], password):
                session['logged_in'] = True
                session['username'] = username
                return jsonify({'status': 'success'})
            return jsonify({'status': 'error', 'message': '用户名或密码错误'}), 401

    @bp.route('/logout')
    def logout():
        session.pop('logged_in', None)
        session.pop('username', None)
        return redirect(url_for('main.login'))
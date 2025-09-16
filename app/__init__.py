from flask import Flask
from flask_apscheduler import APScheduler
from app.models.init import init_db

scheduler = APScheduler()

def create_app():
    app = Flask(__name__)
    
    # 添加 session 密钥
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    
    # 初始化数据库
    init_db()
    
    # 基础配置
    app.config.update(
        SCHEDULER_API_ENABLED=True,
        SCHEDULER_TIMEZONE="Asia/Shanghai"
    )
    
    app.config['SCHEDULER_MAX_INSTANCES'] = 3  # 设置最大并发任务数
    # 配置调度器任务
    app.config['SCHEDULER_JOBS'] = [
        {
            'id': 'sitemap_task',
            'func': 'app.scheduleds.sitemap_task:scheduled_task',
            'trigger': 'interval',
            # 'hours': 1,
            'seconds': 30,
            'misfire_grace_time': 3600,
            'max_instances': 1
        },
        # {
        #     'id': 'get_game_resource_task',
        #     'func': 'app.scheduleds.game_resource_task:scheduled_task',
        #     'trigger': 'interval',
        #     # 'hours': 12,
        #     'seconds': 10,
        #     'misfire_grace_time': 3600,
        #     'max_instances': 1
        # }
    ]
    
    # 初始化调度器
    print('初始化调度器')
    scheduler.init_app(app)
    scheduler.start()
    
    # 注册路由
    from app.routes import bp
    from app.auth import init_auth_routes
    
    init_auth_routes(bp)
    app.register_blueprint(bp)
    
    return app

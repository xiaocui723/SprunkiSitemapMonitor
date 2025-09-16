from flask import Blueprint, current_app, jsonify, render_template, request
from flask_apscheduler import APScheduler
from app.task_manager import task_manager
from app.auth import login_required
from app.game_resource import get_incrediboxsprunki_org_game_resource, save_game_resource
from app.monitor import task_monitor
from app.scheduleds.sitemap_task import scheduled_task
from app.models.task_history_model import get_task_history
from app.config_manager import ConfigManager
from app.logger import logger

bp = Blueprint('main', __name__)

@bp.route('/health')
def health_check():
    """健康检查接口"""
    return jsonify({
        "status": "ok",
        "task_status": task_manager.get_all_task_statuses()
    })

@bp.route('/run-task')
@login_required
def run_task():
    """手动触发任务接口"""
    task_status = task_manager.get_task_status("sitemap_collect_task")
    if task_status.is_running:
        return jsonify({
            "status": "error",
            "message": "Task is already running",
            "task_status": task_status.get_status()
        }), 409
    
    try:
        task_monitor.start_monitoring()
        scheduled_task()
        task_monitor.stop_monitoring()
        return jsonify({
            "status": "success",
            "task_status": task_status.get_status(),
            "metrics": task_monitor.get_metrics()
        })
    except Exception as e:
        task_monitor.stop_monitoring()
        # 输出错误堆栈
        logger.error(f"Error in run_task: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e),
            "task_status": task_status.get_status(),
            "metrics": task_monitor.get_metrics()
        }), 500

@bp.route('/task-status')
def get_task_status():
    """获取任务状态接口"""
    return jsonify(task_manager.get_all_task_statuses())

@bp.route('/')
@login_required
def index():
    """Web界面首页"""
    config = ConfigManager.get_config()
    task_history = get_task_history(limit=10)
    return render_template('index.html',
                         task_status=task_manager.get_all_task_statuses(),
                         task_history=task_history,
                         sites=config['sites'],
                         metrics=task_monitor.get_metrics())

@bp.route('/config/site', methods=['POST'])
def add_site():
    """添加新站点"""
    try:
        data = request.get_json()
        ConfigManager.add_site(
            domain=data['domain'],
            sitemap_url=data['sitemap_url'],
            excluded_paths=data['excluded_paths']
        )
        return jsonify({"status": "success"})
    except Exception as e:
        logger.error(f"Error adding site: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 400

@bp.route('/config/site/<domain>', methods=['DELETE'])
def remove_site(domain):
    """删除站点"""
    try:
        if ConfigManager.remove_site(domain):
            return jsonify({"status": "success"})
        return jsonify({"status": "error", "message": "Site not found"}), 404
    except Exception as e:
        logger.error(f"Error removing site: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 400
    
@bp.route('/metrics')
@login_required
def get_metrics():
    """获取任务监控指标"""
    return jsonify(task_monitor.get_metrics())

@bp.route('/api/status')
@login_required
def api_status():
    status = task_manager.get_all_task_statuses()
    metrics = task_monitor.get_metrics()
    
    return jsonify({
        'task_status': status,
        'metrics': metrics
    })

@bp.route('/api/history')
@login_required
def api_history():
    return jsonify({
        'history': get_task_history()
    })
    
@bp.route('/api/game-resource')
# @login_required
def api_game_resource():
    """获取游戏资源"""
    url = request.args.get('url')
    if not url:
        return jsonify({"status": "error", "message": "缺少url参数"}), 400
        
    try:
        game_resource = get_incrediboxsprunki_org_game_resource(url)
        if not game_resource:
            return jsonify({"status": "error", "message": "未找到游戏资源"}), 404
        
        save_game_resource(game_resource)
            
        return jsonify({
            "status": "success",
            "data": game_resource
        })
        
    except Exception as e:
        # 输出错误堆栈
        logger.error(f"Error in api_game_resource: {str(e.with_traceback(None))}")
        return jsonify({
            "status": "error", 
            "message": f"获取游戏资源失败: {str(e)}"
        }), 500


from datetime import datetime
import json
from app.task_manager import task_manager
from app.game_resource import get_incrediboxsprunki_com_game_resource, get_incrediboxsprunki_org_game_resource, get_spunki_org_game_resource, save_game_resource
from app.models.task_history_model import save_task_history
from app.models.sitemap_urls_model import get_uncollected_url, mark_collected

def process_task():
    """处理任务"""
    site = get_uncollected_url()
    if site is None:
        return None
    
    url = site[1]
    domain = site[2]
    path = site[3]
    if url is None:
        raise Exception("url is None")
    
    if domain is None:
        raise Exception("domain is None")
    
    print('开始采集：', url)
    
    game_resource = None
    if domain == "sprunki.org":
        game_resource = get_spunki_org_game_resource(url)
    elif domain == "incrediboxsprunki.org":
        game_resource = get_incrediboxsprunki_org_game_resource(url)
    elif domain == "incrediboxsprunki.com":
        game_resource = get_incrediboxsprunki_com_game_resource(url)
    else:
        raise Exception("domain is not supported")
    
    if game_resource is None:
        raise Exception("game_resource is None")
    
    save_game_resource(game_resource)
    
    mark_collected(path)
    
    return game_resource

def scheduled_task():
    """定时任务函数"""
    task_status = task_manager.get_task_status("game_resource_task")
    if task_status.is_running:
        return
    
    start_time = datetime.now()
    task_status.start_task()
    
    try:
        results = process_task()
        task_status.complete_task(results)
        
        # 保存成功的历史记录
        if results is not None:
            save_task_history(
                start_time=start_time,
                end_time=datetime.now(),
                task_name="game_resource_task",
                status="success",
                details=json.dumps(results)
        )
    except Exception as e:
        error_msg = str(e)
        task_status.fail_task(error_msg)
        
        # 保存失败的历史记录
        save_task_history(
            start_time=start_time,
            end_time=datetime.now(),
            task_name="game_resource_task",
            status="error",
            error_message=error_msg
        )
        raise
    
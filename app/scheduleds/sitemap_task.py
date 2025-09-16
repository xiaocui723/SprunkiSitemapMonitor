from app import task_manager
from app.models.sitemap_urls_model import save_to_database
from app.task_manager import task_manager
from app.models.task_history_model import save_task_history
from datetime import datetime
import json 
import requests
import xml.etree.ElementTree as ET
from typing import List
from urllib.parse import urlparse
import os
import pathlib

def process_sites():
    """处理站点的核心逻辑"""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始加载配置文件...")
    config = load_config()
    results = []
    total_sites = len(config['sites'])
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 共发现 {total_sites} 个站点需要处理")
    
    for index, site in enumerate(config['sites'], 1):
        domain = site['domain']
        sitemap_url = site['sitemap_url']
        excluded_paths = set(site['excluded_paths'])
        
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 正在处理第 {index}/{total_sites} 个站点: {domain}")
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始下载 sitemap: {sitemap_url}")
        urls = download_sitemap(domain, sitemap_url)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 下载完成，获取到 {len(urls)} 个URL")
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始过滤URL...")
        urls = filter_urls(urls, excluded_paths)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 过滤后剩余 {len(urls)} 个URL")
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始保存到数据库...")
        index = save_to_database(urls)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 数据库保存完成，索引ID: {index}")
        
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始保存到JSON文件...")
        save_to_json(urls, domain)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] JSON文件保存完成")
        
        results.append({
            "domain": domain,
            "url_count": index,
            "sample_urls": urls[:5],
            "timestamp": datetime.now().isoformat()
        })
    
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 所有站点处理完成")
    return results

def scheduled_task():
    """定时任务函数"""
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始执行站点地图收集任务")
    task_status = task_manager.get_task_status("sitemap_collect_task")
    if task_status.is_running:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 任务已在运行中，跳过本次执行")
        return
    
    start_time = datetime.now()
    task_status.start_task()
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 任务状态已更新为运行中")
    
    try:
        results = process_sites()
        task_status.complete_task(results)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 任务执行成功，正在保存历史记录...")
        
        # 保存成功的历史记录
        save_task_history(
            start_time=start_time,
            end_time=datetime.now(),
            task_name="sitemap_collect_task",
            status="success",
            details=json.dumps(results)
        )
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 历史记录保存完成")
    except Exception as e:
        error_msg = str(e)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 任务执行失败: {error_msg}")
        task_status.fail_task(error_msg)
        
        # 保存失败的历史记录
        save_task_history(
            start_time=start_time,
            end_time=datetime.now(),
            task_name="sitemap_collect_task",
            status="error",
            error_message=error_msg
        )
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 错误历史记录已保存")
        raise
    


def download_sitemap(domain: str, url: str) -> List[str]:
    """下载并解析网站的 sitemap.xml 文件"""
    # 验证URL参数
    if not url:
        print("错误: URL不能为空")
        return []
    
    # 验证URL格式
    try:
        parsed_url = urlparse(url)
        if not all([parsed_url.scheme, parsed_url.netloc]):
            print("错误: 无效的URL格式")
            return []
        if not url.lower().endswith('.xml'):
            print("警告: URL可能不是sitemap XML文件")
    except ValueError as e:
        print(f"错误: URL格式无效 - {e}")
        return []

    # 创建保存目录
    today = datetime.now().strftime('%Y-%m-%d')
    save_dir = pathlib.Path('sitemap_downloads') / today
    save_dir.mkdir(parents=True, exist_ok=True)
    
    # 构建保存路径
    save_path = save_dir / f"{domain}.xml"
    
    # 如果今天已经下载过，直接读取本地文件
    if save_path.exists():
        try:
            with open(save_path, 'r', encoding='utf-8') as f:
                content = f.read()
                root = ET.fromstring(content)
        except Exception as e:
            print(f"读取本地sitemap文件时发生错误: {e}")
            return []
    else:
        try:
            # 发送GET请求下载sitemap
            response = requests.get(url)
            response.raise_for_status()
            
            # 验证响应内容类型
            content_type = response.headers.get('content-type', '')
            if 'xml' not in content_type.lower():
                print(f"警告: 响应内容类型不是XML ({content_type})")
            
            # 保存到本地文件
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write(response.text)
            
            # 解析XML内容
            root = ET.fromstring(response.content)
            
        except requests.RequestException as e:
            print(f"下载sitemap时发生错误: {e}")
            return []
        except ET.ParseError as e:
            print(f"解析XML时发生错误: {e}")
            return []
        except Exception as e:
            print(f"保存sitemap文件时发生错误: {e}")
            return []
    
    # 解析XML内容
    urls = []
    namespace = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    
    # 直接获取URL字符串
    for url_elem in root.findall('.//ns:url', namespace):
        loc = url_elem.find('ns:loc', namespace)
        if loc is not None and loc.text:
            urls.append(loc.text)
        
    return urls

def filter_urls(urls: List[str], excluded_paths: set[str]) -> List[str]:
    """过滤URL列表，移除包含指定路径的URL"""
    filtered_urls = []
    for url in urls:
        try:
            parsed_url = urlparse(url)
            path = parsed_url.path.rstrip('/') or '/'
            
            should_exclude = any(
                path == excluded_path or path.startswith(excluded_path + '/')
                for excluded_path in excluded_paths
            )
            
            if not should_exclude:
                filtered_urls.append(url)
        except Exception as e:
            print(f"解析URL时发生错误: {e}")
            continue
    
    return filtered_urls 

def load_config(config_path: str = 'config.json') -> dict:
    """加载JSON配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"加载配置文件时发生错误: {e}")
        return {"sites": []} 

def save_to_json(urls: List[str], domain: str):
    """将URL列表保存为JSON文件，使用域名作为文件名前缀"""
    # 清理域名，移除非法字符
    clean_domain = domain.replace('https://', '').replace('http://', '').replace('.', '_')
    filename = f'{clean_domain}_sitemap_urls.json'
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(urls, f, ensure_ascii=False, indent=4) 
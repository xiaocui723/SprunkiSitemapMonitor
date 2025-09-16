import base64
from urllib.parse import urlparse
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup, Tag
import time
import os
from pathlib import Path
from typing import Tuple, Optional, Dict
import re
from markdownify import markdownify as md
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from app.models.game_resources_model import save_game_resource as save_game_resource_db

class WebDriver:
    _instance = None
    _driver = None
    
    @classmethod
    def get_instance(cls):
        """获取 WebDriver 单例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __init__(self):
        """初始化 WebDriver"""
        if WebDriver._driver is None:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--ignore-certificate-errors')
            chrome_options.add_argument('--ignore-ssl-errors')
            chrome_options.add_argument('--ignore-certificate-errors-spki-list')
            chrome_options.add_argument('log-level=INT')
            
            WebDriver._driver = webdriver.Chrome(options=chrome_options)
            WebDriver._driver.set_page_load_timeout(30)
    
    def get_driver(self):
        """获取 driver 实例"""
        return WebDriver._driver
    
    @classmethod
    def quit(cls):
        """安全关闭 driver"""
        if cls._driver:
            try:
                cls._driver.quit()
                cls._driver = None
            except Exception as e:
                print(f"关闭浏览器时发生错误: {str(e)}")
                # 可以在这里添加强制关闭进程的代码

# 在程序退出时调用
def cleanup():
    """程序退出时的清理工作"""
    WebDriver.quit()

# 注册退出时的清理函数
import atexit
atexit.register(cleanup)

def process_iframes(driver, wait_time=10, max_depth=3):
    """
    递归处理所有 iframe，并返回处理后的 HTML
    
    Args:
        driver: Selenium WebDriver 实例
        wait_time: 等待 iframe 加载的最大时间（秒）
        max_depth: 最大递归深度，防止无限递归
    """
    def process_frame(driver, soup, depth=0):
        """递归处理单个 frame 及其子 frame"""
        if depth >= max_depth:
            print(f"达到最大递归深度 {max_depth}")
            return soup
            
        try:
            # 获取当前 frame 中的所有 iframe
            iframes = driver.find_elements(By.TAG_NAME, "iframe")
            if not iframes:
                return soup
                
            for iframe in iframes:
                try:
                    # 获取 iframe 的标识信息
                    iframe_id = iframe.get_attribute('id')
                    iframe_src = iframe.get_attribute('src')
                    # print(f'处理 iframe: id={iframe_id}, src={iframe_src}')
                    
                    # 检查 iframe 是否可见和可用
                    # if not iframe.is_displayed():
                    #     print(f"iframe 不可见，跳过: {iframe_id}")
                    #     continue
                        
                    # 等待并切换到 iframe
                    try:
                        WebDriverWait(driver, wait_time).until(
                            EC.frame_to_be_available_and_switch_to_it(iframe)
                        )
                    except Exception as e:
                        print(f"切换到 iframe 失败: {str(e)}")
                        continue
                    
                    # 获取并处理 iframe 内容
                    try:
                        iframe_content = driver.page_source
                        iframe_soup = BeautifulSoup(iframe_content, 'html.parser')
                        
                        # 递归处理子 frame
                        iframe_soup = process_frame(driver, iframe_soup, depth + 1)
                        
                        # 更新原始 HTML 中对应的 iframe
                        if iframe_id or iframe_src:
                            # 优先使用 id 查找，如果没有则使用 src
                            iframe_tag = None
                            if iframe_id:
                                iframe_tag = soup.find('iframe', id=iframe_id)
                            if not iframe_tag and iframe_src:
                                iframe_tag = soup.find('iframe', src=iframe_src)
                                
                            if iframe_tag:
                                # 保留原始 iframe 的属性
                                original_attrs = dict(iframe_tag.attrs)
                                iframe_tag.clear()
                                
                                # 创建新的 div 来包含 iframe 内容
                                content_div = soup.new_tag('div')
                                content_div['class'] = 'iframe-content'
                                content_div.extend(iframe_soup.body.contents if iframe_soup.body else iframe_soup.contents)
                                
                                # 将原始属性添加到内容 div
                                content_div['data-original-iframe-attrs'] = str(original_attrs)
                                iframe_tag.append(content_div)
                    
                    except Exception as e:
                        print(f"处理 iframe 内容时出错: {str(e)}")
                    
                    finally:
                        # 确保总是切回父 frame
                        try:
                            driver.switch_to.parent_frame()
                        except Exception as e:
                            print(f"切回父 frame 失败: {str(e)}")
                            driver.switch_to.default_content()
                            
                except Exception as e:
                    print(f"处理单个 iframe 时出错: {str(e)}")
                    continue
                    
            return soup
                    
        except Exception as e:
            print(f"查找 iframe 时出错: {str(e)}")
            return soup
            
    try:
        # 获取初始 HTML
        current_html = driver.page_source
        soup = BeautifulSoup(current_html, 'html.parser')
        
        # 开始递归处理
        processed_soup = process_frame(driver, soup)
        
        return str(processed_soup)
        
    except Exception as e:
        print(f"处理 HTML 时出错: {str(e)}")
        return driver.page_source

def download_webpage(url: str) -> str:
    """
    使用 Selenium 下载网页内容
    """
    try:
        driver = WebDriver.get_instance().get_driver()
        driver.get(url)
        
        # 等待页面基本加载完成
        time.sleep(2)
        
        # 处理所有 iframe 并获取完整的 HTML
        page_source = process_iframes(driver)
        
        return page_source
        
    except Exception as e:
        raise Exception(f"下载页面时发生错误: {str(e)}")

def save_webpage(url: str, save_dir: str = "downloads") -> str:
    """
    下载并保存网页内容到文件
    
    Args:
        url: 要下载的网页URL
        save_dir: 保存文件的目录，默认为 'downloads'
        
    Returns:
        str: 保存的文件路径
    """
    # 创建保存目录
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    # 从URL中提取文件名
    file_name = url.split('/')[-1]
    if not file_name or file_name.isspace():
        file_name = 'index'
    file_name = f"{file_name}.html"
    
    # 构建完整的文件路径
    file_path = save_path / file_name
    
    try:
        # 下载网页内容
        content = download_webpage(url)
        
        # 保存到文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
        return str(file_path)
        
    except Exception as e:
        raise Exception(f"保存网页时发生错误: {str(e)}")

def read_html_content(url: str, save_dir: str = "downloads") -> Tuple[str, bool]:
    """
    获取网页内容，优先从本地文件读取，如果本地文件不存在则下载
    
    Args:
        url: 网页URL
        save_dir: 本地保存目录，默认为 'downloads'
        
    Returns:
        Tuple[str, bool]: (HTML内容, 是否为新下载的内容)
    """
    # 构建本地文件路径
    save_path = Path(save_dir)
    file_name = url.split('/')[-1]
    if not file_name or file_name.isspace():
        file_name = 'index'
    file_name = f"{file_name}.html"
    file_path = save_path / file_name
    
    try:
        # 尝试从本地读取
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return content, False
        
        # 本地文件不存在，下载并保存
        saved_path = save_webpage(url, save_dir)
        with open(saved_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content, True
        
    except Exception as e:
        raise Exception(f"获取网页内容时发生错误: {str(e)}")

def save_game_resource(game_info: Dict[str, str]):
    """
    保存游戏资源到 game_resources 数据库
    """
    save_game_resource_db(path=game_info['path'],
                          name=game_info['name'],
                          cover=game_info['image_url'],
                          src_url=game_info['game_url'],
                          description=game_info['content'])

def extract_spunki_org_game_info(html_content: str) -> Optional[Dict[str, str]]:
    """
    从HTML内容中提取游戏信息
    
    Args:
        html_content: HTML字符串内容
        
    Returns:
        Optional[Dict[str, str]]: 包含游戏名称、图片URL、游戏iframe URL和游戏内容的字典，如果未找到则返回None
        格式: {
            'name': '游戏名称',
            'image_url': '图片URL',
            'game_url': '游戏iframe URL',
            'content': '游戏内容(Markdown格式)'
        }
    """
    try:
        # 使用BeautifulSoup解析HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        # print(soup)
        # 查找class为game-details-container-left的div标签
        game_container = soup.find('div', class_='game-details-container-left')
        
        if not game_container:
            return None
            
        # 初始化结果字典
        result = {
            'name': '',
            'image_url': '',
            'game_url': '',
            'content': ''
        }
        
        # 查找游戏名称
        game_name = game_container.find('h1', class_='game-name')
        if game_name:
            result['name'] = game_name.get_text(strip=True)
            
        # 查找游戏图片
        img_container = game_container.find('div', class_='game-img-container')
        if img_container:
            img_tag = img_container.find('img')
            if img_tag and img_tag.get('src'):
                image_url = img_tag['src']
                # 移除 /cache 前缀
                image_url = re.sub(r'^/cache', '', image_url)
                # 移除尺寸后缀 -m{数字}x{数字}
                image_url = re.sub(r'-m\d+x\d+(\.[^.]+)$', r'\1', image_url)
                result['image_url'] = image_url
        
        # 查找游戏iframe
        html5_frame = soup.find('iframe', id='iframehtml5')
        if html5_frame and html5_frame.get('src'):
            # print('----1',html5_frame.get('src'))
            # 从中查找 gameFrame
            game_frame = html5_frame.find('iframe', id='gameFrame') 
            if game_frame and game_frame.get('src'):
                # print('----2',game_frame['src'])
                result['game_url'] = game_frame['src']
            
        # 查找游戏内容并转换为Markdown
        game_content = soup.find('div', class_='game__content')
        if game_content:
            result['content'] = md(str(game_content))
        
        # 只有当至少找到一个值时才返回结果
        if result['name'] or result['image_url'] or result['game_url'] or result['content']:
            return result
        return None
        
    except Exception as e:
        raise Exception(f"解析游戏信息时发生错误: {str(e)}")

def get_spunki_org_game_resource(url: str) -> Optional[Dict[str, str]]:
    """
    获取Sprunki.org的游戏资源
    """
    try:
        # url parse
        url_parse = urlparse(url)
        scheme = url_parse.scheme
        hostname = url_parse.hostname
        path = url_parse.path
        print(path)
        if hostname != 'sprunki.org':
            return None
        
        # 将 netloc 中的 . 替换为 -
        save_dir = hostname.replace('.', '-')
        save_dir = 'downloads/' + save_dir
        html_content = read_html_content(url, save_dir)
        # print(html_content)
        game_info = extract_spunki_org_game_info(html_content[0])
        
        game_info['path'] = path.lstrip('/')
        
        if game_info['image_url']:
            image_url = game_info['image_url']
            # 拼接图片URL
            image_url = scheme + '://' + hostname + image_url
            game_info['image_url'] = image_url
            
        return game_info
    except Exception as e:
        raise Exception(f"获取Sprunki.org游戏资源时发生错误: {str(e)}")

def extract_incrediboxsprunki_org_game_info(html_content: str) -> Optional[Dict[str, str]]:
    """
    从HTML内容中提取游戏信息
    """
    try:
        # 初始化结果字典
        result = {
            'name': '',
            'image_url': '',
            'game_url': '',
            'content': ''
        }
        
        # 使用BeautifulSoup解析HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 找到 class 为 game-full-rate 的 div
        game_full_rate = soup.find('div', class_='game-full-rate')
        if not game_full_rate:
            return None
        
        # 从 game_full_rate 中找到第一个 h1
        game_name = game_full_rate.find('h1')
        if game_name:
            result['name'] = game_name.get_text(strip=True)
            
        # 找到 id 为 run_IFRAME_HTML 的 body
        iframehtml5 = soup.find('iframe', id='iframehtml5')
        if iframehtml5:
            # print('----1')
            # 找到 id 为 iframehtml5 的 iframe
            iframehtml5_2 = iframehtml5.find('iframe', id='iframehtml5')
            if iframehtml5_2:
                result['game_url'] = iframehtml5_2['src']
        
        # 找到 class 为 desc game__content 的 div
        game_content = soup.find('div', class_='desc game__content')
        if game_content:
            result['content'] = md(str(game_content))
            
        # 找到 class 为 info_detail 的 div
        info_detail = soup.find('div', class_='info_detail')
        if info_detail:
            # 找到 class 为 thum 的 div
            thum = info_detail.find('div', class_='thum')
            if thum:
                # 找到第一个 img
                img = thum.find('img')
                if img:
                    # 移除 /cache 前缀
                    image_url = re.sub(r'^/cache', '', img['src'])
                    # 移除尺寸后缀 -m{数字}x{数字}
                    image_url = re.sub(r'-m\d+x\d+(\.[^.]+)$', r'\1', image_url)
                    result['image_url'] = image_url
        
        # 只有当所有值都找到时才返回结果
        if result['name'] or result['image_url'] or result['game_url'] or result['content']:
            return result
        
        # 报异常
        raise Exception(f"解析游戏信息时发生错误: {result}")
    except Exception as e:
        raise Exception(f"解析游戏信息时发生错误: {str(e)}")
    
def get_incrediboxsprunki_org_game_resource(url: str) -> Optional[Dict[str, str]]:
    """
    获取incrediboxsprunki.org的游戏资源
    """
    try:
        # url parse
        url_parse = urlparse(url)
        scheme = url_parse.scheme
        hostname = url_parse.hostname
        path = url_parse.path
        # print(path)
        if hostname != 'incrediboxsprunki.org':
            return None
        
        # 将 netloc 中的 . 替换为 -
        save_dir = hostname.replace('.', '-')
        save_dir = 'downloads/' + save_dir
        html_content = read_html_content(url, save_dir)
        # print(html_content)
        game_info = extract_incrediboxsprunki_org_game_info(html_content[0])
        
        game_info['path'] = path.lstrip('/')
        
        if game_info['image_url']:
            image_url = game_info['image_url']
            # 拼接图片URL
            image_url = scheme + '://' + hostname + image_url
            game_info['image_url'] = image_url
            
        return game_info
    except Exception as e:
        raise Exception(f"获取incrediboxsprunki.org游戏资源时发生错误: {str(e)}")
    
def extract_incrediboxsprunki_com_game_info(html_content: str) -> Optional[Dict[str, str]]:
    """
    从HTML内容中提取游戏信息
    """
    try:
        # 初始化结果字典
        result = {
            'name': '',
            'image_url': '',
            'game_url': '',
            'content': ''
        }
        
        # 使用BeautifulSoup解析HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 找到 class 为 game-full-rate 的 div
        title_div = soup.find('div', class_='flex-grow-1 ms-2')
        if not title_div:
            return None
        
        # 从 game_full_rate 中找到第一个 h1
        game_name = title_div.find('h1')
        if game_name:
            result['name'] = game_name.get_text(strip=True)
            
        # 找到 id 为 run_IFRAME_HTML 的 body
        iframehtml5 = soup.find('iframe', id='iframehtml5')
        if iframehtml5:
            # print('----1')
            # 找到 id 为 iframehtml5 的 iframe
            iframehtml5_2 = iframehtml5.find('iframe', id='iframehtml5')
            if iframehtml5_2:
                result['game_url'] = iframehtml5_2['src']
        
        # 找到 class 为 desc game__content 的 div
        game_content = soup.find('div', class_='game__content')
        if game_content:
            result['content'] = md(str(game_content))
            
        # 找到 class 为 info_detail 的 div
        img_div = soup.find('div', class_='flex-shrink-0 me-1')
        if img_div:
            # 找到第一个 img
            img = img_div.find('img')
            if img:
                # 移除 /cache 前缀
                image_url = re.sub(r'^/cache', '', img['src'])
                # 移除尺寸后缀 -m{数字}x{数字}
                image_url = re.sub(r'-m\d+x\d+(\.[^.]+)$', r'\1', image_url)
                result['image_url'] = image_url
        
        # 只有当所有值都找到时才返回结果
        if result['name'] or result['image_url'] or result['game_url'] or result['content']:
            return result
        
        # 报异常
        raise Exception(f"解析游戏信息时发生错误: {result}")
    except Exception as e:
        raise Exception(f"解析游戏信息时发生错误: {str(e)}")
    
def get_incrediboxsprunki_com_game_resource(url: str) -> Optional[Dict[str, str]]:
    """
    获取incrediboxsprunki.com的游戏资源
    """
    try:
        # url parse
        url_parse = urlparse(url)
        scheme = url_parse.scheme
        hostname = url_parse.hostname
        path = url_parse.path
        # print(path)
        if hostname != 'incrediboxsprunki.com':
            return None
        
        # 将 netloc 中的 . 替换为 -
        save_dir = hostname.replace('.', '-')
        save_dir = 'downloads/' + save_dir
        html_content = read_html_content(url, save_dir)
        # print(html_content)
        game_info = extract_incrediboxsprunki_com_game_info(html_content[0])
        
        game_info['path'] = path.lstrip('/')
        
        if game_info['image_url']:
            image_url = game_info['image_url']
            # 拼接图片URL
            image_url = scheme + '://' + hostname + image_url
            game_info['image_url'] = image_url
            
        return game_info
    except Exception as e:
        raise Exception(f"获取incrediboxsprunki.com游戏资源时发生错误: {str(e)}")
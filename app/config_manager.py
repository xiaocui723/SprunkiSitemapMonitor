import json
from pathlib import Path
from typing import Dict, List
from flask import current_app

CONFIG_PATH = Path(__file__).parent.parent / 'config.json'

class ConfigManager:
    @staticmethod
    def get_config() -> Dict:
        """获取当前配置"""
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)

    @staticmethod
    def update_config(new_config: Dict) -> None:
        """更新配置"""
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(new_config, f, indent=2, ensure_ascii=False)

    @staticmethod
    def add_site(domain: str, sitemap_url: str, excluded_paths: List[str]) -> None:
        """添加新站点"""
        config = ConfigManager.get_config()
        config['sites'].append({
            'domain': domain,
            'sitemap_url': sitemap_url,
            'excluded_paths': excluded_paths
        })
        ConfigManager.update_config(config)

    @staticmethod
    def remove_site(domain: str) -> bool:
        """删除站点"""
        config = ConfigManager.get_config()
        original_length = len(config['sites'])
        config['sites'] = [site for site in config['sites'] if site['domain'] != domain]
        if len(config['sites']) < original_length:
            ConfigManager.update_config(config)
            return True
        return False
from datetime import datetime, timedelta
from typing import Dict, List
import psutil
import threading

class TaskMonitor:
    def __init__(self):
        self.start_time: datetime = None
        self.cpu_usage: List[float] = []
        self.memory_usage: List[float] = []
        self.monitoring: bool = False
        self._monitor_thread = None

    def start_monitoring(self):
        self.start_time = datetime.now()
        self.cpu_usage = []
        self.memory_usage = []
        self.monitoring = True
        self._monitor_thread = threading.Thread(target=self._collect_metrics)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()

    def stop_monitoring(self):
        self.monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join()

    def _collect_metrics(self):
        while self.monitoring:
            self.cpu_usage.append(psutil.cpu_percent())
            self.memory_usage.append(psutil.Process().memory_percent())
            threading.Event().wait(1)  # 每秒收集一次

    def get_metrics(self) -> Dict:
        if not self.start_time:
            return {}
            
        return {
            'start_time': self.start_time.isoformat(),
            'duration': str(datetime.now() - self.start_time),
            'cpu_usage': {
                'current': self.cpu_usage[-1] if self.cpu_usage else 0,
                'average': sum(self.cpu_usage) / len(self.cpu_usage) if self.cpu_usage else 0,
                'max': max(self.cpu_usage) if self.cpu_usage else 0
            },
            'memory_usage': {
                'current': self.memory_usage[-1] if self.memory_usage else 0,
                'average': sum(self.memory_usage) / len(self.memory_usage) if self.memory_usage else 0,
                'max': max(self.memory_usage) if self.memory_usage else 0
            }
        }

task_monitor = TaskMonitor()
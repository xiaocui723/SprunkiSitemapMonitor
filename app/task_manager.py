from datetime import datetime
from typing import Dict, Optional

class TaskStatus:
    def __init__(self):
        self.last_run: Optional[datetime] = None
        self.is_running: bool = False
        self.last_error: Optional[str] = None
        self.last_success: Optional[datetime] = None
        self.run_count: int = 0
        self.results: Dict = {}

    def start_task(self):
        self.is_running = True
        self.last_run = datetime.now()

    def complete_task(self, results: Dict):
        self.is_running = False
        self.last_success = datetime.now()
        self.run_count += 1
        self.results = results
        self.last_error = None

    def fail_task(self, error: str):
        self.is_running = False
        self.last_error = error
        self.results = {}

    def get_status(self) -> Dict:
        return {
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "is_running": self.is_running,
            "last_error": self.last_error,
            "last_success": self.last_success.isoformat() if self.last_success else None,
            "run_count": self.run_count,
            "results": self.results
        }

class TaskManager:
    def __init__(self):
        self._task_statuses: Dict[str, TaskStatus] = {}
    
    def get_task_status(self, task_name: str) -> TaskStatus:
        if task_name not in self._task_statuses:
            self._task_statuses[task_name] = TaskStatus()
        return self._task_statuses[task_name]
    
    def get_all_task_statuses(self) -> Dict[str, TaskStatus]:
        return self._task_statuses

# 创建全局任务管理器实例
task_manager = TaskManager()
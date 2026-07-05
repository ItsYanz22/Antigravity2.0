import os
import platform
import subprocess
import psutil
from typing import Optional
from pydantic import BaseModel, Field

from backend.agent.tool_registry import BaseTool, register_tool
from backend.models.tool import ToolResult

# --- SYSTEM INFO ---
class SystemInfoArgs(BaseModel):
    pass

@register_tool
class SystemInfoTool(BaseTool):
    name = "system_info"
    description = "Retrieves CPU, RAM, OS, disk usage, and host system diagnostic metrics."
    args_schema = SystemInfoArgs
    destructive = False

    async def execute(self) -> ToolResult:
        try:
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            info = {
                "os": platform.system(),
                "os_release": platform.release(),
                "architecture": platform.machine(),
                "processor": platform.processor(),
                "cpu_count": psutil.cpu_count(logical=True),
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_total_gb": round(mem.total / (1024**3), 2),
                "memory_used_gb": round(mem.used / (1024**3), 2),
                "memory_percent": mem.percent,
                "disk_total_gb": round(disk.total / (1024**3), 2),
                "disk_free_gb": round(disk.free / (1024**3), 2),
                "disk_percent": disk.percent
            }
            return ToolResult(success=True, data=info)
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to fetch system info: {str(e)}")

# --- LIST PROCESSES ---
class ListProcessesArgs(BaseModel):
    limit: int = Field(default=20, description="Max number of processes to return")

@register_tool
class ListProcessesTool(BaseTool):
    name = "list_processes"
    description = "Lists active operating system processes with PID, name, and memory utilization."
    args_schema = ListProcessesArgs
    destructive = False

    async def execute(self, limit: int = 20) -> ToolResult:
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    info = proc.info
                    processes.append({
                        "pid": info['pid'],
                        "name": info['name'],
                        "cpu": round(info['cpu_percent'] or 0.0, 1),
                        "memory": round(info['memory_percent'] or 0.0, 1)
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            processes = sorted(processes, key=lambda x: x['cpu'], reverse=True)[:limit]
            return ToolResult(success=True, data={"processes": processes, "count": len(processes)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to list processes: {str(e)}")

# --- LAUNCH APPLICATION ---
class LaunchApplicationArgs(BaseModel):
    name: str = Field(description="Name or standard executable of application to launch e.g. notepad, calc, code, chrome")

@register_tool
class LaunchApplicationTool(BaseTool):
    name = "launch_application"
    description = "Launches a standard desktop application on the host machine using OS app launcher. (Requires confirmation)"
    args_schema = LaunchApplicationArgs
    destructive = True

    async def execute(self, name: str) -> ToolResult:
        app_name = name.lower().strip()
        # Whitelisted apps map
        apps_map = {
            "notepad": "notepad.exe",
            "calc": "calc.exe",
            "calculator": "calc.exe",
            "explorer": "explorer.exe",
            "cmd": "cmd.exe",
            "powershell": "powershell.exe",
            "code": "code",
            "chrome": "chrome",
            "edge": "msedge"
        }
        target = apps_map.get(app_name, app_name)
        try:
            if os.name == 'nt':
                subprocess.Popen([target], shell=False)
            else:
                subprocess.Popen([target])
            return ToolResult(success=True, data={"launched": name, "executable": target})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to launch application '{name}': {str(e)}")

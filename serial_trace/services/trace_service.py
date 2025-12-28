"""
Trace业务服务层
提供Trace会话和数据管理的业务逻辑
"""

import os
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from pathlib import Path

from ..core.database import SQLiteManager
from ..core.serial_handler import SerialConfig, TraceManager, SerialHandler
from ..config.settings import get_data_dir, get_db_path


class TraceService:
    """Trace服务类"""
    
    def __init__(self, data_dir: str = None, db_path: str = None):
        self.data_dir = data_dir or get_data_dir()
        self.db_path = db_path or get_db_path()
        
        self.database = SQLiteManager(self.db_path)
        self.trace_manager = TraceManager()
        self.trace_manager.set_database(self.database)
    
    def create_session(
        self,
        name: str,
        com_port: str = "COM1",
        baud_rate: int = 115200,
        save_path: str = None,
        frame_format: str = "trace"
    ) -> Tuple[int, str]:
        """创建Trace会话"""
        if not name or not name.strip():
            raise ValueError("会话名称不能为空")
        
        save_path = save_path or self.data_dir
        os.makedirs(save_path, exist_ok=True)
        
        existing = self.database.get_session_by_name(name.strip())
        if existing:
            raise ValueError(f"会话 '{name}' 已存在")
        
        session_id = self.database.create_session(
            name=name.strip(),
            save_path=save_path,
            com_port=com_port,
            baud_rate=baud_rate,
            frame_format=frame_format
        )
        
        return session_id, f"会话创建成功: {name}"
    
    def get_session(self, session_id: int) -> Optional[Dict[str, Any]]:
        """获取会话详情"""
        return self.database.get_session(session_id)
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """获取所有会话"""
        return self.database.get_all_sessions()
    
    def delete_session(self, session_id: int) -> Tuple[bool, str]:
        """删除会话"""
        session = self.database.get_session(session_id)
        if not session:
            return False, f"会话 {session_id} 不存在"
        
        self.trace_manager.stop_trace(session_id)
        self.database.delete_session(session_id)
        
        return True, "会话删除成功"
    
    def start_trace(
        self,
        session_id: int,
        com_port: str = None,
        baud_rate: int = None,
        data_bits: int = 8,
        stop_bits: int = 1,
        parity: str = "none"
    ) -> Tuple[bool, str]:
        """开始Trace"""
        session = self.database.get_session(session_id)
        if not session:
            return False, f"会话 {session_id} 不存在"
        
        if session['status'] == 'recording':
            return False, "会话已在录制中"
        
        config = SerialConfig(
            port=com_port or session.get('com_port', 'COM1'),
            baud_rate=baud_rate or session.get('baud_rate', 115200),
            data_bits=data_bits,
            stop_bits=stop_bits,
            parity=parity,
            frame_format=session.get('frame_format', 'trace')
        )
        
        success, message = self.trace_manager.start_trace(session_id, config)
        
        if success:
            return True, message
        else:
            return False, message
    
    def stop_trace(self, session_id: int) -> Dict[str, Any]:
        """停止Trace"""
        return self.trace_manager.stop_trace(session_id)
    
    def get_session_stats(self, session_id: int) -> Dict[str, Any]:
        """获取会话统计"""
        session = self.database.get_session(session_id)
        if not session:
            return {"error": "会话不存在"}
        
        handler = self.trace_manager.get_handler(session_id)
        if handler:
            return handler.get_stats()
        else:
            return session
    
    def get_frames(
        self,
        session_id: int,
        offset: int = 0,
        limit: int = 1000,
        filters: Dict[str, Any] = None
    ) -> Tuple[List[Dict[str, Any]], int]:
        """获取帧数据"""
        return self.database.get_frames(session_id, offset, limit, filters)
    
    def export_session(self, session_id: int, export_path: str = None) -> Tuple[bool, str]:
        """导出会话"""
        session = self.database.get_session(session_id)
        if not session:
            return False, f"会话 {session_id} 不存在"
        
        if not export_path:
            export_path = os.path.join(session['save_path'], f"{session['name']}.json")
        
        self.database.export_session(session_id, export_path)
        
        return True, f"会话已导出到: {export_path}"
    
    def import_session(self, file_path: str, new_name: str = None) -> Tuple[int, str]:
        """导入会话"""
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")
        
        if not new_name:
            new_name = f"imported_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        session_id = self.database.import_session(file_path, new_name=new_name)
        
        return session_id, f"会话导入成功: {new_name}"
    
    def add_highlight(
        self,
        session_id: int,
        row_id: int = 0,
        column_name: str = "",
        color: str = "#ffff00",
        is_column: bool = False
    ) -> Tuple[int, str]:
        """添加高亮"""
        highlight_id = self.database.add_highlight(
            session_id=session_id,
            row_id=row_id,
            column_name=column_name,
            color=color,
            is_column=is_column
        )
        
        return highlight_id, "高亮添加成功"
    
    def get_highlights(self, session_id: int) -> List[Dict[str, Any]]:
        """获取高亮列表"""
        return self.database.get_highlights(session_id)
    
    def remove_highlight(self, highlight_id: int) -> Tuple[bool, str]:
        """删除高亮"""
        self.database.remove_highlight(highlight_id)
        return True, "高亮已删除"
    
    def get_active_session(self) -> Optional[int]:
        """获取当前活动的会话ID"""
        return self.trace_manager.get_active_session()
    
    def stop_all_traces(self) -> None:
        """停止所有Trace"""
        self.trace_manager.stop_all()
    
    def is_session_recording(self, session_id: int) -> bool:
        """检查会话是否正在录制"""
        session = self.database.get_session(session_id)
        return session and session['status'] == 'recording'


class PortService:
    """串口服务类"""
    
    @staticmethod
    def get_available_ports() -> List[Dict[str, str]]:
        """获取可用串口列表"""
        import serial.tools.list_ports
        
        ports = []
        for port in serial.tools.list_ports.comports():
            ports.append({
                "port": port.device,
                "description": port.description,
                "hwid": port.hwid
            })
        
        return ports
    
    @staticmethod
    def test_port(port_name: str, baud_rate: int = 115200, timeout: float = 1.0) -> Dict[str, Any]:
        """测试串口连接"""
        import serial
        import time
        
        result = {
            "port": port_name,
            "success": False,
            "message": "",
            "settings": None
        }
        
        try:
            with serial.Serial(
                port=port_name,
                baudrate=baud_rate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=timeout,
                write_timeout=1.0
            ) as ser:
                result["success"] = True
                result["message"] = "端口打开成功"
                result["settings"] = {
                    "baudrate": ser.baudrate,
                    "bytesize": ser.bytesize,
                    "parity": ser.parity,
                    "stopbits": ser.stopbits
                }
        
        except serial.SerialException as e:
            result["message"] = f"串口错误: {str(e)}"
        except PermissionError:
            result["message"] = "端口被其他程序占用"
        except Exception as e:
            result["message"] = f"未知错误: {str(e)}"
        
        return result

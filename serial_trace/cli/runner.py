"""
CLI运行器模块
提供CLI命令执行的具体实现
"""

import os
import sys
import signal
from typing import Optional
from datetime import datetime

from ..services.trace_service import TraceService


class CLITraceRunner:
    """CLI Trace运行器"""
    
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.trace_service = TraceService(data_dir=self.data_dir)
        self._running = False
    
    def signal_handler(self, signum, frame):
        """信号处理"""
        print("\n收到中断信号，正在停止Trace...")
        self._running = False
        self.trace_service.stop_all_traces()
        sys.exit(0)
    
    def run_trace(self, name: str, port: str, baud_rate: int, 
                  save_path: str = None, format: str = "trace") -> int:
        """运行一次Trace"""
        if not save_path:
            save_path = self.data_dir
        
        os.makedirs(save_path, exist_ok=True)
        
        session_id, _ = self.trace_service.create_session(
            name=name,
            com_port=port,
            baud_rate=baud_rate,
            save_path=save_path,
            frame_format=format
        )
        
        print(f"创建会话: {name} (ID: {session_id})")
        print(f"串口: {port}, 波特率: {baud_rate}")
        print(f"数据保存到: {save_path}")
        print("-" * 50)
        
        success, message = self.trace_service.start_trace(
            session_id=session_id,
            com_port=port,
            baud_rate=baud_rate
        )
        
        if not success:
            print(f"错误: {message}")
            self.trace_service.delete_session(session_id)
            return -1
        
        self._running = True
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        print("Trace已启动。按 Ctrl+C 停止...")
        print("-" * 50)
        print(f"{'Time':<20} {'Module':<8} {'Type':<6} {'Seq':<6} {'Data Len':<10}")
        print("-" * 50)
        
        frame_count = 0
        
        def on_frame(frame_data):
            nonlocal frame_count
            frame_count += 1
            timestamp = frame_data.get('received_at', datetime.now().isoformat())[-12:]
            module_id = frame_data.get('module_id', 0)
            msg_type = frame_data.get('msg_type', 0)
            seq_num = frame_data.get('seq_num', 0)
            data_len = frame_data.get('data_len', 0)
            
            print(f"{timestamp} {module_id:<8} {msg_type:<6} {seq_num:<6} {data_len:<10}")
        
        def on_error(error_msg):
            print(f"错误: {error_msg}", file=sys.stderr)
        
        try:
            import time
            while self._running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
        
        print("-" * 50)
        stats = self.trace_service.stop_trace(session_id)
        
        print(f"\nTrace完成!")
        print(f"接收帧数: {stats.get('frames_parsed', frame_count)}")
        print(f"接收字节数: {stats.get('bytes_received', 0)}")
        print(f"持续时间: {stats.get('duration', 0):.2f} 秒")
        
        return session_id


class PortTester:
    """串口测试器"""
    
    def test(self, port_name: str, baud_rate: int = 115200, timeout: float = 1.0) -> dict:
        """测试串口"""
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

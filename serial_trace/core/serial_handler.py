"""
串口通信管理模块
支持串口数据监听、解析和数据流控制
"""

import serial
import serial.tools.list_ports
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass
from enum import Enum
import threading
import time
from datetime import datetime
from contextlib import contextmanager

from .frame_parser import FrameParser, FrameFormat


class SerialState(Enum):
    """串口状态枚举"""
    CLOSED = "closed"
    OPENING = "opening"
    OPEN = "open"
    CLOSING = "closing"
    ERROR = "error"


@dataclass
class SerialConfig:
    """串口配置"""
    port: str = "COM1"
    baud_rate: int = 115200
    data_bits: int = 8
    stop_bits: int = 1
    parity: str = "none"
    timeout: float = 1.0
    frame_format: str = "trace"


class SerialHandler:
    """串口处理器主类"""

    def __init__(self, config: Optional[SerialConfig] = None):
        self.config = config or SerialConfig()
        self.serial_port: Optional[serial.Serial] = None
        self._state = SerialState.CLOSED
        self._parser = FrameParser()
        self._parser.create_default_trace_format()
        self._read_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._data_buffer = bytearray()
        self._lock = threading.Lock()
        self._frame_callback: Optional[Callable[[Dict[str, Any]], None]] = None
        self._error_callback: Optional[Callable[[str], None]] = None
        self._stats = {
            "bytes_received": 0,
            "frames_parsed": 0,
            "frames_error": 0,
            "start_time": None,
            "end_time": None
        }

    def get_available_ports(self) -> List[Dict[str, str]]:
        """获取可用的串口列表"""
        ports = []
        for port in serial.tools.list_ports.comports():
            ports.append({
                "port": port.device,
                "description": port.description,
                "hwid": port.hwid
            })
        return ports

    def set_frame_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """设置帧数据回调"""
        self._frame_callback = callback

    def set_error_callback(self, callback: Callable[[str], None]) -> None:
        """设置错误回调"""
        self._error_callback = callback

    def _emit_frame(self, frame_data: Dict[str, Any]) -> None:
        """发送帧数据到回调"""
        if self._frame_callback:
            try:
                self._frame_callback(frame_data)
            except Exception as e:
                self._notify_error(f"Frame callback error: {str(e)}")

    def _notify_error(self, error_msg: str) -> None:
        """发送错误通知"""
        if self._error_callback:
            try:
                self._error_callback(error_msg)
            except Exception:
                pass

    def _read_data(self) -> None:
        """后台读取数据线程"""
        self._stats["start_time"] = datetime.now().isoformat()

        while not self._stop_event.is_set():
            try:
                if self.serial_port and self.serial_port.is_open:
                    bytes_to_read = self.serial_port.in_waiting
                    if bytes_to_read > 0:
                        data = self.serial_port.read(bytes_to_read)
                        self._stats["bytes_received"] += len(data)
                        self._process_data(data)
                else:
                    time.sleep(0.01)
            except serial.SerialException as e:
                self._notify_error(f"Serial error: {str(e)}")
                self._state = SerialState.ERROR
                break
            except Exception as e:
                self._notify_error(f"Unexpected error: {str(e)}")
                break

        self._stats["end_time"] = datetime.now().isoformat()

    def _process_data(self, data: bytes) -> None:
        """处理接收的数据"""
        with self._lock:
            self._data_buffer.extend(data)

        frame_format = self._parser.get_default_format()
        if not frame_format:
            return

        min_frame_len = len(frame_format.start_marker) + frame_format.min_length + len(frame_format.end_marker)

        while len(self._data_buffer) >= min_frame_len:
            start_idx = self._data_buffer.find(frame_format.start_marker)

            if start_idx == -1:
                if len(self._data_buffer) > 1000:
                    with self._lock:
                        self._data_buffer.clear()
                break

            if start_idx > 0:
                with self._lock:
                    del self._data_buffer[:start_idx]

            if len(self._data_buffer) < min_frame_len:
                break

            end_idx = self._data_buffer.find(frame_format.end_marker, len(frame_format.start_marker))

            if end_idx == -1:
                if len(self._data_buffer) > frame_format.max_length:
                    with self._lock:
                        self._data_buffer.clear()
                break

            frame_end = end_idx + len(frame_format.end_marker)
            frame_data = bytes(self._data_buffer[:frame_end])

            try:
                parsed = self._parser.parse(frame_data)
                if parsed:
                    parsed['raw_data'] = frame_data.hex()
                    parsed['received_at'] = datetime.now().isoformat()
                    self._stats["frames_parsed"] += 1
                    self._emit_frame(parsed)
                else:
                    self._stats["frames_error"] += 1
            except Exception as e:
                self._stats["frames_error"] += 1
                self._notify_error(f"Parse error: {str(e)}")

            with self._lock:
                del self._data_buffer[:frame_end]

    def open(self) -> bool:
        """打开串口"""
        try:
            self._state = SerialState.OPENING

            parity_map = {
                "none": serial.PARITY_NONE,
                "odd": serial.PARITY_ODD,
                "even": serial.PARITY_EVEN,
                "mark": serial.PARITY_MARK,
                "space": serial.PARITY_SPACE
            }
            parity_value = parity_map.get(
                self.config.parity.lower() if isinstance(self.config.parity, str) else "none",
                serial.PARITY_NONE
            )

            self.serial_port = serial.Serial(
                port=self.config.port,
                baudrate=self.config.baud_rate,
                bytesize=self.config.data_bits,
                stopbits=self.config.stop_bits,
                parity=parity_value,
                timeout=self.config.timeout,
                write_timeout=1.0
            )

            if self.serial_port.is_open:
                self.serial_port.reset_input_buffer()
                self._state = SerialState.OPEN
                self._stop_event.clear()
                self._read_thread = threading.Thread(target=self._read_data, daemon=True)
                self._read_thread.start()
                return True

            return False

        except Exception as e:
            self._state = SerialState.ERROR
            self._notify_error(f"Failed to open port: {str(e)}")
            return False

    def close(self) -> None:
        """关闭串口"""
        self._state = SerialState.CLOSING
        self._stop_event.set()

        if self._read_thread and self._read_thread.is_alive():
            self._read_thread.join(timeout=2.0)

        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.close()
            except Exception:
                pass

        self.serial_port = None
        self._state = SerialState.CLOSED

    def write(self, data: bytes) -> int:
        """发送数据"""
        if self.serial_port and self.serial_port.is_open:
            return self.serial_port.write(data)
        return 0

    def get_state(self) -> SerialState:
        """获取当前状态"""
        return self._state

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self._stats.copy()
        stats["state"] = self._state.value
        if stats["start_time"]:
            stats["duration"] = (
                datetime.fromisoformat(stats["end_time"] or datetime.now().isoformat()) -
                datetime.fromisoformat(stats["start_time"])
            ).total_seconds()
        return stats

    def clear_buffer(self) -> None:
        """清空缓冲区"""
        with self._lock:
            self._data_buffer.clear()
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.reset_input_buffer()

    def set_frame_format(self, frame_format: FrameFormat) -> None:
        """设置帧格式"""
        self._parser.register_format(frame_format, is_default=True)

    @property
    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._state == SerialState.OPEN and self.serial_port and self.serial_port.is_open


class TraceManager:
    """Trace会话管理器"""

    def __init__(self):
        self._handlers: Dict[int, SerialHandler] = {}
        self._active_session_id: Optional[int] = None
        self._database = None

    def set_database(self, database) -> None:
        """设置数据库管理器"""
        self._database = database

    def start_trace(self, session_id: int, config: SerialConfig) -> Tuple[bool, str]:
        """开始一次trace"""
        if session_id in self._handlers:
            return False, "Session already has an active trace"

        handler = SerialHandler(config)

        def on_frame(frame_data):
            if self._database and self._active_session_id == session_id:
                self._database.add_frame(session_id, frame_data)

        def on_error(error_msg):
            print(f"Serial error: {error_msg}")

        handler.set_frame_callback(on_frame)
        handler.set_error_callback(on_error)

        if not handler.open():
            return False, f"Failed to open serial port: {config.port}"

        self._handlers[session_id] = handler
        self._active_session_id = session_id

        if self._database:
            self._database.update_session_status(session_id, 'recording')

        return True, "Trace started successfully"

    def stop_trace(self, session_id: int) -> Dict[str, Any]:
        """停止trace"""
        handler = self._handlers.pop(session_id, None)

        if handler:
            stats = handler.get_stats()
            handler.close()

            if self._database:
                self._database.update_session_status(
                    session_id,
                    'completed',
                    total_frames=stats.get('frames_parsed', 0)
                )

            if self._active_session_id == session_id:
                self._active_session_id = None

            return stats

        return {}

    def get_active_session(self) -> Optional[int]:
        """获取当前活动的会话ID"""
        return self._active_session_id

    def get_handler(self, session_id: int) -> Optional[SerialHandler]:
        """获取指定会话的处理器"""
        return self._handlers.get(session_id)

    def stop_all(self) -> None:
        """停止所有trace"""
        session_ids = list(self._handlers.keys())
        for session_id in session_ids:
            self.stop_trace(session_id)

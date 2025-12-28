"""
帧解析器模块
支持自定义帧格式解析
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import re


class FieldType(Enum):
    """字段类型枚举"""
    UINT8 = "uint8"
    UINT16 = "uint16"
    UINT32 = "uint32"
    INT8 = "int8"
    INT16 = "int16"
    INT32 = "int32"
    HEX = "hex"
    STRING = "string"
    TIMESTAMP = "timestamp"
    RAW = "raw"


@dataclass
class FrameField:
    """帧字段定义"""
    name: str
    field_type: FieldType
    length: int = 1
    byte_order: str = "big"
    default: Any = None
    
    def parse(self, data: bytes, offset: int = 0) -> Tuple[Any, int]:
        """解析字段值"""
        field_data = data[offset:offset + self.length]
        
        if self.field_type in [FieldType.UINT8, FieldType.INT8]:
            value = int.from_bytes(field_data, byteorder='big', signed=self.field_type == FieldType.INT8)
        elif self.field_type in [FieldType.UINT16, FieldType.INT16]:
            value = int.from_bytes(field_data[:2], byteorder='big', signed=self.field_type == FieldType.INT16)
        elif self.field_type in [FieldType.UINT32, FieldType.INT32]:
            value = int.from_bytes(field_data[:4], byteorder='big', signed=self.field_type == FieldType.INT32)
        elif self.field_type == FieldType.HEX:
            value = field_data.hex()
        elif self.field_type == FieldType.STRING:
            value = field_data.decode('utf-8', errors='replace').strip('\x00')
        elif self.field_type == FieldType.RAW:
            value = field_data
        else:
            value = field_data
        
        return value, offset + self.length
    
    def format_value(self, value: Any) -> str:
        """格式化字段值"""
        if value is None:
            return "N/A"
        
        if self.field_type == FieldType.HEX:
            return f"0x{value}" if isinstance(value, str) else f"0x{value.hex()}"
        elif self.field_type == FieldType.STRING:
            return str(value)
        elif isinstance(value, bytes):
            return value.hex()
        else:
            return str(value)


@dataclass
class FrameFormat:
    """帧格式定义"""
    name: str
    fields: List[FrameField] = field(default_factory=list)
    start_marker: bytes = b"\xAA"
    end_marker: bytes = b"\x55"
    min_length: int = 8
    max_length: int = 256
    
    def parse(self, data: bytes) -> Optional[Dict[str, Any]]:
        """解析帧数据"""
        if len(data) < self.min_length or len(data) > self.max_length:
            return None
        
        if not data.startswith(self.start_marker) or not data.endswith(self.end_marker):
            return None
        
        payload = data[len(self.start_marker):-len(self.end_marker)]
        
        result = {}
        offset = 0
        
        for field in self.fields:
            if offset >= len(payload):
                break
            
            value, offset = field.parse(payload, offset)
            result[field.name] = value
        
        return result
    
    def get_field_names(self) -> List[str]:
        """获取所有字段名"""
        return [f.name for f in self.fields]


class FrameParser:
    """帧解析器主类"""
    
    def __init__(self):
        self._formats: Dict[str, FrameFormat] = {}
        self._default_format: Optional[FrameFormat] = None
    
    def register_format(self, frame_format: FrameFormat, is_default: bool = False) -> None:
        """注册帧格式"""
        self._formats[frame_format.name] = frame_format
        
        if is_default or self._default_format is None:
            self._default_format = frame_format
    
    def get_format(self, name: str) -> Optional[FrameFormat]:
        """获取指定格式"""
        return self._formats.get(name)
    
    def get_default_format(self) -> Optional[FrameFormat]:
        """获取默认格式"""
        return self._default_format
    
    def create_default_trace_format(self) -> FrameFormat:
        """创建默认Trace帧格式"""
        fields = [
            FrameField("module_id", FieldType.UINT8, 1),
            FrameField("msg_type", FieldType.UINT8, 1),
            FrameField("seq_num", FieldType.UINT16, 2),
            FrameField("data_len", FieldType.UINT16, 2),
            FrameField("payload", FieldType.RAW, 0)
        ]
        
        format = FrameFormat(
            name="trace",
            fields=fields,
            start_marker=b"\xAA",
            end_marker=b"\x55",
            min_length=7,
            max_length=256
        )
        
        self.register_format(format, is_default=True)
        return format
    
    def parse(self, data: bytes, format_name: str = None) -> Optional[Dict[str, Any]]:
        """解析帧数据"""
        format = self._formats.get(format_name) if format_name else self._default_format
        
        if not format:
            return None
        
        return format.parse(data)
    
    def parse_with_validation(self, data: bytes) -> Tuple[Optional[Dict[str, Any]], str]:
        """解析帧数据并返回验证结果"""
        if not self._default_format:
            return None, "No default format registered"
        
        if len(data) < self._default_format.min_length:
            return None, f"Data too short: {len(data)} bytes"
        
        if len(data) > self._default_format.max_length:
            return None, f"Data too long: {len(data)} bytes"
        
        if not data.startswith(self._default_format.start_marker):
            return None, f"Invalid start marker: {data[:1].hex()}"
        
        if not data.endswith(self._default_format.end_marker):
            return None, f"Invalid end marker: {data[-1:].hex()}"
        
        result = self._default_format.parse(data)
        
        if result:
            return result, "OK"
        else:
            return None, "Parse failed"
    
    def list_formats(self) -> List[str]:
        """列出所有注册的格式"""
        return list(self._formats.keys())

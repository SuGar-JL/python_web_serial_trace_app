"""
Serial Trace Package
串口数据Trace系统
"""

__version__ = "1.0.0"
__author__ = "Serial Trace Team"

from .core.frame_parser import FrameParser, FrameFormat, FrameField, FieldType
from .core.database import SQLiteManager, TraceSession
from .core.serial_handler import SerialHandler, SerialConfig, SerialState, TraceManager
from .config.settings import ConfigManager, AppConfig, get_config, get_data_dir, get_db_path
from .services.trace_service import TraceService, PortService
from .app import create_app, run_app
from .cli import create_cli

__all__ = [
    'FrameParser', 'FrameFormat', 'FrameField', 'FieldType',
    'SQLiteManager', 'TraceSession',
    'SerialHandler', 'SerialConfig', 'SerialState', 'TraceManager',
    'ConfigManager', 'AppConfig', 'get_config', 'get_data_dir', 'get_db_path',
    'TraceService', 'PortService',
    'create_app', 'run_app',
    'create_cli'
]

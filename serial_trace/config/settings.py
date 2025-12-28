"""
集中配置管理模块
提供统一的配置管理和环境变量支持
"""

import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class DatabaseConfig:
    """数据库配置"""
    db_filename: str = "trace_data.db"

    @property
    def table_sessions(self) -> str:
        return "trace_sessions"

    @property
    def table_frames(self) -> str:
        return "trace_frames"

    @property
    def table_highlights(self) -> str:
        return "frame_highlights"


@dataclass
class SerialConfigDefaults:
    """串口默认配置"""
    port: str = "COM1"
    baud_rate: int = 115200
    data_bits: int = 8
    stop_bits: int = 1
    parity: str = "none"
    timeout: float = 1.0
    write_timeout: float = 1.0


@dataclass
class WebConfig:
    """Web服务配置"""
    host: str = "0.0.0.0"
    port: int = 5000
    debug: bool = False
    threaded: bool = True
    use_reloader: bool = False


@dataclass
class FrameConfig:
    """帧格式配置"""
    default_format: str = "trace"
    start_marker: bytes = b"\xAA"
    end_marker: bytes = b"\x55"
    min_length: int = 8
    max_length: int = 256


@dataclass
class AppConfig:
    """应用主配置"""
    data_dir: str = field(default_factory=lambda: str(Path(__file__).parent.parent / "data"))
    static_folder: str = "../static"
    template_folder: str = "../templates"

    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    serial: SerialConfigDefaults = field(default_factory=SerialConfigDefaults)
    web: WebConfig = field(default_factory=WebConfig)
    frame: FrameConfig = field(default_factory=FrameConfig)

    @property
    def db_path(self) -> str:
        return os.path.join(self.data_dir, self.database.db_filename)


class ConfigManager:
    """配置管理器"""

    _instance: Optional['ConfigManager'] = None
    _config: Optional[AppConfig] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._config is None:
            self._config = self._load_config()

    def _load_config(self) -> AppConfig:
        """加载配置"""
        data_dir = os.environ.get('SERIAL_TRACE_DATA_DIR')
        if data_dir is None:
            data_dir = str(Path(__file__).parent.parent / "data")

        return AppConfig(
            data_dir=data_dir,
            web=WebConfig(
                host=os.environ.get('SERIAL_TRACE_HOST', '0.0.0.0'),
                port=int(os.environ.get('SERIAL_TRACE_PORT', 5000)),
                debug=os.environ.get('SERIAL_TRACE_DEBUG', '').lower() == 'true'
            )
        )

    @property
    def config(self) -> AppConfig:
        return self._config

    @property
    def data_dir(self) -> str:
        os.makedirs(self._config.data_dir, exist_ok=True)
        return self._config.data_dir

    @property
    def db_path(self) -> str:
        return os.path.join(self.data_dir, self._config.database.db_filename)

    def reload(self) -> None:
        """重新加载配置"""
        self._config = self._load_config()


def get_config() -> AppConfig:
    """获取应用配置"""
    manager = ConfigManager()
    return manager.config


def get_data_dir() -> str:
    """获取数据目录"""
    return get_config().data_dir


def get_db_path() -> str:
    """获取数据库路径"""
    return get_config().db_path

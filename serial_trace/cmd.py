"""
命令行接口工具
支持通过命令行发起trace任务
"""

import os
import sys
import signal
import click
from typing import Optional
from datetime import datetime

from .app import create_app
from .core.database import SQLiteManager
from .core.serial_handler import SerialConfig, TraceManager


class CLITraceRunner:
    """CLI Trace运行器"""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        db_path = os.path.join(data_dir, 'trace_data.db')
        self.database = SQLiteManager(db_path)
        self.trace_manager = TraceManager()
        self.trace_manager.set_database(self.database)
        self._running = False

    def signal_handler(self, signum, frame):
        """信号处理"""
        print("\nReceived interrupt signal, stopping trace...")
        self._running = False
        self.trace_manager.stop_all()
        sys.exit(0)

    def run_trace(self, name: str, port: str, baud_rate: int,
                  save_path: str = None, format: str = "trace") -> int:
        """运行一次trace"""
        if not save_path:
            save_path = self.data_dir

        os.makedirs(save_path, exist_ok=True)

        session_id = self.database.create_session(
            name=name,
            save_path=save_path,
            com_port=port,
            baud_rate=baud_rate,
            frame_format=format
        )

        print(f"Created session: {name} (ID: {session_id})")
        print(f"Serial port: {port}, Baud rate: {baud_rate}")
        print(f"Data will be saved to: {save_path}")
        print("-" * 50)

        config = SerialConfig(
            port=port,
            baud_rate=baud_rate,
            frame_format=format
        )

        success, message = self.trace_manager.start_trace(session_id, config)

        if not success:
            print(f"Error: {message}")
            self.database.delete_session(session_id)
            return -1

        self._running = True
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        print(f"Trace started. Press Ctrl+C to stop...")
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
            print(f"Error: {error_msg}", file=sys.stderr)

        handler = self.trace_manager.get_handler(session_id)
        if handler:
            handler.set_frame_callback(on_frame)
            handler.set_error_callback(on_error)

        try:
            while self._running:
                import time
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass

        print("-" * 50)
        stats = self.trace_manager.stop_trace(session_id)

        print(f"\nTrace completed!")
        print(f"Total frames received: {stats.get('frames_parsed', frame_count)}")
        print(f"Total bytes received: {stats.get('bytes_received', 0)}")
        print(f"Duration: {stats.get('duration', 0):.2f} seconds")

        return session_id


@click.group()
def cli():
    """Serial Trace CLI工具"""
    pass


@cli.command()
@click.argument('name')
@click.option('--port', '-p', default='COM1', help='串口名称 (默认: COM1)')
@click.option('--baud', '-b', default=115200, type=int, help='波特率 (默认: 115200)')
@click.option('--save-path', '-s', default=None, help='数据保存路径')
@click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
def trace(name: str, port: str, baud: int, save_path: str, data_dir: str):
    """运行一次串口数据trace"""
    runner = CLITraceRunner(data_dir)
    session_id = runner.run_trace(name, port, baud, save_path)

    if session_id > 0:
        click.echo(f"\nTrace session saved. Session ID: {session_id}")
    else:
        click.echo("\nTrace failed.", err=True)


@cli.command()
@click.argument('session_id', type=int)
@click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
def view(session_id: int, data_dir: str):
    """查看已有的trace会话"""
    runner = CLITraceRunner(data_dir)
    session = runner.database.get_session(session_id)

    if not session:
        click.echo(f"Session {session_id} not found", err=True)
        return

    click.echo(f"Session: {session['name']}")
    click.echo(f"Created: {session['created_at']}")
    click.echo(f"Port: {session['com_port']}, Baud: {session['baud_rate']}")
    click.echo(f"Status: {session['status']}")
    click.echo(f"Total frames: {session['total_frames']}")
    click.echo("-" * 50)

    frames, _ = runner.database.get_frames(session_id, limit=100)

    for frame in frames:
        click.echo(f"  {frame['timestamp']} | Module:{frame.get('module_id', 'N/A')} | "
                  f"Type:{frame.get('msg_type', 'N/A')} | Seq:{frame.get('seq_num', 'N/A')}")


@cli.command()
@click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
def list(data_dir: str):
    """列出所有trace会话"""
    runner = CLITraceRunner(data_dir)
    sessions = runner.database.get_all_sessions()

    if not sessions:
        click.echo("No trace sessions found")
        return

    click.echo(f"{'ID':<6} {'Name':<20} {'Status':<12} {'Frames':<10} {'Created'}")
    click.echo("-" * 70)

    for session in sessions:
        click.echo(f"{session['id']:<6} {session['name']:<20} {session['status']:<12} "
                  f"{session['total_frames']:<10} {session['created_at'][:19]}")


@cli.command()
@click.argument('session_id', type=int)
@click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
def delete(session_id: int, data_dir: str):
    """删除trace会话"""
    runner = CLITraceRunner(data_dir)
    session = runner.database.get_session(session_id)

    if not session:
        click.echo(f"Session {session_id} not found", err=True)
        return

    if click.confirm(f"Delete session '{session['name']}' and all its data?"):
        runner.trace_manager.stop_trace(session_id)
        runner.database.delete_session(session_id)
        click.echo("Session deleted")


@cli.command()
@click.argument('session_id', type=int)
@click.option('--output', '-o', required=True, help='导出文件路径')
@click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
def export(session_id: int, output: str, data_dir: str):
    """导出会话数据为JSON"""
    runner = CLITraceRunner(data_dir)
    session = runner.database.get_session(session_id)

    if not session:
        click.echo(f"Session {session_id} not found", err=True)
        return

    runner.database.export_session(session_id, output)
    click.echo(f"Session exported to {output}")


@cli.command()
@click.option('--host', '-h', default='0.0.0.0', help='绑定地址')
@click.option('--port', '-p', default=5000, type=int, help='端口号')
@click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
def web(host: str, port: int, data_dir: str):
    """启动Web服务"""
    from .app import run_app
    click.echo(f"Starting web server on {host}:{port}")
    click.echo(f"Data directory: {data_dir}")
    click.echo("Press Ctrl+C to stop")

    run_app(host=host, port=port, data_dir=data_dir)


def main():
    """主入口"""
    cli()


if __name__ == '__main__':
    main()

"""
CLI命令模块
提供命令行接口命令定义
"""

import click
from typing import Optional


class CLIContext:
    """CLI上下文"""
    
    def __init__(self, data_dir: str, trace_service=None):
        self.data_dir = data_dir
        self.trace_service = trace_service


def create_trace_commands(trace_service) -> click.Group:
    """创建trace命令组"""
    @click.group()
    def trace():
        """Trace会话管理命令"""
        pass
    
    @trace.command()
    @click.argument('name')
    @click.option('--port', '-p', default='COM1', help='串口名称 (默认: COM1)')
    @click.option('--baud', '-b', default=115200, type=int, help='波特率 (默认: 115200)')
    @click.option('--save-path', '-s', default=None, help='数据保存路径')
    @click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
    def start(name: str, port: str, baud: int, save_path: str, data_dir: str):
        """开始一次Trace"""
        from .runner import CLITraceRunner
        
        runner = CLITraceRunner(data_dir)
        session_id = runner.run_trace(name, port, baud, save_path)
        
        if session_id > 0:
            click.echo(f"\nTrace会话已创建。Session ID: {session_id}")
        else:
            click.echo("\nTrace失败。", err=True)
    
    return trace


def create_session_commands(trace_service) -> click.Group:
    """创建会话命令组"""
    @click.group()
    def session():
        """会话管理命令"""
        pass
    
    @session.command()
    @click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
    def list(data_dir: str):
        """列出所有会话"""
        from .runner import CLITraceRunner
        
        runner = CLITraceRunner(data_dir)
        sessions = runner.trace_service.get_all_sessions()
        
        if not sessions:
            click.echo("没有找到会话")
            return
        
        click.echo(f"{'ID':<6} {'Name':<20} {'Status':<12} {'Frames':<10} {'Created'}")
        click.echo("-" * 70)
        
        for session in sessions:
            click.echo(f"{session['id']:<6} {session['name']:<20} {session['status']:<12} "
                      f"{session['total_frames']:<10} {session['created_at'][:19]}")
    
    @session.command()
    @click.argument('session_id', type=int)
    @click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
    def view(session_id: int, data_dir: str):
        """查看会话详情"""
        from .runner import CLITraceRunner
        
        runner = CLITraceRunner(data_dir)
        session = runner.trace_service.get_session(session_id)
        
        if not session:
            click.echo(f"会话 {session_id} 不存在", err=True)
            return
        
        click.echo(f"会话: {session['name']}")
        click.echo(f"创建时间: {session['created_at']}")
        click.echo(f"串口: {session['com_port']}, 波特率: {session['baud_rate']}")
        click.echo(f"状态: {session['status']}")
        click.echo(f"总帧数: {session['total_frames']}")
        click.echo("-" * 50)
        
        frames, _ = runner.trace_service.get_frames(session_id, limit=100)
        
        for frame in frames:
            click.echo(f"  {frame['timestamp'][-12:]} | Module:{frame.get('module_id', 'N/A')} | "
                      f"Type:{frame.get('msg_type', 'N/A')} | Seq:{frame.get('seq_num', 'N/A')}")
    
    @session.command()
    @click.argument('session_id', type=int)
    @click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
    def delete(session_id: int, data_dir: str):
        """删除会话"""
        from .runner import CLITraceRunner
        
        runner = CLITraceRunner(data_dir)
        session = runner.trace_service.get_session(session_id)
        
        if not session:
            click.echo(f"会话 {session_id} 不存在", err=True)
            return
        
        if click.confirm(f"删除会话 '{session['name']}' 及其所有数据?"):
            runner.trace_service.delete_session(session_id)
            click.echo("会话已删除")
    
    @session.command()
    @click.argument('session_id', type=int)
    @click.option('--output', '-o', required=True, help='导出文件路径')
    @click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
    def export(session_id: int, output: str, data_dir: str):
        """导出会话数据"""
        from .runner import CLITraceRunner
        
        runner = CLITraceRunner(data_dir)
        success, message = runner.trace_service.export_session(session_id, output)
        
        if success:
            click.echo(message)
        else:
            click.echo(message, err=True)
    
    return session


def create_port_commands() -> click.Group:
    """创建端口命令组"""
    @click.group()
    def port():
        """串口管理命令"""
        pass
    
    @port.command()
    def list():
        """列出可用串口"""
        from serial.tools.list_ports import comports
        
        ports = list(comports())
        
        if not ports:
            click.echo("未找到可用串口")
            return
        
        click.echo(f"{'Port':<10} {'Description':<40}")
        click.echo("-" * 60)
        
        for port in ports:
            click.echo(f"{port.device:<10} {port.description:<40}")
    
    @port.command()
    @click.argument('port_name')
    @click.option('--baud', '-b', default=115200, type=int, help='波特率')
    def test(port_name: str, baud: int):
        """测试串口连接"""
        from .runner import PortTester
        
        tester = PortTester()
        result = tester.test(port_name, baud)
        
        if result['success']:
            click.echo(f"✓ {result['message']}")
            if result['settings']:
                click.echo(f"  波特率: {result['settings']['baudrate']}")
                click.echo(f"  数据位: {result['settings']['bytesize']}")
                click.echo(f"  校验位: {result['settings']['parity']}")
                click.echo(f"  停止位: {result['settings']['stopbits']}")
        else:
            click.echo(f"✗ {result['message']}", err=True)
    
    return port


def create_web_commands() -> click.Group:
    """创建Web服务命令组"""
    @click.group()
    def web():
        """Web服务命令"""
        pass
    
    @web.command()
    @click.option('--host', '-h', default='0.0.0.0', help='绑定地址')
    @click.option('--port', '-p', default=5000, type=int, help='端口号')
    @click.option('--data-dir', '-d', default='./trace_data', help='数据目录')
    @click.option('--debug', '-D', is_flag=True, help='调试模式')
    def start(host: str, port: int, data_dir: str, debug: bool):
        """启动Web服务"""
        from ..app import run_app
        
        click.echo(f"启动Web服务: {host}:{port}")
        click.echo(f"数据目录: {data_dir}")
        click.echo("按 Ctrl+C 停止")
        
        run_app(host=host, port=port, debug=debug, data_dir=data_dir)
    
    return web

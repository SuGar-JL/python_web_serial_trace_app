"""
CLI模块
提供命令行接口
"""

from .commands import (
    create_trace_commands,
    create_session_commands,
    create_port_commands,
    create_web_commands
)


def create_cli() -> __import__('click').Group:
    """创建CLI应用"""
    cli = __import__('click').Group()
    
    trace_cmd = create_trace_commands(None)
    session_cmd = create_session_commands(None)
    port_cmd = create_port_commands()
    web_cmd = create_web_commands()
    
    cli.add_command(trace_cmd)
    cli.add_command(session_cmd)
    cli.add_command(port_cmd)
    cli.add_command(web_cmd)
    
    return cli


def main():
    """CLI主入口"""
    cli = create_cli()
    cli()

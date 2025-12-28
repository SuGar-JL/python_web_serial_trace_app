"""
CLI入口模块
提供命令行接口入口
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from serial_trace.cli import create_cli
from serial_trace.app import run_app


def main():
    """主入口函数"""
    if len(sys.argv) > 1:
        if sys.argv[1] == 'web':
            sys.argv.pop(0)
            data_dir = None
            port = 5000
            i = 0
            while i < len(sys.argv):
                arg = sys.argv[i]
                if arg in ['--port', '-p']:
                    if i + 1 < len(sys.argv):
                        port = int(sys.argv[i + 1])
                    i += 2
                    continue
                elif arg in ['--data-dir', '-d']:
                    if i + 1 < len(sys.argv):
                        data_dir = sys.argv[i + 1]
                    i += 2
                    continue
                i += 1

            run_app(host='0.0.0.0', port=port, debug=True, data_dir=data_dir)
            return

        subcommands = ['trace', 'session', 'port', 'web', 'help']
        if not sys.argv[1].startswith('-') and sys.argv[1].lower() in subcommands:
            cli = create_cli()
            cli()
            return
        elif not sys.argv[1].startswith('-') and sys.argv[1].lower() not in ['--help', '-h']:
            new_argv = ['main.py', 'trace', 'start', sys.argv[1]]
            for i in range(2, len(sys.argv)):
                new_argv.append(sys.argv[i])
            sys.argv = new_argv
            cli = create_cli()
            cli()
            return

    cli = create_cli()
    cli()


if __name__ == '__main__':
    main()

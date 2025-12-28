"""
Flask Web应用主程序
提供REST API接口和Web页面服务
"""

import os
import sys
from pathlib import Path
from flask import Flask, render_template, send_from_directory

from .config.settings import get_data_dir, get_db_path
from .services.trace_service import TraceService
from .api import register_api_blueprints


def create_app(data_dir: str = None) -> Flask:
    """创建Flask应用"""
    base_dir = Path(__file__).parent.parent
    static_folder = base_dir / 'static'
    templates_folder = base_dir / 'templates'

    app = Flask(__name__,
                static_folder=str(static_folder),
                template_folder=str(templates_folder))

    data_dir = data_dir or get_data_dir()
    os.makedirs(data_dir, exist_ok=True)
    db_path = get_db_path()

    app.config['DATA_DIR'] = data_dir
    app.config['DB_PATH'] = db_path

    trace_service = TraceService(data_dir=data_dir, db_path=db_path)
    app.config['TRACE_SERVICE'] = trace_service

    register_api_blueprints(app, trace_service)

    dist_path = static_folder / 'dist'

    @app.route('/')
    def index():
        if (dist_path / 'index.html').exists():
            return send_from_directory(str(dist_path), 'index.html')
        return render_template('index.html')

    @app.route('/assets/<path:filename>')
    def serve_dist(filename):
        dist_assets_path = dist_path / 'assets'
        return send_from_directory(str(dist_assets_path), filename)

    app.send_file_max_age_default = 0

    @app.route('/api/ports')
    def get_ports():
        from serial.tools.list_ports import comports

        ports = []
        for port in comports():
            ports.append({
                "port": port.device,
                "description": port.description
            })
        return ports

    @app.errorhandler(404)
    def not_found(error):
        return {"error": "Not found"}, 404

    @app.errorhandler(500)
    def internal_error(error):
        return {"error": "Internal server error"}, 500

    return app


def run_app(host: str = '0.0.0.0', port: int = 5000, debug: bool = False, data_dir: str = None):
    """运行Flask应用"""
    app = create_app(data_dir)
    app.run(host=host, port=port, debug=debug, threaded=True, use_reloader=False)


if __name__ == '__main__':
    data_dir = sys.argv[1] if len(sys.argv) > 1 else None
    run_app(host='0.0.0.0', port=5000, debug=True, data_dir=data_dir)

"""
API路由模块
提供REST API接口的路由注册
"""

from flask import Blueprint, jsonify
from .sessions import create_sessions_bp
from .frames import create_frames_bp
from .ports import create_ports_bp


def register_api_blueprints(app, trace_service) -> None:
    """注册所有API蓝图"""
    
    app.register_blueprint(create_sessions_bp(trace_service), url_prefix='/api/sessions')
    app.register_blueprint(create_frames_bp(trace_service), url_prefix='/api')
    app.register_blueprint(create_ports_bp(), url_prefix='/api/ports')
    
    @app.route('/api/available-ports')
    def available_ports():
        from serial.tools.list_ports import comports
        
        ports = []
        for port in comports():
            ports.append({
                "port": port.device,
                "description": port.description
            })
        return jsonify(ports)
    
    @app.route('/api/formats')
    def get_formats():
        return jsonify([{
            "name": "trace",
            "description": "默认Trace帧格式",
            "columns": ["timestamp", "module_id", "msg_type", "seq_num", "data_len", "payload"]
        }])

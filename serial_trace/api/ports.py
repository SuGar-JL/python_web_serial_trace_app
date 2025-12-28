"""
端口API路由模块
提供串口管理REST API接口
"""

from flask import Blueprint, jsonify, request
import serial
from serial import Serial


def create_ports_bp() -> Blueprint:
    """创建端口蓝图"""
    bp = Blueprint('ports', __name__)

    @bp.route('', methods=['GET'])
    def get_ports():
        """获取可用串口列表"""
        from serial.tools.list_ports import comports

        ports = []
        for port in comports():
            ports.append({
                "port": port.device,
                "description": port.description,
                "hwid": port.hwid
            })

        return jsonify(ports)

    @bp.route('/test', methods=['POST'])
    def test_port():
        """测试串口连接"""
        from serial import Serial
        from serial.tools.list_ports import comports
        import time

        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400

        port_name = data.get('port')
        if not port_name:
            return jsonify({"error": "未指定串口"}), 400

        baud_rate = data.get('baud_rate', 115200)
        timeout = data.get('timeout', 1.0)

        result = {
            "port": port_name,
            "success": False,
            "message": "",
            "settings": None
        }

        try:
            with Serial(
                port=port_name,
                baudrate=baud_rate,
                bytesize=8,
                parity=serial.PARITY_NONE,
                stopbits=1,
                timeout=timeout,
                write_timeout=1.0
            ) as ser:
                result["success"] = True
                result["message"] = "端口打开成功"
                result["settings"] = {
                    "baudrate": ser.baudrate,
                    "bytesize": ser.bytesize,
                    "parity": ser.parity,
                    "stopbits": ser.stopbits
                }

        except Exception as e:
            result["message"] = str(e)

        return jsonify(result)

    return bp

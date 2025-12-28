"""
会话API路由模块
提供Trace会话管理的REST API接口
"""

from flask import Blueprint, request, jsonify
from typing import Dict, Any


def create_sessions_bp(trace_service) -> Blueprint:
    """创建会话蓝图"""
    bp = Blueprint('sessions', __name__)
    
    @bp.route('', methods=['GET'])
    def list_sessions():
        """列出所有会话"""
        sessions = trace_service.get_all_sessions()
        return jsonify(sessions)
    
    @bp.route('', methods=['POST'])
    def create_session():
        """创建新会话"""
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        name = data.get('name', '').strip()
        if not name:
            return jsonify({"error": "会话名称不能为空"}), 400
        
        try:
            session_id, message = trace_service.create_session(
                name=name,
                com_port=data.get('com_port', ''),
                baud_rate=data.get('baud_rate', 115200),
                save_path=data.get('save_path'),
                frame_format=data.get('frame_format', 'trace')
            )
            return jsonify({"session_id": session_id, "message": message}), 201
        
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/<int:session_id>', methods=['GET'])
    def get_session(session_id):
        """获取会话详情"""
        session = trace_service.get_session(session_id)
        if not session:
            return jsonify({"error": "会话不存在"}), 404
        return jsonify(session)
    
    @bp.route('/<int:session_id>', methods=['DELETE'])
    def delete_session(session_id):
        """删除会话"""
        success, message = trace_service.delete_session(session_id)
        if not success:
            return jsonify({"error": message}), 404
        return jsonify({"message": message})
    
    @bp.route('/<int:session_id>/start', methods=['POST'])
    def start_trace(session_id):
        """开始Trace"""
        data = request.get_json() or {}
        
        success, message = trace_service.start_trace(
            session_id=session_id,
            com_port=data.get('com_port'),
            baud_rate=data.get('baud_rate'),
            data_bits=data.get('data_bits', 8),
            stop_bits=data.get('stop_bits', 1),
            parity=data.get('parity', 'none')
        )
        
        if success:
            return jsonify({"message": message, "session_id": session_id})
        else:
            return jsonify({"error": message}), 500
    
    @bp.route('/<int:session_id>/stop', methods=['POST'])
    def stop_trace(session_id):
        """停止Trace"""
        stats = trace_service.stop_trace(session_id)
        if stats:
            return jsonify({"message": "Trace已停止", "stats": stats})
        else:
            return jsonify({"message": "没有活动的Trace"})
    
    @bp.route('/<int:session_id>/stats', methods=['GET'])
    def get_stats(session_id):
        """获取会话统计"""
        stats = trace_service.get_session_stats(session_id)
        if "error" in stats:
            return jsonify(stats), 404
        return jsonify(stats)
    
    @bp.route('/<int:session_id>/export', methods=['POST'])
    def export_session(session_id):
        """导出会话"""
        data = request.get_json() or {}
        export_path = data.get('path')
        
        success, message = trace_service.export_session(session_id, export_path)
        if success:
            return jsonify({"message": message})
        else:
            return jsonify({"error": message}), 500
    
    @bp.route('/<int:session_id>/import', methods=['POST'])
    def import_session(session_id):
        """导入会话（需要上传文件）"""
        if 'file' not in request.files:
            return jsonify({"error": "没有上传文件"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "未选择文件"}), 400
        
        import tempfile
        import os
        
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                file.save(f.name)
                temp_path = f.name
            
            try:
                new_session_id, message = trace_service.import_session(
                    temp_path,
                    new_name=f"{session_id}_imported"
                )
                return jsonify({"message": message, "new_session_id": new_session_id})
            finally:
                os.unlink(temp_path)
        
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/<int:session_id>/highlights', methods=['GET'])
    def get_highlights(session_id):
        """获取高亮列表"""
        session = trace_service.get_session(session_id)
        if not session:
            return jsonify({"error": "会话不存在"}), 404
        
        highlights = trace_service.get_highlights(session_id)
        return jsonify(highlights)
    
    @bp.route('/<int:session_id>/highlights', methods=['POST'])
    def add_highlight(session_id):
        """添加高亮"""
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        session = trace_service.get_session(session_id)
        if not session:
            return jsonify({"error": "会话不存在"}), 404
        
        try:
            highlight_id, message = trace_service.add_highlight(
                session_id=session_id,
                row_id=data.get('row_id', 0),
                column_name=data.get('column_name', ''),
                color=data.get('color', '#ffff00'),
                is_column=data.get('is_column', False)
            )
            return jsonify({"highlight_id": highlight_id, "message": message}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/<int:session_id>/highlights/<int:highlight_id>', methods=['DELETE'])
    def remove_highlight(session_id, highlight_id):
        """删除高亮"""
        session = trace_service.get_session(session_id)
        if not session:
            return jsonify({"error": "会话不存在"}), 404
        
        success, message = trace_service.remove_highlight(highlight_id)
        return jsonify({"message": message})
    
    return bp

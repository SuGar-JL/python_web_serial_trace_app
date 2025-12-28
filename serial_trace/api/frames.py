"""
帧数据API路由模块
提供帧数据查询和管理REST API接口
"""

from flask import Blueprint, request, jsonify
from typing import Dict, Any


def create_frames_bp(trace_service) -> Blueprint:
    """创建帧数据蓝图"""
    bp = Blueprint('frames', __name__)
    
    @bp.route('/<int:session_id>', methods=['GET'])
    def get_frames(session_id):
        """获取帧数据列表"""
        session = trace_service.get_session(session_id)
        if not session:
            return jsonify({"error": "会话不存在"}), 404
        
        offset = request.args.get('offset', 0, type=int)
        limit = min(request.args.get('limit', 1000, type=int), 10000)
        
        filters = {}
        if request.args.get('module_id'):
            filters['module_id'] = request.args.get('module_id', type=int)
        if request.args.get('msg_type'):
            filters['msg_type'] = request.args.get('msg_type', type=int)
        if request.args.get('search'):
            filters['search_text'] = request.args.get('search')
        
        frames, total = trace_service.get_frames(
            session_id,
            offset=offset,
            limit=limit,
            filters=filters if filters else None
        )
        
        return jsonify({
            "frames": frames,
            "total": total,
            "offset": offset,
            "limit": limit
        })
    
    return bp

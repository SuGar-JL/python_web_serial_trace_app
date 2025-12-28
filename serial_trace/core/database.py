"""
数据库管理模块
使用SQLite轻量级数据库存储Trace数据
"""

import os
import json
import sqlite3
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path


class TraceSession:
    """Trace会话数据类"""
    
    def __init__(self, id: int, name: str, created_at: str, save_path: str,
                 com_port: str, baud_rate: int, frame_format: str,
                 status: str = "created", total_frames: int = 0):
        self.id = id
        self.name = name
        self.created_at = created_at
        self.save_path = save_path
        self.com_port = com_port
        self.baud_rate = baud_rate
        self.frame_format = frame_format
        self.status = status
        self.total_frames = total_frames
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at,
            "save_path": self.save_path,
            "com_port": self.com_port,
            "baud_rate": self.baud_rate,
            "frame_format": self.frame_format,
            "status": self.status,
            "total_frames": self.total_frames
        }


class SQLiteManager:
    """SQLite数据库管理器"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self) -> None:
        """初始化数据库表"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trace_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    save_path TEXT NOT NULL,
                    com_port TEXT,
                    baud_rate INTEGER DEFAULT 115200,
                    frame_format TEXT DEFAULT 'trace',
                    status TEXT DEFAULT 'created',
                    total_frames INTEGER DEFAULT 0
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trace_frames (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    raw_data TEXT,
                    module_id INTEGER,
                    msg_type INTEGER,
                    seq_num INTEGER,
                    data_len INTEGER,
                    payload TEXT,
                    FOREIGN KEY (session_id) REFERENCES trace_sessions(id) ON DELETE CASCADE
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS frame_highlights (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    row_id INTEGER NOT NULL,
                    column_name TEXT NOT NULL,
                    color TEXT NOT NULL DEFAULT '#ffff00',
                    is_column INTEGER DEFAULT 0,
                    FOREIGN KEY (session_id) REFERENCES trace_sessions(id) ON DELETE CASCADE
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_frames_session 
                ON trace_frames(session_id)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_frames_timestamp 
                ON trace_frames(session_id, timestamp)
            """)
            
            conn.commit()
    
    def create_session(self, name: str, save_path: str,
                       com_port: str, baud_rate: int,
                       frame_format: str) -> int:
        """创建新会话"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO trace_sessions 
                (name, created_at, save_path, com_port, baud_rate, frame_format)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, datetime.now().isoformat(), save_path, com_port, baud_rate, frame_format))
            
            return cursor.lastrowid
    
    def get_session(self, session_id: int) -> Optional[Dict[str, Any]]:
        """获取会话信息"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM trace_sessions WHERE id = ?", (session_id,))
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row[0],
                    "name": row[1],
                    "created_at": row[2],
                    "save_path": row[3],
                    "com_port": row[4],
                    "baud_rate": row[5],
                    "frame_format": row[6],
                    "status": row[7],
                    "total_frames": row[8]
                }
            return None
    
    def get_session_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取会话"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM trace_sessions WHERE name = ?", (name,))
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row[0],
                    "name": row[1],
                    "created_at": row[2],
                    "save_path": row[3],
                    "com_port": row[4],
                    "baud_rate": row[5],
                    "frame_format": row[6],
                    "status": row[7],
                    "total_frames": row[8]
                }
            return None
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """获取所有会话"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM trace_sessions ORDER BY created_at DESC")
            
            sessions = []
            for row in cursor.fetchall():
                sessions.append({
                    "id": row[0],
                    "name": row[1],
                    "created_at": row[2],
                    "save_path": row[3],
                    "com_port": row[4],
                    "baud_rate": row[5],
                    "frame_format": row[6],
                    "status": row[7],
                    "total_frames": row[8]
                })
            
            return sessions
    
    def update_session_status(self, session_id: int, status: str, 
                              total_frames: int = None) -> None:
        """更新会话状态"""
        with sqlite3.connect(self.db_path) as conn:
            if total_frames is not None:
                conn.execute("""
                    UPDATE trace_sessions 
                    SET status = ?, total_frames = ?
                    WHERE id = ?
                """, (status, total_frames, session_id))
            else:
                conn.execute("""
                    UPDATE trace_sessions SET status = ? WHERE id = ?
                """, (status, session_id))
            
            conn.commit()
    
    def delete_session(self, session_id: int) -> None:
        """删除会话"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM frame_highlights WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM trace_frames WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM trace_sessions WHERE id = ?", (session_id,))
            conn.commit()
    
    def add_frame(self, session_id: int, frame_data: Dict[str, Any]) -> int:
        """添加帧数据"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO trace_frames 
                (session_id, timestamp, raw_data, module_id, msg_type, seq_num, data_len, payload)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                frame_data.get('received_at', datetime.now().isoformat()),
                frame_data.get('raw_data', ''),
                frame_data.get('module_id'),
                frame_data.get('msg_type'),
                frame_data.get('seq_num'),
                frame_data.get('data_len'),
                frame_data.get('payload', '')
            ))
            
            frame_id = cursor.lastrowid
            
            conn.execute("""
                UPDATE trace_sessions 
                SET total_frames = total_frames + 1 
                WHERE id = ?
            """, (session_id,))
            
            conn.commit()
            return frame_id
    
    def get_frames(self, session_id: int, 
                   offset: int = 0, limit: int = 1000,
                   filters: Dict[str, Any] = None) -> Tuple[List[Dict[str, Any]], int]:
        """获取帧数据"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            where_clauses = ["session_id = ?"]
            params = [session_id]
            
            if filters:
                if 'module_id' in filters:
                    where_clauses.append("module_id = ?")
                    params.append(filters['module_id'])
                if 'msg_type' in filters:
                    where_clauses.append("msg_type = ?")
                    params.append(filters['msg_type'])
                if 'search_text' in filters:
                    where_clauses.append("(payload LIKE ? OR raw_data LIKE ?)")
                    params.extend([f"%{filters['search_text']}%", f"%{filters['search_text']}%"])
            
            where_sql = " AND ".join(where_clauses)
            
            count_cursor = conn.execute(
                f"SELECT COUNT(*) FROM trace_frames WHERE {where_sql}",
                params
            )
            total = count_cursor.fetchone()[0]
            
            params.append(limit)
            params.append(offset)
            
            cursor = conn.execute(f"""
                SELECT * FROM trace_frames 
                WHERE {where_sql}
                ORDER BY timestamp ASC
                LIMIT ? OFFSET ?
            """, params)
            
            frames = []
            for row in cursor.fetchall():
                frame = dict(row)
                frame['id'] = row['id']
                frames.append(frame)
            
            return frames, total
    
    def add_highlight(self, session_id: int, row_id: int,
                      column_name: str, color: str,
                      is_column: bool = False) -> int:
        """添加高亮"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO frame_highlights 
                (session_id, row_id, column_name, color, is_column)
                VALUES (?, ?, ?, ?, ?)
            """, (session_id, row_id, column_name, color, 1 if is_column else 0))
            
            conn.commit()
            return cursor.lastrowid
    
    def get_highlights(self, session_id: int) -> List[Dict[str, Any]]:
        """获取高亮列表"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM frame_highlights 
                WHERE session_id = ?
                ORDER BY id
            """, (session_id,))
            
            highlights = []
            for row in cursor.fetchall():
                highlights.append({
                    "id": row[0],
                    "row_id": row[2],
                    "column_name": row[3],
                    "color": row[4],
                    "is_column": bool(row[5])
                })
            
            return highlights
    
    def remove_highlight(self, highlight_id: int) -> None:
        """删除高亮"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM frame_highlights WHERE id = ?", (highlight_id,))
            conn.commit()
    
    def export_session(self, session_id: int, export_path: str) -> None:
        """导出会话为JSON"""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        frames, _ = self.get_frames(session_id, limit=100000)
        highlights = self.get_highlights(session_id)
        
        export_data = {
            "session": session,
            "frames": frames,
            "highlights": highlights,
            "exported_at": datetime.now().isoformat()
        }
        
        os.makedirs(os.path.dirname(export_path), exist_ok=True)
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
    
    def import_session(self, file_path: str, new_name: str = None) -> int:
        """从JSON导入会话"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        session = data.get('session', {})
        frames = data.get('frames', [])
        
        if new_name is None:
            new_name = session.get('name', 'imported')
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO trace_sessions 
                (name, created_at, save_path, com_port, baud_rate, frame_format, status, total_frames)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                new_name,
                session.get('created_at', datetime.now().isoformat()),
                session.get('save_path', './data'),
                session.get('com_port', ''),
                session.get('baud_rate', 115200),
                session.get('frame_format', 'trace'),
                'imported',
                len(frames)
            ))
            
            new_session_id = cursor.lastrowid
            
            for frame in frames:
                conn.execute("""
                    INSERT INTO trace_frames 
                    (session_id, timestamp, raw_data, module_id, msg_type, seq_num, data_len, payload)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    new_session_id,
                    frame.get('timestamp', datetime.now().isoformat()),
                    frame.get('raw_data', ''),
                    frame.get('module_id'),
                    frame.get('msg_type'),
                    frame.get('seq_num'),
                    frame.get('data_len'),
                    frame.get('payload', '')
                ))
            
            conn.commit()
        
        return new_session_id

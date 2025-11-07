"""元数据存储接口和实现"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class MetadataStore:
    """元数据存储类"""
    
    def __init__(self, db_path: str):
        """初始化元数据存储"""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        logger.info(f"SQLite 元数据存储初始化: {db_path}")
    
    def _create_tables(self) -> None:
        """创建数据表"""
        cursor = self.conn.cursor()
        
        # 项目表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                project_name TEXT,
                project_path TEXT,
                language_distribution TEXT,
                total_files INTEGER,
                total_lines INTEGER,
                last_analyzed TEXT,
                metadata TEXT
            )
        ''')
        
        # 文件表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                file_id TEXT PRIMARY KEY,
                project_id TEXT,
                file_path TEXT,
                file_type TEXT,
                language TEXT,
                size INTEGER,
                lines_of_code INTEGER,
                last_modified TEXT,
                content_hash TEXT,
                metadata TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(project_id)
            )
        ''')
        
        # 代码块表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS code_blocks (
                block_id TEXT PRIMARY KEY,
                project_id TEXT,
                file_path TEXT,
                block_type TEXT,
                name TEXT,
                line_range TEXT,
                summary TEXT,
                metadata TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(project_id)
            )
        ''')
        
        self.conn.commit()
    
    def save_project(self, project_data: Dict[str, Any]) -> None:
        """保存项目元数据"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO projects 
            (project_id, project_name, project_path, language_distribution, 
             total_files, total_lines, last_analyzed, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            project_data['project_id'],
            project_data['project_name'],
            project_data['project_path'],
            json.dumps(project_data.get('language_distribution', {})),
            project_data.get('total_files', 0),
            project_data.get('total_lines', 0),
            project_data.get('last_analyzed', ''),
            json.dumps(project_data.get('metadata', {}))
        ))
        self.conn.commit()
    
    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """获取项目元数据"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM projects WHERE project_id = ?', (project_id,))
        row = cursor.fetchone()
        
        if row:
            return {
                'project_id': row['project_id'],
                'project_name': row['project_name'],
                'project_path': row['project_path'],
                'language_distribution': json.loads(row['language_distribution']),
                'total_files': row['total_files'],
                'total_lines': row['total_lines'],
                'last_analyzed': row['last_analyzed'],
                'metadata': json.loads(row['metadata'])
            }
        return None
    
    def save_file(self, file_data: Dict[str, Any]) -> None:
        """保存文件元数据"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO files 
            (file_id, project_id, file_path, file_type, language, 
             size, lines_of_code, last_modified, content_hash, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            file_data['file_id'],
            file_data['project_id'],
            file_data['file_path'],
            file_data['file_type'],
            file_data.get('language', ''),
            file_data.get('size', 0),
            file_data.get('lines_of_code', 0),
            file_data.get('last_modified', ''),
            file_data.get('content_hash', ''),
            json.dumps(file_data.get('metadata', {}))
        ))
        self.conn.commit()
    
    def get_files(self, project_id: str) -> List[Dict[str, Any]]:
        """获取项目的所有文件"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM files WHERE project_id = ?', (project_id,))
        rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    def close(self) -> None:
        """关闭数据库连接"""
        self.conn.close()


def get_metadata_store() -> MetadataStore:
    """获取元数据存储实例"""
    return MetadataStore(settings.sqlite_db_path)
"""元数据存储接口和实现"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class MetadataStore:
    """元数据存储类"""
    
    def __init__(self, db_path: str):
        """初始化元数据存储"""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        logger.info(f"SQLite 元数据存储初始化: {db_path}")
    
    def _create_tables(self) -> None:
        """创建数据表"""
        cursor = self.conn.cursor()
        
        # 项目表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                project_name TEXT,
                project_path TEXT,
                language_distribution TEXT,
                total_files INTEGER,
                total_lines INTEGER,
                last_analyzed TEXT,
                metadata TEXT
            )
        ''')
        
        # 文件表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                file_id TEXT PRIMARY KEY,
                project_id TEXT,
                file_path TEXT,
                file_type TEXT,
                language TEXT,
                size INTEGER,
                lines_of_code INTEGER,
                last_modified TEXT,
                content_hash TEXT,
                metadata TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(project_id)
            )
        ''')
        
        # 代码块表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS code_blocks (
                block_id TEXT PRIMARY KEY,
                project_id TEXT,
                file_path TEXT,
                block_type TEXT,
                name TEXT,
                line_range TEXT,
                summary TEXT,
                metadata TEXT,
                FOREIGN KEY (project_id) REFERENCES projects(project_id)
            )
        ''')
        
        self.conn.commit()
    
    def save_project(self, project_data: Dict[str, Any]) -> None:
        """保存项目元数据"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO projects 
            (project_id, project_name, project_path, language_distribution, 
             total_files, total_lines, last_analyzed, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            project_data['project_id'],
            project_data['project_name'],
            project_data['project_path'],
            json.dumps(project_data.get('language_distribution', {})),
            project_data.get('total_files', 0),
            project_data.get('total_lines', 0),
            project_data.get('last_analyzed', ''),
            json.dumps(project_data.get('metadata', {}))
        ))
        self.conn.commit()
    
    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """获取项目元数据"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM projects WHERE project_id = ?', (project_id,))
        row = cursor.fetchone()
        
        if row:
            return {
                'project_id': row['project_id'],
                'project_name': row['project_name'],
                'project_path': row['project_path'],
                'language_distribution': json.loads(row['language_distribution']),
                'total_files': row['total_files'],
                'total_lines': row['total_lines'],
                'last_analyzed': row['last_analyzed'],
                'metadata': json.loads(row['metadata'])
            }
        return None
    
    def save_file(self, file_data: Dict[str, Any]) -> None:
        """保存文件元数据"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO files 
            (file_id, project_id, file_path, file_type, language, 
             size, lines_of_code, last_modified, content_hash, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            file_data['file_id'],
            file_data['project_id'],
            file_data['file_path'],
            file_data['file_type'],
            file_data.get('language', ''),
            file_data.get('size', 0),
            file_data.get('lines_of_code', 0),
            file_data.get('last_modified', ''),
            file_data.get('content_hash', ''),
            json.dumps(file_data.get('metadata', {}))
        ))
        self.conn.commit()
    
    def get_files(self, project_id: str) -> List[Dict[str, Any]]:
        """获取项目的所有文件"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM files WHERE project_id = ?', (project_id,))
        rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    def close(self) -> None:
        """关闭数据库连接"""
        self.conn.close()


def get_metadata_store() -> MetadataStore:
    """获取元数据存储实例"""
    return MetadataStore(settings.sqlite_db_path)

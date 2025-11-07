"""数据流分析器 - 追踪变量和数据结构(简化版本)"""

import re
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class DataFlowAnalyzer:
    """数据流分析器类"""
    
    # 变量定义模式
    VARIABLE_PATTERNS = {
        'Python': [
            r'^\s*([a-zA-Z_]\w*)\s*=\s*(.+)',
        ],
        'JavaScript': [
            r'^\s*(?:const|let|var)\s+([a-zA-Z_]\w*)\s*=\s*(.+)',
        ],
        'TypeScript': [
            r'^\s*(?:const|let|var)\s+([a-zA-Z_]\w*)\s*:\s*\w+\s*=\s*(.+)',
        ],
        'Java': [
            r'^\s*(?:\w+\s+)+([a-zA-Z_]\w*)\s*=\s*(.+);',
        ],
    }
    
    def __init__(self, project_path: str):
        """初始化数据流分析器"""
        self.project_path = Path(project_path).resolve()
        self.variables: Dict[str, List[Dict]] = defaultdict(list)
        self.data_structures: Dict[str, List[Dict]] = defaultdict(list)
    
    def analyze_file(self, file_path: Path, language: str) -> Dict:
        """
        分析单个文件的数据流
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            数据流分析结果
        """
        if language not in self.VARIABLE_PATTERNS:
            return {}
        
        variables = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                for line_num, line in enumerate(lines, start=1):
                    for pattern in self.VARIABLE_PATTERNS[language]:
                        match = re.match(pattern, line)
                        if match:
                            var_name = match.group(1)
                            var_value = match.group(2).strip()
                            
                            variables.append({
                                'name': var_name,
                                'line': line_num,
                                'value': var_value
                            })
        
        except Exception as e:
            logger.warning(f"数据流分析失败 {file_path}: {e}")
        
        return {'variables': variables}
    
    def analyze_project(self, files: List) -> Dict:
        """分析整个项目的数据流"""
        logger.info("开始分析数据流")
        
        results = {}
        
        for file_metadata in files:
            if file_metadata.language:
                file_path = self.project_path / file_metadata.file_path
                result = self.analyze_file(file_path, file_metadata.language)
                if result.get('variables'):
                    results[file_metadata.file_path] = result
        
        logger.info(f"数据流分析完成: {len(results)} 个文件")
        return results
"""数据流分析器 - 追踪变量和数据结构(简化版本)"""

import re
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class DataFlowAnalyzer:
    """数据流分析器类"""
    
    # 变量定义模式
    VARIABLE_PATTERNS = {
        'Python': [
            r'^\s*([a-zA-Z_]\w*)\s*=\s*(.+)',
        ],
        'JavaScript': [
            r'^\s*(?:const|let|var)\s+([a-zA-Z_]\w*)\s*=\s*(.+)',
        ],
        'TypeScript': [
            r'^\s*(?:const|let|var)\s+([a-zA-Z_]\w*)\s*:\s*\w+\s*=\s*(.+)',
        ],
        'Java': [
            r'^\s*(?:\w+\s+)+([a-zA-Z_]\w*)\s*=\s*(.+);',
        ],
    }
    
    def __init__(self, project_path: str):
        """初始化数据流分析器"""
        self.project_path = Path(project_path).resolve()
        self.variables: Dict[str, List[Dict]] = defaultdict(list)
        self.data_structures: Dict[str, List[Dict]] = defaultdict(list)
    
    def analyze_file(self, file_path: Path, language: str) -> Dict:
        """
        分析单个文件的数据流
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            数据流分析结果
        """
        if language not in self.VARIABLE_PATTERNS:
            return {}
        
        variables = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                for line_num, line in enumerate(lines, start=1):
                    for pattern in self.VARIABLE_PATTERNS[language]:
                        match = re.match(pattern, line)
                        if match:
                            var_name = match.group(1)
                            var_value = match.group(2).strip()
                            
                            variables.append({
                                'name': var_name,
                                'line': line_num,
                                'value': var_value
                            })
        
        except Exception as e:
            logger.warning(f"数据流分析失败 {file_path}: {e}")
        
        return {'variables': variables}
    
    def analyze_project(self, files: List) -> Dict:
        """分析整个项目的数据流"""
        logger.info("开始分析数据流")
        
        results = {}
        
        for file_metadata in files:
            if file_metadata.language:
                file_path = self.project_path / file_metadata.file_path
                result = self.analyze_file(file_path, file_metadata.language)
                if result.get('variables'):
                    results[file_metadata.file_path] = result
        
        logger.info(f"数据流分析完成: {len(results)} 个文件")
        return results

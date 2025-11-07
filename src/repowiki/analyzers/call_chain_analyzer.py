"""调用链分析器 - 识别函数定义和调用关系"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict

from repowiki.core.models import FunctionNode, ClassNode, CallEdge
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class CallChainAnalyzer:
    """调用链分析器类"""
    
    # 函数定义模式(多语言)
    FUNCTION_PATTERNS = {
        'Python': [
            r'^\s*def\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*async\s+def\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'JavaScript': [
            r'^\s*function\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*const\s+([a-zA-Z_]\w*)\s*=\s*\((.*?)\)\s*=>',
            r'^\s*([a-zA-Z_]\w*)\s*\((.*?)\)\s*{',
        ],
        'TypeScript': [
            r'^\s*function\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*const\s+([a-zA-Z_]\w*)\s*=\s*\((.*?)\)\s*=>',
            r'^\s*async\s+function\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'Java': [
            r'^\s*(?:public|private|protected|static|\s)*\s+\w+\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'Go': [
            r'^\s*func\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*func\s+\(\w+\s+\*?\w+\)\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'C++': [
            r'^\s*\w+\s+([a-zA-Z_]\w*)\s*\((.*?)\)\s*{',
        ],
    }
    
    # 类定义模式
    CLASS_PATTERNS = {
        'Python': [r'^\s*class\s+([a-zA-Z_]\w*)(?:\((.*?)\))?:'],
        'JavaScript': [r'^\s*class\s+([a-zA-Z_]\w*)(?:\s+extends\s+([a-zA-Z_]\w*))?'],
        'TypeScript': [r'^\s*class\s+([a-zA-Z_]\w*)(?:\s+extends\s+([a-zA-Z_]\w*))?'],
        'Java': [r'^\s*(?:public|private|protected)?\s*class\s+([a-zA-Z_]\w*)(?:\s+extends\s+([a-zA-Z_]\w*))?'],
        'Go': [r'^\s*type\s+([a-zA-Z_]\w*)\s+struct'],
    }
    
    # 函数调用模式
    CALL_PATTERN = r'([a-zA-Z_]\w*)\s*\('
    
    def __init__(self, project_path: str):
        """
        初始化调用链分析器
        
        Args:
            project_path: 项目根目录路径
        """
        self.project_path = Path(project_path).resolve()
        self.functions: Dict[str, List[FunctionNode]] = defaultdict(list)
        self.classes: Dict[str, List[ClassNode]] = defaultdict(list)
        self.calls: List[CallEdge] = []
        
    def _extract_functions(self, file_path: Path, language: str) -> List[FunctionNode]:
        """
        提取文件中的函数定义
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            函数节点列表
        """
        if language not in self.FUNCTION_PATTERNS:
            return []
        
        functions: List[FunctionNode] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                for line_num, line in enumerate(lines, start=1):
                    for pattern in self.FUNCTION_PATTERNS[language]:
                        match = re.match(pattern, line)
                        if match:
                            func_name = match.group(1)
                            params_str = match.group(2) if len(match.groups()) > 1 else ""
                            params = [p.strip() for p in params_str.split(',') if p.strip()]
                            
                            # 查找函数结束行(简化:向下扫描直到找到缩进减少)
                            end_line = self._find_block_end(lines, line_num, language)
                            
                            # 提取文档字符串
                            docstring = self._extract_docstring(lines, line_num, language)
                            
                            function = FunctionNode(
                                function_name=func_name,
                                file_path=str(file_path.relative_to(self.project_path)),
                                start_line=line_num,
                                end_line=end_line,
                                parameters=params,
                                docstring=docstring
                            )
                            functions.append(function)
                            break
        
        except Exception as e:
            logger.warning(f"提取函数失败 {file_path}: {e}")
        
        return functions
    
    def _extract_classes(self, file_path: Path, language: str) -> List[ClassNode]:
        """
        提取文件中的类定义
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            类节点列表
        """
        if language not in self.CLASS_PATTERNS:
            return []
        
        classes: List[ClassNode] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                for line_num, line in enumerate(lines, start=1):
                    for pattern in self.CLASS_PATTERNS[language]:
                        match = re.match(pattern, line)
                        if match:
                            class_name = match.group(1)
                            parent_class = match.group(2) if len(match.groups()) > 1 else None
                            
                            # 查找类结束行
                            end_line = self._find_block_end(lines, line_num, language)
                            
                            # 提取类内的方法
                            methods = self._extract_class_methods(
                                lines, line_num, end_line, language
                            )
                            
                            # 提取文档字符串
                            docstring = self._extract_docstring(lines, line_num, language)
                            
                            class_node = ClassNode(
                                class_name=class_name,
                                file_path=str(file_path.relative_to(self.project_path)),
                                start_line=line_num,
                                end_line=end_line,
                                methods=[m[0] for m in methods],
                                parent_classes=[parent_class] if parent_class else [],
                                docstring=docstring
                            )
                            classes.append(class_node)
                            break
        
        except Exception as e:
            logger.warning(f"提取类失败 {file_path}: {e}")
        
        return classes
    
    def _find_block_end(self, lines: List[str], start_line: int, language: str) -> int:
        """
        查找代码块的结束行
        
        Args:
            lines: 文件所有行
            start_line: 起始行号(1-based)
            language: 编程语言
            
        Returns:
            结束行号
        """
        if language == 'Python':
            # Python 使用缩进
            start_indent = len(lines[start_line - 1]) - len(lines[start_line - 1].lstrip())
            
            for i in range(start_line, len(lines)):
                line = lines[i]
                if line.strip() and not line.strip().startswith('#'):
                    indent = len(line) - len(line.lstrip())
                    if indent <= start_indent and i > start_line:
                        return i
            
            return len(lines)
        
        else:
            # 其他语言使用大括号
            brace_count = 0
            started = False
            
            for i in range(start_line - 1, len(lines)):
                line = lines[i]
                
                for char in line:
                    if char == '{':
                        brace_count += 1
                        started = True
                    elif char == '}':
                        brace_count -= 1
                        
                if started and brace_count == 0:
                    return i + 1
            
            return len(lines)
    
    def _extract_docstring(self, lines: List[str], start_line: int, language: str) -> Optional[str]:
        """
        提取文档字符串
        
        Args:
            lines: 文件所有行
            start_line: 函数/类定义行号(1-based)
            language: 编程语言
            
        Returns:
            文档字符串
        """
        if language == 'Python':
            # 查找下一行的三引号文档字符串
            if start_line < len(lines):
                next_line = lines[start_line].strip()
                if next_line.startswith('"""') or next_line.startswith("'''"):
                    quote = '"""' if next_line.startswith('"""') else "'''"
                    docstring_lines = [next_line.replace(quote, '')]
                    
                    for i in range(start_line + 1, len(lines)):
                        line = lines[i]
                        if quote in line:
                            docstring_lines.append(line.split(quote)[0])
                            break
                        docstring_lines.append(line.strip())
                    
                    return ' '.join(docstring_lines).strip()
        
        elif language in ['JavaScript', 'TypeScript', 'Java']:
            # 查找上方的 /** */ 注释
            for i in range(start_line - 2, max(0, start_line - 10), -1):
                line = lines[i].strip()
                if line.startswith('/**'):
                    doc_lines = []
                    for j in range(i, start_line):
                        doc_line = lines[j].strip()
                        if doc_line:
                            doc_lines.append(doc_line.lstrip('/*').rstrip('*/').strip())
                    return ' '.join(doc_lines)
        
        return None
    
    def _extract_class_methods(
        self, 
        lines: List[str], 
        class_start: int, 
        class_end: int,
        language: str
    ) -> List[Tuple[str, int]]:
        """
        提取类中的方法
        
        Args:
            lines: 文件所有行
            class_start: 类起始行号
            class_end: 类结束行号
            language: 编程语言
            
        Returns:
            方法列表 [(method_name, line_number)]
        """
        methods: List[Tuple[str, int]] = []
        
        if language not in self.FUNCTION_PATTERNS:
            return methods
        
        for line_num in range(class_start, min(class_end, len(lines))):
            line = lines[line_num]
            
            for pattern in self.FUNCTION_PATTERNS[language]:
                match = re.match(pattern, line)
                if match:
                    method_name = match.group(1)
                    methods.append((method_name, line_num + 1))
                    break
        
        return methods
    
    def _find_function_calls(self, file_path: Path, func: FunctionNode) -> List[CallEdge]:
        """
        查找函数中的调用
        
        Args:
            file_path: 文件路径
            func: 函数节点
            
        Returns:
            调用边列表
        """
        calls: List[CallEdge] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                # 分析函数体内的调用
                for line_num in range(func.start_line, min(func.end_line, len(lines))):
                    line = lines[line_num]
                    
                    # 查找函数调用
                    matches = re.finditer(self.CALL_PATTERN, line)
                    for match in matches:
                        callee_name = match.group(1)
                        
                        # 过滤关键字和内置函数
                        if callee_name not in ['if', 'for', 'while', 'return', 'print']:
                            call_edge = CallEdge(
                                caller=f"{func.file_path}::{func.function_name}",
                                callee=callee_name,
                                call_site_line=line_num + 1,
                                call_type="direct"
                            )
                            calls.append(call_edge)
        
        except Exception as e:
            logger.warning(f"查找函数调用失败 {file_path}: {e}")
        
        return calls
    
    def analyze_file(self, file_path: Path, language: str) -> None:
        """
        分析单个文件
        
        Args:
            file_path: 文件路径
            language: 编程语言
        """
        rel_path = str(file_path.relative_to(self.project_path))
        
        # 提取函数
        functions = self._extract_functions(file_path, language)
        if functions:
            self.functions[rel_path].extend(functions)
            
            # 分析函数调用
            for func in functions:
                calls = self._find_function_calls(file_path, func)
                self.calls.extend(calls)
        
        # 提取类
        classes = self._extract_classes(file_path, language)
        if classes:
            self.classes[rel_path].extend(classes)
    
    def analyze_project(self, files: List) -> Dict:
        """
        分析整个项目的调用链
        
        Args:
            files: 文件元数据列表
            
        Returns:
            分析结果字典
        """
        logger.info("开始分析调用链")
        
        for file_metadata in files:
            if file_metadata.language:
                file_path = self.project_path / file_metadata.file_path
                self.analyze_file(file_path, file_metadata.language)
        
        logger.info(
            f"调用链分析完成: {len(self.functions)} 个文件, "
            f"{sum(len(funcs) for funcs in self.functions.values())} 个函数, "
            f"{len(self.calls)} 个调用关系"
        )
        
        return {
            'functions': dict(self.functions),
            'classes': dict(self.classes),
            'calls': self.calls
        }
    
    def find_callers(self, function_name: str) -> List[CallEdge]:
        """
        查找调用指定函数的位置
        
        Args:
            function_name: 函数名
            
        Returns:
            调用边列表
        """
        return [call for call in self.calls if call.callee == function_name]
    
    def find_callees(self, function_identifier: str) -> List[CallEdge]:
        """
        查找指定函数调用的其他函数
        
        Args:
            function_identifier: 函数标识符(file_path::function_name)
            
        Returns:
            调用边列表
        """
        return [call for call in self.calls if call.caller == function_identifier]
"""调用链分析器 - 识别函数定义和调用关系"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict

from repowiki.core.models import FunctionNode, ClassNode, CallEdge
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class CallChainAnalyzer:
    """调用链分析器类"""
    
    # 函数定义模式(多语言)
    FUNCTION_PATTERNS = {
        'Python': [
            r'^\s*def\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*async\s+def\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'JavaScript': [
            r'^\s*function\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*const\s+([a-zA-Z_]\w*)\s*=\s*\((.*?)\)\s*=>',
            r'^\s*([a-zA-Z_]\w*)\s*\((.*?)\)\s*{',
        ],
        'TypeScript': [
            r'^\s*function\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*const\s+([a-zA-Z_]\w*)\s*=\s*\((.*?)\)\s*=>',
            r'^\s*async\s+function\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'Java': [
            r'^\s*(?:public|private|protected|static|\s)*\s+\w+\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'Go': [
            r'^\s*func\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
            r'^\s*func\s+\(\w+\s+\*?\w+\)\s+([a-zA-Z_]\w*)\s*\((.*?)\)',
        ],
        'C++': [
            r'^\s*\w+\s+([a-zA-Z_]\w*)\s*\((.*?)\)\s*{',
        ],
    }
    
    # 类定义模式
    CLASS_PATTERNS = {
        'Python': [r'^\s*class\s+([a-zA-Z_]\w*)(?:\((.*?)\))?:'],
        'JavaScript': [r'^\s*class\s+([a-zA-Z_]\w*)(?:\s+extends\s+([a-zA-Z_]\w*))?'],
        'TypeScript': [r'^\s*class\s+([a-zA-Z_]\w*)(?:\s+extends\s+([a-zA-Z_]\w*))?'],
        'Java': [r'^\s*(?:public|private|protected)?\s*class\s+([a-zA-Z_]\w*)(?:\s+extends\s+([a-zA-Z_]\w*))?'],
        'Go': [r'^\s*type\s+([a-zA-Z_]\w*)\s+struct'],
    }
    
    # 函数调用模式
    CALL_PATTERN = r'([a-zA-Z_]\w*)\s*\('
    
    def __init__(self, project_path: str):
        """
        初始化调用链分析器
        
        Args:
            project_path: 项目根目录路径
        """
        self.project_path = Path(project_path).resolve()
        self.functions: Dict[str, List[FunctionNode]] = defaultdict(list)
        self.classes: Dict[str, List[ClassNode]] = defaultdict(list)
        self.calls: List[CallEdge] = []
        
    def _extract_functions(self, file_path: Path, language: str) -> List[FunctionNode]:
        """
        提取文件中的函数定义
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            函数节点列表
        """
        if language not in self.FUNCTION_PATTERNS:
            return []
        
        functions: List[FunctionNode] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                for line_num, line in enumerate(lines, start=1):
                    for pattern in self.FUNCTION_PATTERNS[language]:
                        match = re.match(pattern, line)
                        if match:
                            func_name = match.group(1)
                            params_str = match.group(2) if len(match.groups()) > 1 else ""
                            params = [p.strip() for p in params_str.split(',') if p.strip()]
                            
                            # 查找函数结束行(简化:向下扫描直到找到缩进减少)
                            end_line = self._find_block_end(lines, line_num, language)
                            
                            # 提取文档字符串
                            docstring = self._extract_docstring(lines, line_num, language)
                            
                            function = FunctionNode(
                                function_name=func_name,
                                file_path=str(file_path.relative_to(self.project_path)),
                                start_line=line_num,
                                end_line=end_line,
                                parameters=params,
                                docstring=docstring
                            )
                            functions.append(function)
                            break
        
        except Exception as e:
            logger.warning(f"提取函数失败 {file_path}: {e}")
        
        return functions
    
    def _extract_classes(self, file_path: Path, language: str) -> List[ClassNode]:
        """
        提取文件中的类定义
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            类节点列表
        """
        if language not in self.CLASS_PATTERNS:
            return []
        
        classes: List[ClassNode] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                for line_num, line in enumerate(lines, start=1):
                    for pattern in self.CLASS_PATTERNS[language]:
                        match = re.match(pattern, line)
                        if match:
                            class_name = match.group(1)
                            parent_class = match.group(2) if len(match.groups()) > 1 else None
                            
                            # 查找类结束行
                            end_line = self._find_block_end(lines, line_num, language)
                            
                            # 提取类内的方法
                            methods = self._extract_class_methods(
                                lines, line_num, end_line, language
                            )
                            
                            # 提取文档字符串
                            docstring = self._extract_docstring(lines, line_num, language)
                            
                            class_node = ClassNode(
                                class_name=class_name,
                                file_path=str(file_path.relative_to(self.project_path)),
                                start_line=line_num,
                                end_line=end_line,
                                methods=[m[0] for m in methods],
                                parent_classes=[parent_class] if parent_class else [],
                                docstring=docstring
                            )
                            classes.append(class_node)
                            break
        
        except Exception as e:
            logger.warning(f"提取类失败 {file_path}: {e}")
        
        return classes
    
    def _find_block_end(self, lines: List[str], start_line: int, language: str) -> int:
        """
        查找代码块的结束行
        
        Args:
            lines: 文件所有行
            start_line: 起始行号(1-based)
            language: 编程语言
            
        Returns:
            结束行号
        """
        if language == 'Python':
            # Python 使用缩进
            start_indent = len(lines[start_line - 1]) - len(lines[start_line - 1].lstrip())
            
            for i in range(start_line, len(lines)):
                line = lines[i]
                if line.strip() and not line.strip().startswith('#'):
                    indent = len(line) - len(line.lstrip())
                    if indent <= start_indent and i > start_line:
                        return i
            
            return len(lines)
        
        else:
            # 其他语言使用大括号
            brace_count = 0
            started = False
            
            for i in range(start_line - 1, len(lines)):
                line = lines[i]
                
                for char in line:
                    if char == '{':
                        brace_count += 1
                        started = True
                    elif char == '}':
                        brace_count -= 1
                        
                if started and brace_count == 0:
                    return i + 1
            
            return len(lines)
    
    def _extract_docstring(self, lines: List[str], start_line: int, language: str) -> Optional[str]:
        """
        提取文档字符串
        
        Args:
            lines: 文件所有行
            start_line: 函数/类定义行号(1-based)
            language: 编程语言
            
        Returns:
            文档字符串
        """
        if language == 'Python':
            # 查找下一行的三引号文档字符串
            if start_line < len(lines):
                next_line = lines[start_line].strip()
                if next_line.startswith('"""') or next_line.startswith("'''"):
                    quote = '"""' if next_line.startswith('"""') else "'''"
                    docstring_lines = [next_line.replace(quote, '')]
                    
                    for i in range(start_line + 1, len(lines)):
                        line = lines[i]
                        if quote in line:
                            docstring_lines.append(line.split(quote)[0])
                            break
                        docstring_lines.append(line.strip())
                    
                    return ' '.join(docstring_lines).strip()
        
        elif language in ['JavaScript', 'TypeScript', 'Java']:
            # 查找上方的 /** */ 注释
            for i in range(start_line - 2, max(0, start_line - 10), -1):
                line = lines[i].strip()
                if line.startswith('/**'):
                    doc_lines = []
                    for j in range(i, start_line):
                        doc_line = lines[j].strip()
                        if doc_line:
                            doc_lines.append(doc_line.lstrip('/*').rstrip('*/').strip())
                    return ' '.join(doc_lines)
        
        return None
    
    def _extract_class_methods(
        self, 
        lines: List[str], 
        class_start: int, 
        class_end: int,
        language: str
    ) -> List[Tuple[str, int]]:
        """
        提取类中的方法
        
        Args:
            lines: 文件所有行
            class_start: 类起始行号
            class_end: 类结束行号
            language: 编程语言
            
        Returns:
            方法列表 [(method_name, line_number)]
        """
        methods: List[Tuple[str, int]] = []
        
        if language not in self.FUNCTION_PATTERNS:
            return methods
        
        for line_num in range(class_start, min(class_end, len(lines))):
            line = lines[line_num]
            
            for pattern in self.FUNCTION_PATTERNS[language]:
                match = re.match(pattern, line)
                if match:
                    method_name = match.group(1)
                    methods.append((method_name, line_num + 1))
                    break
        
        return methods
    
    def _find_function_calls(self, file_path: Path, func: FunctionNode) -> List[CallEdge]:
        """
        查找函数中的调用
        
        Args:
            file_path: 文件路径
            func: 函数节点
            
        Returns:
            调用边列表
        """
        calls: List[CallEdge] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                # 分析函数体内的调用
                for line_num in range(func.start_line, min(func.end_line, len(lines))):
                    line = lines[line_num]
                    
                    # 查找函数调用
                    matches = re.finditer(self.CALL_PATTERN, line)
                    for match in matches:
                        callee_name = match.group(1)
                        
                        # 过滤关键字和内置函数
                        if callee_name not in ['if', 'for', 'while', 'return', 'print']:
                            call_edge = CallEdge(
                                caller=f"{func.file_path}::{func.function_name}",
                                callee=callee_name,
                                call_site_line=line_num + 1,
                                call_type="direct"
                            )
                            calls.append(call_edge)
        
        except Exception as e:
            logger.warning(f"查找函数调用失败 {file_path}: {e}")
        
        return calls
    
    def analyze_file(self, file_path: Path, language: str) -> None:
        """
        分析单个文件
        
        Args:
            file_path: 文件路径
            language: 编程语言
        """
        rel_path = str(file_path.relative_to(self.project_path))
        
        # 提取函数
        functions = self._extract_functions(file_path, language)
        if functions:
            self.functions[rel_path].extend(functions)
            
            # 分析函数调用
            for func in functions:
                calls = self._find_function_calls(file_path, func)
                self.calls.extend(calls)
        
        # 提取类
        classes = self._extract_classes(file_path, language)
        if classes:
            self.classes[rel_path].extend(classes)
    
    def analyze_project(self, files: List) -> Dict:
        """
        分析整个项目的调用链
        
        Args:
            files: 文件元数据列表
            
        Returns:
            分析结果字典
        """
        logger.info("开始分析调用链")
        
        for file_metadata in files:
            if file_metadata.language:
                file_path = self.project_path / file_metadata.file_path
                self.analyze_file(file_path, file_metadata.language)
        
        logger.info(
            f"调用链分析完成: {len(self.functions)} 个文件, "
            f"{sum(len(funcs) for funcs in self.functions.values())} 个函数, "
            f"{len(self.calls)} 个调用关系"
        )
        
        return {
            'functions': dict(self.functions),
            'classes': dict(self.classes),
            'calls': self.calls
        }
    
    def find_callers(self, function_name: str) -> List[CallEdge]:
        """
        查找调用指定函数的位置
        
        Args:
            function_name: 函数名
            
        Returns:
            调用边列表
        """
        return [call for call in self.calls if call.callee == function_name]
    
    def find_callees(self, function_identifier: str) -> List[CallEdge]:
        """
        查找指定函数调用的其他函数
        
        Args:
            function_identifier: 函数标识符(file_path::function_name)
            
        Returns:
            调用边列表
        """
        return [call for call in self.calls if call.caller == function_identifier]

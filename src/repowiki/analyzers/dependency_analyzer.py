"""依赖分析器 - 解析文件导入和模块依赖关系"""

import re
from pathlib import Path
from typing import Dict, List, Set, Tuple
from collections import defaultdict

from repowiki.core.models import DependencyEdge, FileMetadata
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class DependencyAnalyzer:
    """依赖分析器类"""
    
    # 不同语言的导入模式
    IMPORT_PATTERNS = {
        'Python': [
            r'^\s*import\s+([a-zA-Z_][\w.]*)',
            r'^\s*from\s+([a-zA-Z_][\w.]*)\s+import\s+(.*)',
        ],
        'JavaScript': [
            r'^\s*import\s+.*\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'^\s*import\s+[\'"]([^\'"]+)[\'"]',
            r'^\s*require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
        ],
        'TypeScript': [
            r'^\s*import\s+.*\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'^\s*import\s+[\'"]([^\'"]+)[\'"]',
        ],
        'Java': [
            r'^\s*import\s+([a-zA-Z_][\w.]*);',
        ],
        'Go': [
            r'^\s*import\s+"([^"]+)"',
            r'^\s*import\s+\(\s*"([^"]+)"\s*\)',
        ],
        'C++': [
            r'^\s*#include\s+[<"]([^>"]+)[>"]',
        ],
        'C': [
            r'^\s*#include\s+[<"]([^>"]+)[>"]',
        ],
    }
    
    def __init__(self, project_path: str):
        """
        初始化依赖分析器
        
        Args:
            project_path: 项目根目录路径
        """
        self.project_path = Path(project_path).resolve()
        self.dependencies: Dict[str, List[DependencyEdge]] = defaultdict(list)
        self.external_dependencies: Dict[str, Set[str]] = defaultdict(set)
    
    def _parse_imports(self, file_path: Path, language: str) -> List[Tuple[str, List[str]]]:
        """
        解析文件中的导入语句
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            导入的模块和符号列表 [(module, [symbols])]
        """
        if language not in self.IMPORT_PATTERNS:
            return []
        
        imports: List[Tuple[str, List[str]]] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
                for pattern in self.IMPORT_PATTERNS[language]:
                    matches = re.finditer(pattern, content, re.MULTILINE)
                    
                    for match in matches:
                        module = match.group(1)
                        symbols = []
                        
                        # 对于 from ... import ... 语句,提取导入的符号
                        if len(match.groups()) > 1:
                            symbols_str = match.group(2)
                            symbols = [s.strip() for s in symbols_str.split(',')]
                        
                        imports.append((module, symbols))
        
        except Exception as e:
            logger.warning(f"解析导入失败 {file_path}: {e}")
        
        return imports
    
    def _is_internal_import(self, module: str, file_path: Path, language: str) -> bool:
        """
        判断是否为内部导入
        
        Args:
            module: 模块名
            file_path: 当前文件路径
            language: 编程语言
            
        Returns:
            是否为内部导入
        """
        # Python: 相对导入或项目内模块
        if language == 'Python':
            if module.startswith('.'):
                return True
            # 检查是否存在对应的 .py 文件
            module_path = self.project_path / module.replace('.', '/')
            return (module_path.with_suffix('.py').exists() or 
                    (module_path / '__init__.py').exists())
        
        # JavaScript/TypeScript: 相对路径导入
        if language in ['JavaScript', 'TypeScript']:
            return module.startswith('.') or module.startswith('/')
        
        # Java: 项目包名
        if language == 'Java':
            # 简化判断:不是以常见库前缀开头的认为是内部导入
            external_prefixes = ['java.', 'javax.', 'org.', 'com.']
            return not any(module.startswith(prefix) for prefix in external_prefixes)
        
        # 其他语言默认判断
        return module.startswith('.')
    
    def _resolve_module_path(self, module: str, file_path: Path, language: str) -> str:
        """
        解析模块的实际文件路径
        
        Args:
            module: 模块名
            file_path: 导入该模块的文件路径
            language: 编程语言
            
        Returns:
            模块的相对路径
        """
        if language == 'Python':
            if module.startswith('.'):
                # 相对导入
                base_dir = file_path.parent
                module_parts = module.lstrip('.').split('.')
                target_path = base_dir.joinpath(*module_parts)
            else:
                # 绝对导入
                module_parts = module.split('.')
                target_path = self.project_path.joinpath(*module_parts)
            
            # 查找对应文件
            if target_path.with_suffix('.py').exists():
                return str(target_path.with_suffix('.py').relative_to(self.project_path))
            elif (target_path / '__init__.py').exists():
                return str((target_path / '__init__.py').relative_to(self.project_path))
        
        elif language in ['JavaScript', 'TypeScript']:
            if module.startswith('.'):
                # 相对导入
                base_dir = file_path.parent
                target_path = (base_dir / module).resolve()
                
                # 尝试不同扩展名
                for ext in ['.js', '.ts', '.jsx', '.tsx', '/index.js', '/index.ts']:
                    full_path = target_path.with_suffix(ext) if '/' not in ext else Path(str(target_path) + ext)
                    if full_path.exists():
                        return str(full_path.relative_to(self.project_path))
        
        return module
    
    def analyze_file(self, file_metadata: FileMetadata) -> List[DependencyEdge]:
        """
        分析单个文件的依赖关系
        
        Args:
            file_metadata: 文件元数据
            
        Returns:
            依赖边列表
        """
        if not file_metadata.language:
            return []
        
        file_path = self.project_path / file_metadata.file_path
        imports = self._parse_imports(file_path, file_metadata.language)
        
        edges: List[DependencyEdge] = []
        
        for module, symbols in imports:
            is_internal = self._is_internal_import(module, file_path, file_metadata.language)
            
            if is_internal:
                # 内部依赖
                target_path = self._resolve_module_path(module, file_path, file_metadata.language)
                
                edge = DependencyEdge(
                    source=file_metadata.file_path,
                    target=target_path,
                    imported_symbols=symbols,
                    import_type="static"
                )
                edges.append(edge)
            else:
                # 外部依赖
                self.external_dependencies[file_metadata.file_path].add(module)
        
        return edges
    
    def analyze_project(self, files: List[FileMetadata]) -> Dict[str, List[DependencyEdge]]:
        """
        分析整个项目的依赖关系
        
        Args:
            files: 文件元数据列表
            
        Returns:
            依赖图字典 {source_file: [edges]}
        """
        logger.info(f"开始分析项目依赖关系")
        
        for file_metadata in files:
            edges = self.analyze_file(file_metadata)
            if edges:
                self.dependencies[file_metadata.file_path].extend(edges)
        
        logger.info(f"依赖分析完成: {len(self.dependencies)} 个文件有依赖关系")
        
        return dict(self.dependencies)
    
    def detect_circular_dependencies(self) -> List[List[str]]:
        """
        检测循环依赖
        
        Returns:
            循环依赖路径列表
        """
        cycles: List[List[str]] = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        
        def dfs(node: str, path: List[str]) -> None:
            """深度优先搜索检测环"""
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for edge in self.dependencies.get(node, []):
                target = edge.target
                
                if target not in visited:
                    dfs(target, path.copy())
                elif target in rec_stack:
                    # 发现环
                    cycle_start = path.index(target)
                    cycle = path[cycle_start:] + [target]
                    if cycle not in cycles:
                        cycles.append(cycle)
            
            rec_stack.remove(node)
        
        for file_path in self.dependencies.keys():
            if file_path not in visited:
                dfs(file_path, [])
        
        return cycles
    
    def calculate_coupling_score(self, source: str, target: str) -> float:
        """
        计算两个模块之间的耦合度
        
        Args:
            source: 源文件路径
            target: 目标文件路径
            
        Returns:
            耦合度分数 (0-1)
        """
        # 统计依赖强度
        dependency_count = 0
        total_symbols = 0
        
        for edge in self.dependencies.get(source, []):
            if edge.target == target:
                dependency_count += 1
                total_symbols += len(edge.imported_symbols)
        
        # 简单的耦合度计算:基于依赖次数和导入符号数量
        score = min(1.0, (dependency_count * 0.3 + total_symbols * 0.1))
        return score
    
    def get_module_dependencies(self, directory: str) -> Dict[str, Set[str]]:
        """
        获取模块级别的依赖关系
        
        Args:
            directory: 模块目录
            
        Returns:
            模块依赖字典 {module: {dependencies}}
        """
        module_deps: Dict[str, Set[str]] = defaultdict(set)
        
        for source, edges in self.dependencies.items():
            source_module = str(Path(source).parent)
            
            for edge in edges:
                target_module = str(Path(edge.target).parent)
                
                if source_module != target_module:
                    module_deps[source_module].add(target_module)
        
        return dict(module_deps)
"""依赖分析器 - 解析文件导入和模块依赖关系"""

import re
from pathlib import Path
from typing import Dict, List, Set, Tuple
from collections import defaultdict

from repowiki.core.models import DependencyEdge, FileMetadata
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class DependencyAnalyzer:
    """依赖分析器类"""
    
    # 不同语言的导入模式
    IMPORT_PATTERNS = {
        'Python': [
            r'^\s*import\s+([a-zA-Z_][\w.]*)',
            r'^\s*from\s+([a-zA-Z_][\w.]*)\s+import\s+(.*)',
        ],
        'JavaScript': [
            r'^\s*import\s+.*\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'^\s*import\s+[\'"]([^\'"]+)[\'"]',
            r'^\s*require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
        ],
        'TypeScript': [
            r'^\s*import\s+.*\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'^\s*import\s+[\'"]([^\'"]+)[\'"]',
        ],
        'Java': [
            r'^\s*import\s+([a-zA-Z_][\w.]*);',
        ],
        'Go': [
            r'^\s*import\s+"([^"]+)"',
            r'^\s*import\s+\(\s*"([^"]+)"\s*\)',
        ],
        'C++': [
            r'^\s*#include\s+[<"]([^>"]+)[>"]',
        ],
        'C': [
            r'^\s*#include\s+[<"]([^>"]+)[>"]',
        ],
    }
    
    def __init__(self, project_path: str):
        """
        初始化依赖分析器
        
        Args:
            project_path: 项目根目录路径
        """
        self.project_path = Path(project_path).resolve()
        self.dependencies: Dict[str, List[DependencyEdge]] = defaultdict(list)
        self.external_dependencies: Dict[str, Set[str]] = defaultdict(set)
    
    def _parse_imports(self, file_path: Path, language: str) -> List[Tuple[str, List[str]]]:
        """
        解析文件中的导入语句
        
        Args:
            file_path: 文件路径
            language: 编程语言
            
        Returns:
            导入的模块和符号列表 [(module, [symbols])]
        """
        if language not in self.IMPORT_PATTERNS:
            return []
        
        imports: List[Tuple[str, List[str]]] = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
                for pattern in self.IMPORT_PATTERNS[language]:
                    matches = re.finditer(pattern, content, re.MULTILINE)
                    
                    for match in matches:
                        module = match.group(1)
                        symbols = []
                        
                        # 对于 from ... import ... 语句,提取导入的符号
                        if len(match.groups()) > 1:
                            symbols_str = match.group(2)
                            symbols = [s.strip() for s in symbols_str.split(',')]
                        
                        imports.append((module, symbols))
        
        except Exception as e:
            logger.warning(f"解析导入失败 {file_path}: {e}")
        
        return imports
    
    def _is_internal_import(self, module: str, file_path: Path, language: str) -> bool:
        """
        判断是否为内部导入
        
        Args:
            module: 模块名
            file_path: 当前文件路径
            language: 编程语言
            
        Returns:
            是否为内部导入
        """
        # Python: 相对导入或项目内模块
        if language == 'Python':
            if module.startswith('.'):
                return True
            # 检查是否存在对应的 .py 文件
            module_path = self.project_path / module.replace('.', '/')
            return (module_path.with_suffix('.py').exists() or 
                    (module_path / '__init__.py').exists())
        
        # JavaScript/TypeScript: 相对路径导入
        if language in ['JavaScript', 'TypeScript']:
            return module.startswith('.') or module.startswith('/')
        
        # Java: 项目包名
        if language == 'Java':
            # 简化判断:不是以常见库前缀开头的认为是内部导入
            external_prefixes = ['java.', 'javax.', 'org.', 'com.']
            return not any(module.startswith(prefix) for prefix in external_prefixes)
        
        # 其他语言默认判断
        return module.startswith('.')
    
    def _resolve_module_path(self, module: str, file_path: Path, language: str) -> str:
        """
        解析模块的实际文件路径
        
        Args:
            module: 模块名
            file_path: 导入该模块的文件路径
            language: 编程语言
            
        Returns:
            模块的相对路径
        """
        if language == 'Python':
            if module.startswith('.'):
                # 相对导入
                base_dir = file_path.parent
                module_parts = module.lstrip('.').split('.')
                target_path = base_dir.joinpath(*module_parts)
            else:
                # 绝对导入
                module_parts = module.split('.')
                target_path = self.project_path.joinpath(*module_parts)
            
            # 查找对应文件
            if target_path.with_suffix('.py').exists():
                return str(target_path.with_suffix('.py').relative_to(self.project_path))
            elif (target_path / '__init__.py').exists():
                return str((target_path / '__init__.py').relative_to(self.project_path))
        
        elif language in ['JavaScript', 'TypeScript']:
            if module.startswith('.'):
                # 相对导入
                base_dir = file_path.parent
                target_path = (base_dir / module).resolve()
                
                # 尝试不同扩展名
                for ext in ['.js', '.ts', '.jsx', '.tsx', '/index.js', '/index.ts']:
                    full_path = target_path.with_suffix(ext) if '/' not in ext else Path(str(target_path) + ext)
                    if full_path.exists():
                        return str(full_path.relative_to(self.project_path))
        
        return module
    
    def analyze_file(self, file_metadata: FileMetadata) -> List[DependencyEdge]:
        """
        分析单个文件的依赖关系
        
        Args:
            file_metadata: 文件元数据
            
        Returns:
            依赖边列表
        """
        if not file_metadata.language:
            return []
        
        file_path = self.project_path / file_metadata.file_path
        imports = self._parse_imports(file_path, file_metadata.language)
        
        edges: List[DependencyEdge] = []
        
        for module, symbols in imports:
            is_internal = self._is_internal_import(module, file_path, file_metadata.language)
            
            if is_internal:
                # 内部依赖
                target_path = self._resolve_module_path(module, file_path, file_metadata.language)
                
                edge = DependencyEdge(
                    source=file_metadata.file_path,
                    target=target_path,
                    imported_symbols=symbols,
                    import_type="static"
                )
                edges.append(edge)
            else:
                # 外部依赖
                self.external_dependencies[file_metadata.file_path].add(module)
        
        return edges
    
    def analyze_project(self, files: List[FileMetadata]) -> Dict[str, List[DependencyEdge]]:
        """
        分析整个项目的依赖关系
        
        Args:
            files: 文件元数据列表
            
        Returns:
            依赖图字典 {source_file: [edges]}
        """
        logger.info(f"开始分析项目依赖关系")
        
        for file_metadata in files:
            edges = self.analyze_file(file_metadata)
            if edges:
                self.dependencies[file_metadata.file_path].extend(edges)
        
        logger.info(f"依赖分析完成: {len(self.dependencies)} 个文件有依赖关系")
        
        return dict(self.dependencies)
    
    def detect_circular_dependencies(self) -> List[List[str]]:
        """
        检测循环依赖
        
        Returns:
            循环依赖路径列表
        """
        cycles: List[List[str]] = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        
        def dfs(node: str, path: List[str]) -> None:
            """深度优先搜索检测环"""
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for edge in self.dependencies.get(node, []):
                target = edge.target
                
                if target not in visited:
                    dfs(target, path.copy())
                elif target in rec_stack:
                    # 发现环
                    cycle_start = path.index(target)
                    cycle = path[cycle_start:] + [target]
                    if cycle not in cycles:
                        cycles.append(cycle)
            
            rec_stack.remove(node)
        
        for file_path in self.dependencies.keys():
            if file_path not in visited:
                dfs(file_path, [])
        
        return cycles
    
    def calculate_coupling_score(self, source: str, target: str) -> float:
        """
        计算两个模块之间的耦合度
        
        Args:
            source: 源文件路径
            target: 目标文件路径
            
        Returns:
            耦合度分数 (0-1)
        """
        # 统计依赖强度
        dependency_count = 0
        total_symbols = 0
        
        for edge in self.dependencies.get(source, []):
            if edge.target == target:
                dependency_count += 1
                total_symbols += len(edge.imported_symbols)
        
        # 简单的耦合度计算:基于依赖次数和导入符号数量
        score = min(1.0, (dependency_count * 0.3 + total_symbols * 0.1))
        return score
    
    def get_module_dependencies(self, directory: str) -> Dict[str, Set[str]]:
        """
        获取模块级别的依赖关系
        
        Args:
            directory: 模块目录
            
        Returns:
            模块依赖字典 {module: {dependencies}}
        """
        module_deps: Dict[str, Set[str]] = defaultdict(set)
        
        for source, edges in self.dependencies.items():
            source_module = str(Path(source).parent)
            
            for edge in edges:
                target_module = str(Path(edge.target).parent)
                
                if source_module != target_module:
                    module_deps[source_module].add(target_module)
        
        return dict(module_deps)

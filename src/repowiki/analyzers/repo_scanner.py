"""仓库扫描器 - 扫描项目文件并提取元数据"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set
import pathspec

from repowiki.core.models import FileMetadata, FileType, ProjectMetadata
from repowiki.utils.helpers import (
    calculate_file_hash, 
    detect_language, 
    count_lines,
    generate_id,
    setup_logger
)


logger = setup_logger(__name__)


class RepoScanner:
    """仓库扫描器类"""
    
    # 源代码文件扩展名
    SOURCE_EXTENSIONS = {
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.hpp',
        '.go', '.rs', '.rb', '.php', '.swift', '.kt', '.scala', '.cs', '.vb',
        '.m', '.mm', '.r', '.jl', '.dart', '.lua', '.perl', '.pl'
    }
    
    # 配置文件
    CONFIG_FILES = {
        'package.json', 'pom.xml', 'build.gradle', 'requirements.txt', 
        'Pipfile', 'Cargo.toml', 'go.mod', 'setup.py', 'pyproject.toml',
        '.env', 'config.yml', 'config.yaml', 'settings.json'
    }
    
    # 文档文件扩展名
    DOC_EXTENSIONS = {'.md', '.rst', '.txt', '.adoc'}
    
    # 测试文件模式
    TEST_PATTERNS = ['test_*.py', '*_test.py', '*.test.js', '*.spec.js', '*Test.java']
    
    # 默认排除目录
    DEFAULT_EXCLUDES = {
        'node_modules', '.git', '.svn', '.hg', '__pycache__', '.pytest_cache',
        'venv', 'env', '.venv', 'dist', 'build', 'target', '.idea', '.vscode',
        'coverage', '.next', '.nuxt', 'out'
    }
    
    def __init__(
        self, 
        project_path: str,
        exclude_patterns: Optional[List[str]] = None,
        respect_gitignore: bool = True
    ):
        """
        初始化仓库扫描器
        
        Args:
            project_path: 项目根目录路径
            exclude_patterns: 额外的排除模式列表
            respect_gitignore: 是否遵循 .gitignore 规则
        """
        self.project_path = Path(project_path).resolve()
        self.exclude_patterns = exclude_patterns or []
        self.respect_gitignore = respect_gitignore
        self.gitignore_spec = self._load_gitignore() if respect_gitignore else None
        
    def _load_gitignore(self) -> Optional[pathspec.PathSpec]:
        """加载 .gitignore 规则"""
        gitignore_path = self.project_path / '.gitignore'
        if gitignore_path.exists():
            try:
                with open(gitignore_path, 'r') as f:
                    patterns = f.read().splitlines()
                return pathspec.PathSpec.from_lines('gitwildmatch', patterns)
            except Exception as e:
                logger.warning(f"无法加载 .gitignore: {e}")
        return None
    
    def _should_exclude(self, path: Path) -> bool:
        """判断路径是否应该被排除"""
        # 检查默认排除目录
        for part in path.parts:
            if part in self.DEFAULT_EXCLUDES:
                return True
        
        # 检查 gitignore 规则
        if self.gitignore_spec:
            try:
                rel_path = path.relative_to(self.project_path)
                if self.gitignore_spec.match_file(str(rel_path)):
                    return True
            except ValueError:
                pass
        
        return False
    
    def _classify_file(self, file_path: Path) -> FileType:
        """分类文件类型"""
        # 配置文件
        if file_path.name in self.CONFIG_FILES:
            return FileType.CONFIG
        
        # 文档文件
        if file_path.suffix.lower() in self.DOC_EXTENSIONS:
            return FileType.DOCUMENT
        
        # 测试文件
        for pattern in self.TEST_PATTERNS:
            if file_path.match(pattern):
                return FileType.TEST
        
        # 构建脚本
        if file_path.name in {'Makefile', 'Dockerfile', 'docker-compose.yml'}:
            return FileType.BUILD
        
        # 源代码文件
        if file_path.suffix.lower() in self.SOURCE_EXTENSIONS:
            return FileType.SOURCE
        
        return FileType.OTHER
    
    def scan_file(self, file_path: Path, project_id: str) -> Optional[FileMetadata]:
        """
        扫描单个文件并提取元数据
        
        Args:
            file_path: 文件路径
            project_id: 项目ID
            
        Returns:
            文件元数据对象,如果文件应被排除则返回 None
        """
        if self._should_exclude(file_path):
            return None
        
        try:
            stat = file_path.stat()
            rel_path = str(file_path.relative_to(self.project_path))
            
            file_metadata = FileMetadata(
                file_id=generate_id("file"),
                project_id=project_id,
                file_path=rel_path,
                file_type=self._classify_file(file_path),
                language=detect_language(file_path),
                size=stat.st_size,
                lines_of_code=count_lines(file_path),
                last_modified=datetime.fromtimestamp(stat.st_mtime),
                content_hash=calculate_file_hash(file_path),
                parent_directory=str(file_path.parent.relative_to(self.project_path))
            )
            
            return file_metadata
            
        except Exception as e:
            logger.error(f"扫描文件失败 {file_path}: {e}")
            return None
    
    def scan(self) -> ProjectMetadata:
        """
        扫描整个项目
        
        Returns:
            项目元数据对象
        """
        logger.info(f"开始扫描项目: {self.project_path}")
        
        project_id = generate_id("project")
        files: List[FileMetadata] = []
        language_stats: Dict[str, int] = {}
        total_lines = 0
        
        # 递归遍历所有文件
        for root, dirs, filenames in os.walk(self.project_path):
            # 过滤目录
            dirs[:] = [d for d in dirs if not self._should_exclude(Path(root) / d)]
            
            for filename in filenames:
                file_path = Path(root) / filename
                file_metadata = self.scan_file(file_path, project_id)
                
                if file_metadata:
                    files.append(file_metadata)
                    
                    # 统计语言分布
                    if file_metadata.language:
                        language_stats[file_metadata.language] = (
                            language_stats.get(file_metadata.language, 0) + 
                            file_metadata.lines_of_code
                        )
                    
                    total_lines += file_metadata.lines_of_code
        
        logger.info(f"扫描完成: 共 {len(files)} 个文件, {total_lines} 行代码")
        
        project_metadata = ProjectMetadata(
            project_id=project_id,
            project_name=self.project_path.name,
            project_path=str(self.project_path),
            language_distribution=language_stats,
            total_files=len(files),
            total_lines=total_lines,
            last_analyzed=datetime.now(),
            metadata={"files": [f.dict() for f in files]}
        )
        
        return project_metadata
    
    def get_file_tree(self) -> Dict:
        """
        获取项目文件树结构
        
        Returns:
            文件树字典
        """
        tree: Dict = {"name": self.project_path.name, "children": []}
        
        def add_to_tree(path: Path, node: Dict) -> None:
            """递归构建树结构"""
            if path == self.project_path:
                return
            
            rel_path = path.relative_to(self.project_path)
            parts = rel_path.parts
            
            current = node
            for part in parts[:-1]:
                # 查找或创建中间节点
                found = False
                for child in current["children"]:
                    if child["name"] == part:
                        current = child
                        found = True
                        break
                
                if not found:
                    new_node = {"name": part, "children": []}
                    current["children"].append(new_node)
                    current = new_node
            
            # 添加文件节点
            file_node = {
                "name": parts[-1],
                "type": "file" if path.is_file() else "directory",
                "path": str(rel_path)
            }
            
            if path.is_dir():
                file_node["children"] = []
            
            current["children"].append(file_node)
        
        # 构建树
        for root, dirs, files in os.walk(self.project_path):
            root_path = Path(root)
            if self._should_exclude(root_path):
                continue
                
            for dirname in dirs:
                dir_path = root_path / dirname
                if not self._should_exclude(dir_path):
                    add_to_tree(dir_path, tree)
            
            for filename in files:
                file_path = root_path / filename
                if not self._should_exclude(file_path):
                    add_to_tree(file_path, tree)
        
        return tree
"""仓库扫描器 - 扫描项目文件并提取元数据"""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set
import pathspec

from repowiki.core.models import FileMetadata, FileType, ProjectMetadata
from repowiki.utils.helpers import (
    calculate_file_hash, 
    detect_language, 
    count_lines,
    generate_id,
    setup_logger
)


logger = setup_logger(__name__)


class RepoScanner:
    """仓库扫描器类"""
    
    # 源代码文件扩展名
    SOURCE_EXTENSIONS = {
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.hpp',
        '.go', '.rs', '.rb', '.php', '.swift', '.kt', '.scala', '.cs', '.vb',
        '.m', '.mm', '.r', '.jl', '.dart', '.lua', '.perl', '.pl'
    }
    
    # 配置文件
    CONFIG_FILES = {
        'package.json', 'pom.xml', 'build.gradle', 'requirements.txt', 
        'Pipfile', 'Cargo.toml', 'go.mod', 'setup.py', 'pyproject.toml',
        '.env', 'config.yml', 'config.yaml', 'settings.json'
    }
    
    # 文档文件扩展名
    DOC_EXTENSIONS = {'.md', '.rst', '.txt', '.adoc'}
    
    # 测试文件模式
    TEST_PATTERNS = ['test_*.py', '*_test.py', '*.test.js', '*.spec.js', '*Test.java']
    
    # 默认排除目录
    DEFAULT_EXCLUDES = {
        'node_modules', '.git', '.svn', '.hg', '__pycache__', '.pytest_cache',
        'venv', 'env', '.venv', 'dist', 'build', 'target', '.idea', '.vscode',
        'coverage', '.next', '.nuxt', 'out'
    }
    
    def __init__(
        self, 
        project_path: str,
        exclude_patterns: Optional[List[str]] = None,
        respect_gitignore: bool = True
    ):
        """
        初始化仓库扫描器
        
        Args:
            project_path: 项目根目录路径
            exclude_patterns: 额外的排除模式列表
            respect_gitignore: 是否遵循 .gitignore 规则
        """
        self.project_path = Path(project_path).resolve()
        self.exclude_patterns = exclude_patterns or []
        self.respect_gitignore = respect_gitignore
        self.gitignore_spec = self._load_gitignore() if respect_gitignore else None
        
    def _load_gitignore(self) -> Optional[pathspec.PathSpec]:
        """加载 .gitignore 规则"""
        gitignore_path = self.project_path / '.gitignore'
        if gitignore_path.exists():
            try:
                with open(gitignore_path, 'r') as f:
                    patterns = f.read().splitlines()
                return pathspec.PathSpec.from_lines('gitwildmatch', patterns)
            except Exception as e:
                logger.warning(f"无法加载 .gitignore: {e}")
        return None
    
    def _should_exclude(self, path: Path) -> bool:
        """判断路径是否应该被排除"""
        # 检查默认排除目录
        for part in path.parts:
            if part in self.DEFAULT_EXCLUDES:
                return True
        
        # 检查 gitignore 规则
        if self.gitignore_spec:
            try:
                rel_path = path.relative_to(self.project_path)
                if self.gitignore_spec.match_file(str(rel_path)):
                    return True
            except ValueError:
                pass
        
        return False
    
    def _classify_file(self, file_path: Path) -> FileType:
        """分类文件类型"""
        # 配置文件
        if file_path.name in self.CONFIG_FILES:
            return FileType.CONFIG
        
        # 文档文件
        if file_path.suffix.lower() in self.DOC_EXTENSIONS:
            return FileType.DOCUMENT
        
        # 测试文件
        for pattern in self.TEST_PATTERNS:
            if file_path.match(pattern):
                return FileType.TEST
        
        # 构建脚本
        if file_path.name in {'Makefile', 'Dockerfile', 'docker-compose.yml'}:
            return FileType.BUILD
        
        # 源代码文件
        if file_path.suffix.lower() in self.SOURCE_EXTENSIONS:
            return FileType.SOURCE
        
        return FileType.OTHER
    
    def scan_file(self, file_path: Path, project_id: str) -> Optional[FileMetadata]:
        """
        扫描单个文件并提取元数据
        
        Args:
            file_path: 文件路径
            project_id: 项目ID
            
        Returns:
            文件元数据对象,如果文件应被排除则返回 None
        """
        if self._should_exclude(file_path):
            return None
        
        try:
            stat = file_path.stat()
            rel_path = str(file_path.relative_to(self.project_path))
            
            file_metadata = FileMetadata(
                file_id=generate_id("file"),
                project_id=project_id,
                file_path=rel_path,
                file_type=self._classify_file(file_path),
                language=detect_language(file_path),
                size=stat.st_size,
                lines_of_code=count_lines(file_path),
                last_modified=datetime.fromtimestamp(stat.st_mtime),
                content_hash=calculate_file_hash(file_path),
                parent_directory=str(file_path.parent.relative_to(self.project_path))
            )
            
            return file_metadata
            
        except Exception as e:
            logger.error(f"扫描文件失败 {file_path}: {e}")
            return None
    
    def scan(self) -> ProjectMetadata:
        """
        扫描整个项目
        
        Returns:
            项目元数据对象
        """
        logger.info(f"开始扫描项目: {self.project_path}")
        
        project_id = generate_id("project")
        files: List[FileMetadata] = []
        language_stats: Dict[str, int] = {}
        total_lines = 0
        
        # 递归遍历所有文件
        for root, dirs, filenames in os.walk(self.project_path):
            # 过滤目录
            dirs[:] = [d for d in dirs if not self._should_exclude(Path(root) / d)]
            
            for filename in filenames:
                file_path = Path(root) / filename
                file_metadata = self.scan_file(file_path, project_id)
                
                if file_metadata:
                    files.append(file_metadata)
                    
                    # 统计语言分布
                    if file_metadata.language:
                        language_stats[file_metadata.language] = (
                            language_stats.get(file_metadata.language, 0) + 
                            file_metadata.lines_of_code
                        )
                    
                    total_lines += file_metadata.lines_of_code
        
        logger.info(f"扫描完成: 共 {len(files)} 个文件, {total_lines} 行代码")
        
        project_metadata = ProjectMetadata(
            project_id=project_id,
            project_name=self.project_path.name,
            project_path=str(self.project_path),
            language_distribution=language_stats,
            total_files=len(files),
            total_lines=total_lines,
            last_analyzed=datetime.now(),
            metadata={"files": [f.dict() for f in files]}
        )
        
        return project_metadata
    
    def get_file_tree(self) -> Dict:
        """
        获取项目文件树结构
        
        Returns:
            文件树字典
        """
        tree: Dict = {"name": self.project_path.name, "children": []}
        
        def add_to_tree(path: Path, node: Dict) -> None:
            """递归构建树结构"""
            if path == self.project_path:
                return
            
            rel_path = path.relative_to(self.project_path)
            parts = rel_path.parts
            
            current = node
            for part in parts[:-1]:
                # 查找或创建中间节点
                found = False
                for child in current["children"]:
                    if child["name"] == part:
                        current = child
                        found = True
                        break
                
                if not found:
                    new_node = {"name": part, "children": []}
                    current["children"].append(new_node)
                    current = new_node
            
            # 添加文件节点
            file_node = {
                "name": parts[-1],
                "type": "file" if path.is_file() else "directory",
                "path": str(rel_path)
            }
            
            if path.is_dir():
                file_node["children"] = []
            
            current["children"].append(file_node)
        
        # 构建树
        for root, dirs, files in os.walk(self.project_path):
            root_path = Path(root)
            if self._should_exclude(root_path):
                continue
                
            for dirname in dirs:
                dir_path = root_path / dirname
                if not self._should_exclude(dir_path):
                    add_to_tree(dir_path, tree)
            
            for filename in files:
                file_path = root_path / filename
                if not self._should_exclude(file_path):
                    add_to_tree(file_path, tree)
        
        return tree

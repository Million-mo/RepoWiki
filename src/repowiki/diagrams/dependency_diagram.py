"""依赖关系图生成器

基于文件依赖分析结果生成依赖关系可视化图。
"""

from typing import Dict, Any, List
from collections import defaultdict

from repowiki.diagrams.base_generator import BaseDiagramGenerator
from repowiki.diagrams.mermaid_builder import MermaidBuilder


class DependencyDiagramGenerator(BaseDiagramGenerator):
    """依赖关系图生成器"""
    
    def __init__(self, max_nodes: int = 20, layout: str = "LR", 
                 show_external: bool = False):
        """
        初始化依赖图生成器
        
        Args:
            max_nodes: 最大节点数
            layout: 布局方向
            show_external: 是否显示外部依赖
        """
        super().__init__(max_nodes, layout)
        self.show_external = show_external
    
    def generate(self, analysis_data: Dict[str, Any]) -> str:
        """
        生成依赖关系图
        
        Args:
            analysis_data: 包含以下键的分析数据：
                - dependencies: 依赖关系 {file: [deps]}
                - modules: 模块信息
                
        Returns:
            Mermaid graph 代码
        """
        dependencies = analysis_data.get('dependencies', {})
        modules = analysis_data.get('modules', {})
        
        if not dependencies:
            return self._generate_empty_diagram()
        
        # 按模块聚合依赖
        module_deps = self._aggregate_by_module(dependencies, modules)
        
        # 简化节点（如果太多）
        if len(module_deps) > self.max_nodes:
            module_deps = self._simplify_dependencies(module_deps)
        
        # 创建 Mermaid 构建器
        builder = MermaidBuilder(diagram_type='graph', layout=self.layout)
        
        # 添加节点和边
        added_nodes = set()
        for source, targets in module_deps.items():
            source_id = MermaidBuilder.sanitize_id(source)
            source_label = MermaidBuilder.sanitize_label(source)
            
            if source_id not in added_nodes:
                builder.add_node(source_id, source_label, shape='rect')
                added_nodes.add(source_id)
            
            for target, weight in targets.items():
                target_id = MermaidBuilder.sanitize_id(target)
                target_label = MermaidBuilder.sanitize_label(target)
                
                if target_id not in added_nodes:
                    builder.add_node(target_id, target_label, shape='rect')
                    added_nodes.add(target_id)
                
                # 根据依赖强度选择箭头样式
                arrow_type = "-->" if weight > 5 else "-->"
                builder.add_edge(source_id, target_id, arrow_type=arrow_type)
        
        # 检测并标记循环依赖
        cycles = self._detect_cycles(module_deps)
        if cycles:
            builder.lines.append("")
            builder.lines.append("    %% 检测到循环依赖")
            for cycle in cycles[:3]:  # 最多显示3个循环
                cycle_str = " -> ".join(cycle)
                builder.lines.append(f"    %% {cycle_str}")
        
        return builder.build()
    
    def _aggregate_by_module(self, dependencies: Dict[str, List], 
                            modules: Dict[str, Any]) -> Dict[str, Dict[str, int]]:
        """
        按模块聚合文件级别的依赖
        
        Args:
            dependencies: 文件依赖关系
            modules: 模块信息
            
        Returns:
            模块级依赖 {module: {dep_module: weight}}
        """
        module_deps = defaultdict(lambda: defaultdict(int))
        
        for source_file, deps in dependencies.items():
            source_module = self._get_module_name(source_file, modules)
            if not source_module:
                continue
            
            for dep in deps:
                # 提取目标文件路径
                if hasattr(dep, 'target'):
                    target_file = dep.target
                elif isinstance(dep, dict):
                    target_file = dep.get('target', '')
                else:
                    target_file = str(dep)
                
                target_module = self._get_module_name(target_file, modules)
                
                # 只记录不同模块间的依赖
                if target_module and target_module != source_module:
                    module_deps[source_module][target_module] += 1
        
        # 转换为普通字典
        return {k: dict(v) for k, v in module_deps.items()}
    
    def _get_module_name(self, file_path: str, modules: Dict[str, Any]) -> str:
        """
        从文件路径推断模块名
        
        Args:
            file_path: 文件路径
            modules: 模块信息
            
        Returns:
            模块名称
        """
        file_path = str(file_path)
        
        # 遍历模块，找到匹配的
        for module_name, module_data in modules.items():
            module_files = module_data.get('files', [])
            module_path = str(module_data.get('path', ''))
            
            # 检查是否在模块文件列表中
            for module_file in module_files:
                if str(module_file) in file_path or file_path.endswith(str(module_file)):
                    return module_name
            
            # 检查路径前缀
            if module_path and file_path.startswith(module_path):
                return module_name
        
        # 从文件路径提取模块名（作为后备方案）
        parts = file_path.split('/')
        for i in range(len(parts) - 1, -1, -1):
            if parts[i] and not parts[i].endswith('.py'):
                return parts[i]
        
        return "unknown"
    
    def _simplify_dependencies(self, module_deps: Dict[str, Dict[str, int]]) -> Dict[str, Dict[str, int]]:
        """
        简化依赖图，保留最重要的依赖关系
        
        Args:
            module_deps: 模块依赖
            
        Returns:
            简化后的依赖
        """
        # 计算每个模块的重要性（依赖数 + 被依赖数）
        importance = defaultdict(int)
        for source, targets in module_deps.items():
            importance[source] += len(targets)
            for target in targets:
                importance[target] += 1
        
        # 选择最重要的模块
        sorted_modules = sorted(importance.items(), key=lambda x: x[1], reverse=True)
        top_modules = set([m for m, _ in sorted_modules[:self.max_nodes]])
        
        # 过滤依赖
        simplified = {}
        for source, targets in module_deps.items():
            if source in top_modules:
                filtered_targets = {t: w for t, w in targets.items() if t in top_modules}
                if filtered_targets:
                    simplified[source] = filtered_targets
        
        return simplified
    
    def _detect_cycles(self, module_deps: Dict[str, Dict[str, int]]) -> List[List[str]]:
        """
        检测循环依赖
        
        Args:
            module_deps: 模块依赖
            
        Returns:
            循环依赖列表
        """
        cycles = []
        visited = set()
        rec_stack = set()
        
        def dfs(node: str, path: List[str]) -> None:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in module_deps.get(node, {}).keys():
                if neighbor not in visited:
                    dfs(neighbor, path[:])
                elif neighbor in rec_stack:
                    # 找到循环
                    cycle_start = path.index(neighbor)
                    cycle = path[cycle_start:] + [neighbor]
                    if cycle not in cycles:
                        cycles.append(cycle)
            
            rec_stack.remove(node)
        
        for module in module_deps.keys():
            if module not in visited:
                dfs(module, [])
        
        return cycles
    
    def _generate_empty_diagram(self) -> str:
        """生成空图表占位符"""
        builder = MermaidBuilder(diagram_type='graph', layout=self.layout)
        builder.lines.append("    NoDependencies[未发现依赖关系]")
        return builder.build()

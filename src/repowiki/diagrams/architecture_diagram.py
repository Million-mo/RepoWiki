"""架构图生成器

基于项目目录结构和模块分析结果生成项目架构图。
"""

from typing import Dict, Any, List, Set

from repowiki.diagrams.base_generator import BaseDiagramGenerator
from repowiki.diagrams.mermaid_builder import MermaidBuilder


class ArchitectureDiagramGenerator(BaseDiagramGenerator):
    """项目架构图生成器"""
    
    def generate(self, analysis_data: Dict[str, Any]) -> str:
        """
        生成项目架构图
        
        Args:
            analysis_data: 包含以下键的分析数据：
                - modules: 模块信息 {module_name: {files, path, ...}}
                - dependencies: 依赖关系
                - project_info: 项目基本信息
                
        Returns:
            Mermaid flowchart 代码
        """
        modules = analysis_data.get('modules', {})
        
        if not modules:
            return self._generate_empty_diagram()
        
        # 分析模块层次和分类
        module_layers = self._categorize_modules(modules)
        
        # 创建 Mermaid 构建器
        builder = MermaidBuilder(diagram_type='graph', layout=self.layout)
        
        # 为每个层次创建子图
        for layer_name, layer_modules in module_layers.items():
            if not layer_modules:
                continue
            
            # 创建子图内容
            sub_builder = MermaidBuilder(diagram_type='graph', layout='TB')
            for module_name in layer_modules:
                node_id = MermaidBuilder.sanitize_id(module_name)
                label = MermaidBuilder.sanitize_label(module_name)
                sub_builder.add_node(node_id, label, shape='rect')
            
            builder.add_subgraph(layer_name, sub_builder)
        
        # 添加模块间的依赖关系
        self._add_module_dependencies(builder, modules, analysis_data.get('dependencies', {}))
        
        return builder.build()
    
    def _categorize_modules(self, modules: Dict[str, Any]) -> Dict[str, List[str]]:
        """
        将模块分类到不同的架构层次
        
        Args:
            modules: 模块信息
            
        Returns:
            层次化的模块分类 {layer_name: [module_names]}
        """
        layers = {
            '接口层': [],
            '服务层': [],
            '分析层': [],
            '存储层': [],
            '核心层': [],
            '工具层': [],
            '其他': []
        }
        
        # 定义层次识别规则
        layer_patterns = {
            '接口层': ['api', 'cli', 'interface', 'endpoint', 'route'],
            '服务层': ['service', 'business', 'logic'],
            '分析层': ['analyzer', 'analysis', 'parser', 'scanner'],
            '存储层': ['storage', 'repository', 'dao', 'database', 'store'],
            '核心层': ['core', 'domain', 'model', 'entity'],
            '工具层': ['util', 'helper', 'common', 'tool'],
        }
        
        for module_name in modules.keys():
            module_lower = module_name.lower()
            categorized = False
            
            # 尝试匹配每个层次
            for layer, patterns in layer_patterns.items():
                if any(pattern in module_lower for pattern in patterns):
                    layers[layer].append(module_name)
                    categorized = True
                    break
            
            if not categorized:
                layers['其他'].append(module_name)
        
        # 移除空层次
        return {k: v for k, v in layers.items() if v}
    
    def _add_module_dependencies(self, builder: MermaidBuilder, 
                                 modules: Dict[str, Any],
                                 dependencies: Dict[str, List]) -> None:
        """
        添加模块间的依赖关系
        
        Args:
            builder: Mermaid 构建器
            modules: 模块信息
            dependencies: 依赖关系数据
        """
        # 构建模块间依赖图
        module_deps: Dict[str, Set[str]] = {}
        
        for source_file, deps in dependencies.items():
            source_module = self._get_module_from_file(source_file, modules)
            if not source_module:
                continue
            
            if source_module not in module_deps:
                module_deps[source_module] = set()
            
            for dep in deps:
                target_file = getattr(dep, 'target', None) or dep
                target_module = self._get_module_from_file(target_file, modules)
                
                if target_module and target_module != source_module:
                    module_deps[source_module].add(target_module)
        
        # 添加依赖边
        added_edges = set()
        for source_module, targets in module_deps.items():
            source_id = MermaidBuilder.sanitize_id(source_module)
            for target_module in targets:
                target_id = MermaidBuilder.sanitize_id(target_module)
                edge_key = f"{source_id}->{target_id}"
                
                # 避免重复边
                if edge_key not in added_edges:
                    builder.add_edge(source_id, target_id)
                    added_edges.add(edge_key)
    
    def _get_module_from_file(self, file_path: str, modules: Dict[str, Any]) -> str:
        """
        根据文件路径确定所属模块
        
        Args:
            file_path: 文件路径
            modules: 模块信息
            
        Returns:
            模块名称，如果找不到则返回 None
        """
        file_path = str(file_path)
        
        # 遍历所有模块，找到包含此文件的模块
        for module_name, module_data in modules.items():
            module_files = module_data.get('files', [])
            
            # 检查文件是否在模块中
            for module_file in module_files:
                if file_path == str(module_file) or file_path.endswith(str(module_file)):
                    return module_name
            
            # 检查文件路径是否在模块路径下
            module_path = module_data.get('path', '')
            if module_path and file_path.startswith(str(module_path)):
                return module_name
        
        return None
    
    def _generate_empty_diagram(self) -> str:
        """生成空图表占位符"""
        builder = MermaidBuilder(diagram_type='graph', layout=self.layout)
        builder.lines.append("    EmptyProject[未发现模块结构]")
        return builder.build()

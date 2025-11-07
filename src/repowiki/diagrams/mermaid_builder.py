"""Mermaid 语法构建器

提供构建 Mermaid 各种图表类型的工具类。
"""

from typing import List


class MermaidBuilder:
    """Mermaid 图表语法构建器"""
    
    def __init__(self, diagram_type: str = "graph", layout: str = "TB"):
        """
        初始化构建器
        
        Args:
            diagram_type: 图表类型 (graph, flowchart, classDiagram, sequenceDiagram)
            layout: 布局方向 (TB, LR, TD, RL)
        """
        self.diagram_type = diagram_type
        self.layout = layout
        self.lines: List[str] = []
        self._init_diagram()
    
    def _init_diagram(self):
        """初始化图表声明"""
        if self.diagram_type in ['graph', 'flowchart']:
            self.lines.append(f"{self.diagram_type} {self.layout}")
        elif self.diagram_type == 'classDiagram':
            self.lines.append("classDiagram")
        elif self.diagram_type == 'sequenceDiagram':
            self.lines.append("sequenceDiagram")
    
    def add_node(self, node_id: str, label: str, shape: str = "rect") -> 'MermaidBuilder':
        """
        添加节点
        
        Args:
            node_id: 节点ID
            label: 节点标签
            shape: 节点形状 (rect, round, stadium, circle, etc.)
            
        Returns:
            self，支持链式调用
        """
        shapes_map = {
            'rect': (f'{node_id}[{label}]'),
            'round': (f'{node_id}({label})'),
            'stadium': (f'{node_id}([{label}])'),
            'circle': (f'{node_id}(({label}))'),
            'rhombus': (f'{node_id}{{{label}}}'),
            'hexagon': (f'{node_id}{{{{{label}}}}}'),
        }
        
        node_def = shapes_map.get(shape, f'{node_id}[{label}]')
        self.lines.append(f"    {node_def}")
        return self
    
    def add_edge(self, from_id: str, to_id: str, label: str = "", 
                 arrow_type: str = "-->") -> 'MermaidBuilder':
        """
        添加边（连接）
        
        Args:
            from_id: 起始节点ID
            to_id: 目标节点ID
            label: 边的标签
            arrow_type: 箭头类型 (-->, --->, -.->等)
            
        Returns:
            self，支持链式调用
        """
        if label:
            edge_def = f"{from_id} {arrow_type}|{label}| {to_id}"
        else:
            edge_def = f"{from_id} {arrow_type} {to_id}"
        
        self.lines.append(f"    {edge_def}")
        return self
    
    def add_subgraph(self, title: str, content_builder: 'MermaidBuilder') -> 'MermaidBuilder':
        """
        添加子图
        
        Args:
            title: 子图标题
            content_builder: 子图内容的构建器
            
        Returns:
            self，支持链式调用
        """
        self.lines.append(f'    subgraph "{title}"')
        # 添加子图内容（去掉第一行的图表类型声明，增加缩进）
        for line in content_builder.lines[1:]:
            self.lines.append(f"    {line}")
        self.lines.append("    end")
        return self
    
    def add_class(self, class_name: str, attributes: List[str] = None, 
                  methods: List[str] = None) -> 'MermaidBuilder':
        """
        添加类（用于类图）
        
        Args:
            class_name: 类名
            attributes: 属性列表
            methods: 方法列表
            
        Returns:
            self，支持链式调用
        """
        self.lines.append(f"    class {class_name} {{")
        
        if attributes:
            for attr in attributes:
                self.lines.append(f"        {attr}")
        
        if methods:
            for method in methods:
                self.lines.append(f"        {method}")
        
        self.lines.append("    }")
        return self
    
    def add_relationship(self, class1: str, class2: str, 
                        rel_type: str = "inherits") -> 'MermaidBuilder':
        """
        添加类关系（用于类图）
        
        Args:
            class1: 第一个类
            class2: 第二个类
            rel_type: 关系类型 (inherits, implements, composition, aggregation)
            
        Returns:
            self，支持链式调用
        """
        rel_symbols = {
            'inherits': '<|--',
            'implements': '<|..',
            'composition': '*--',
            'aggregation': 'o--',
            'association': '--',
        }
        
        symbol = rel_symbols.get(rel_type, '--')
        self.lines.append(f"    {class2} {symbol} {class1}")
        return self
    
    def add_style(self, node_id: str, style_class: str) -> 'MermaidBuilder':
        """
        添加样式
        
        Args:
            node_id: 节点ID
            style_class: 样式类名
            
        Returns:
            self，支持链式调用
        """
        self.lines.append(f"    class {node_id} {style_class}")
        return self
    
    def build(self) -> str:
        """
        构建最终的 Mermaid 代码
        
        Returns:
            完整的 Mermaid 图表代码
        """
        return '\n'.join(self.lines)
    
    @staticmethod
    def sanitize_id(text: str) -> str:
        """
        清理文本作为节点ID
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的ID
        """
        # 移除特殊字符，只保留字母数字和下划线
        import re
        return re.sub(r'[^a-zA-Z0-9_]', '_', text)
    
    @staticmethod
    def sanitize_label(text: str) -> str:
        """
        清理文本作为标签
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的标签
        """
        # 替换可能导致语法问题的字符
        special_chars = {'"': "'", '[': '(', ']': ')', '{': '(', '}': ')'}
        result = text
        for old, new in special_chars.items():
            result = result.replace(old, new)
        return result

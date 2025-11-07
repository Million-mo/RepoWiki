"""图表生成器基类

定义所有图表生成器的通用接口和基础功能。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseDiagramGenerator(ABC):
    """图表生成器抽象基类"""
    
    def __init__(self, max_nodes: int = 20, layout: str = "TB"):
        """
        初始化图表生成器
        
        Args:
            max_nodes: 图表最大节点数，超过此数量将进行简化
            layout: 图表布局方向，TB(上下) 或 LR(左右)
        """
        self.max_nodes = max_nodes
        self.layout = layout
    
    @abstractmethod
    def generate(self, analysis_data: Dict[str, Any]) -> str:
        """
        生成 Mermaid 图表代码
        
        Args:
            analysis_data: 代码分析数据
            
        Returns:
            Mermaid 格式的图表代码
        """
        pass
    
    def _simplify_nodes(self, nodes: list, max_count: int = None) -> list:
        """
        简化节点列表，当节点过多时进行聚合
        
        Args:
            nodes: 节点列表
            max_count: 最大节点数，默认使用 self.max_nodes
            
        Returns:
            简化后的节点列表
        """
        max_count = max_count or self.max_nodes
        
        if len(nodes) <= max_count:
            return nodes
        
        # 简单策略：只保留前 max_count 个节点
        # TODO: 实现更智能的聚合策略（按模块分组等）
        return nodes[:max_count]
    
    def _sanitize_label(self, label: str) -> str:
        """
        清理标签文本，移除特殊字符
        
        Args:
            label: 原始标签
            
        Returns:
            清理后的标签
        """
        # 移除或替换 Mermaid 特殊字符
        special_chars = ['"', '[', ']', '{', '}', '(', ')', '|', '#']
        result = label
        for char in special_chars:
            result = result.replace(char, '')
        return result.strip()

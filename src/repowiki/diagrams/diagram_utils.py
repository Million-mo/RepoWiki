"""图表生成工具函数"""

from typing import List, Dict


def shorten_path(path: str, max_length: int = 30) -> str:
    """
    缩短文件路径以适应图表显示
    
    Args:
        path: 原始路径
        max_length: 最大长度
        
    Returns:
        缩短后的路径
    """
    if len(path) <= max_length:
        return path
    
    parts = path.split('/')
    if len(parts) <= 2:
        return path
    
    # 保留第一个和最后一个部分，中间用 ... 代替
    return f"{parts[0]}/.../{parts[-1]}"


def calculate_node_importance(node: str, graph: Dict[str, List[str]]) -> int:
    """
    计算节点在图中的重要性
    
    Args:
        node: 节点名称
        graph: 图结构 {source: [targets]}
        
    Returns:
        重要性分数（越高越重要）
    """
    # 出度：该节点指向的节点数
    out_degree = len(graph.get(node, []))
    
    # 入度：指向该节点的节点数
    in_degree = sum(1 for targets in graph.values() if node in targets)
    
    # 重要性 = 出度 + 入度 * 2（被依赖更重要）
    return out_degree + in_degree * 2


def group_nodes_by_prefix(nodes: List[str], prefix_length: int = 1) -> Dict[str, List[str]]:
    """
    按前缀分组节点
    
    Args:
        nodes: 节点列表
        prefix_length: 前缀长度
        
    Returns:
        分组后的节点 {prefix: [nodes]}
    """
    groups: Dict[str, List[str]] = {}
    
    for node in nodes:
        parts = node.split('/')
        if len(parts) >= prefix_length:
            prefix = '/'.join(parts[:prefix_length])
        else:
            prefix = 'root'
        
        if prefix not in groups:
            groups[prefix] = []
        groups[prefix].append(node)
    
    return groups


def find_longest_common_prefix(strings: List[str]) -> str:
    """
    找到字符串列表的最长公共前缀
    
    Args:
        strings: 字符串列表
        
    Returns:
        最长公共前缀
    """
    if not strings:
        return ""
    
    if len(strings) == 1:
        return strings[0]
    
    prefix = strings[0]
    for s in strings[1:]:
        while not s.startswith(prefix):
            prefix = prefix[:-1]
            if not prefix:
                return ""
    
    return prefix

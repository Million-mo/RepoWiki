"""图存储接口和实现"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import json
from pathlib import Path
import networkx as nx

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class GraphStore(ABC):
    """图存储抽象基类"""
    
    @abstractmethod
    def add_node(self, node_id: str, node_type: str, properties: Dict[str, Any]) -> None:
        """添加节点"""
        pass
    
    @abstractmethod
    def add_edge(self, source: str, target: str, edge_type: str, properties: Dict[str, Any]) -> None:
        """添加边"""
        pass
    
    @abstractmethod
    def find_path(self, source: str, target: str) -> List[List[str]]:
        """查找路径"""
        pass
    
    @abstractmethod
    def get_neighbors(self, node_id: str, direction: str = "out") -> List[str]:
        """获取邻居节点"""
        pass


class NetworkXGraphStore(GraphStore):
    """基于 NetworkX 的图存储"""
    
    def __init__(self, persist_dir: str):
        """初始化图存储"""
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.graph_file = self.persist_dir / "graph.json"
        self.graph = nx.DiGraph()
        self._load()
        logger.info(f"NetworkX 图存储初始化: {persist_dir}")
    
    def _load(self) -> None:
        """加载图数据"""
        if self.graph_file.exists():
            try:
                data = json.loads(self.graph_file.read_text())
                self.graph = nx.node_link_graph(data, directed=True)
                logger.info(f"加载图: {self.graph.number_of_nodes()} 节点, {self.graph.number_of_edges()} 边")
            except Exception as e:
                logger.warning(f"加载图失败: {e}")
    
    def _save(self) -> None:
        """保存图数据"""
        try:
            data = nx.node_link_data(self.graph)
            self.graph_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            logger.error(f"保存图失败: {e}")
    
    def add_node(self, node_id: str, node_type: str, properties: Dict[str, Any]) -> None:
        """添加节点"""
        self.graph.add_node(node_id, node_type=node_type, **properties)
        self._save()
    
    def add_edge(self, source: str, target: str, edge_type: str, properties: Dict[str, Any]) -> None:
        """添加边"""
        self.graph.add_edge(source, target, edge_type=edge_type, **properties)
        self._save()
    
    def find_path(self, source: str, target: str) -> List[List[str]]:
        """查找所有简单路径"""
        try:
            paths = list(nx.all_simple_paths(self.graph, source, target, cutoff=10))
            return paths[:10]  # 最多返回10条路径
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            return []
    
    def get_neighbors(self, node_id: str, direction: str = "out") -> List[str]:
        """获取邻居节点"""
        if node_id not in self.graph:
            return []
        
        if direction == "out":
            return list(self.graph.successors(node_id))
        elif direction == "in":
            return list(self.graph.predecessors(node_id))
        else:  # both
            return list(set(self.graph.successors(node_id)) | set(self.graph.predecessors(node_id)))
    
    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """获取节点属性"""
        if node_id in self.graph:
            return dict(self.graph.nodes[node_id])
        return None
    
    def get_edge(self, source: str, target: str) -> Optional[Dict[str, Any]]:
        """获取边属性"""
        if self.graph.has_edge(source, target):
            return dict(self.graph.edges[source, target])
        return None


def get_graph_store() -> GraphStore:
    """获取图存储实例"""
    return NetworkXGraphStore(settings.graph_persist_dir)
"""图存储接口和实现"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import json
from pathlib import Path
import networkx as nx

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class GraphStore(ABC):
    """图存储抽象基类"""
    
    @abstractmethod
    def add_node(self, node_id: str, node_type: str, properties: Dict[str, Any]) -> None:
        """添加节点"""
        pass
    
    @abstractmethod
    def add_edge(self, source: str, target: str, edge_type: str, properties: Dict[str, Any]) -> None:
        """添加边"""
        pass
    
    @abstractmethod
    def find_path(self, source: str, target: str) -> List[List[str]]:
        """查找路径"""
        pass
    
    @abstractmethod
    def get_neighbors(self, node_id: str, direction: str = "out") -> List[str]:
        """获取邻居节点"""
        pass


class NetworkXGraphStore(GraphStore):
    """基于 NetworkX 的图存储"""
    
    def __init__(self, persist_dir: str):
        """初始化图存储"""
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.graph_file = self.persist_dir / "graph.json"
        self.graph = nx.DiGraph()
        self._load()
        logger.info(f"NetworkX 图存储初始化: {persist_dir}")
    
    def _load(self) -> None:
        """加载图数据"""
        if self.graph_file.exists():
            try:
                data = json.loads(self.graph_file.read_text())
                self.graph = nx.node_link_graph(data, directed=True)
                logger.info(f"加载图: {self.graph.number_of_nodes()} 节点, {self.graph.number_of_edges()} 边")
            except Exception as e:
                logger.warning(f"加载图失败: {e}")
    
    def _save(self) -> None:
        """保存图数据"""
        try:
            data = nx.node_link_data(self.graph)
            self.graph_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            logger.error(f"保存图失败: {e}")
    
    def add_node(self, node_id: str, node_type: str, properties: Dict[str, Any]) -> None:
        """添加节点"""
        self.graph.add_node(node_id, node_type=node_type, **properties)
        self._save()
    
    def add_edge(self, source: str, target: str, edge_type: str, properties: Dict[str, Any]) -> None:
        """添加边"""
        self.graph.add_edge(source, target, edge_type=edge_type, **properties)
        self._save()
    
    def find_path(self, source: str, target: str) -> List[List[str]]:
        """查找所有简单路径"""
        try:
            paths = list(nx.all_simple_paths(self.graph, source, target, cutoff=10))
            return paths[:10]  # 最多返回10条路径
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            return []
    
    def get_neighbors(self, node_id: str, direction: str = "out") -> List[str]:
        """获取邻居节点"""
        if node_id not in self.graph:
            return []
        
        if direction == "out":
            return list(self.graph.successors(node_id))
        elif direction == "in":
            return list(self.graph.predecessors(node_id))
        else:  # both
            return list(set(self.graph.successors(node_id)) | set(self.graph.predecessors(node_id)))
    
    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """获取节点属性"""
        if node_id in self.graph:
            return dict(self.graph.nodes[node_id])
        return None
    
    def get_edge(self, source: str, target: str) -> Optional[Dict[str, Any]]:
        """获取边属性"""
        if self.graph.has_edge(source, target):
            return dict(self.graph.edges[source, target])
        return None


def get_graph_store() -> GraphStore:
    """获取图存储实例"""
    return NetworkXGraphStore(settings.graph_persist_dir)

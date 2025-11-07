"""向量存储接口和实现"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import json
from pathlib import Path

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class VectorStore(ABC):
    """向量存储抽象基类"""
    
    @abstractmethod
    def add(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """添加向量"""
        pass
    
    @abstractmethod
    def search(self, query_vector: List[float], top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        """搜索相似向量"""
        pass
    
    @abstractmethod
    def delete(self, id: str) -> None:
        """删除向量"""
        pass
    
    @abstractmethod
    def update(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """更新向量"""
        pass


class ChromaVectorStore(VectorStore):
    """基于 ChromaDB 的向量存储"""
    
    def __init__(self, persist_dir: str):
        """初始化 ChromaDB 存储"""
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            import chromadb
            self.client = chromadb.PersistentClient(path=str(self.persist_dir))
            self.collection = self.client.get_or_create_collection(name="code_blocks")
            logger.info(f"ChromaDB 初始化成功: {persist_dir}")
        except ImportError:
            logger.error("ChromaDB 未安装,请运行: pip install chromadb")
            raise
    
    def add(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """添加向量到 ChromaDB"""
        self.collection.add(
            ids=[id],
            embeddings=[vector],
            metadatas=[metadata]
        )
    
    def search(self, query_vector: List[float], top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        """搜索相似向量"""
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
            where=filter
        )
        
        # 格式化结果
        formatted_results = []
        if results['ids']:
            for i, id in enumerate(results['ids'][0]):
                formatted_results.append({
                    'id': id,
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else 0,
                })
        
        return formatted_results
    
    def delete(self, id: str) -> None:
        """删除向量"""
        self.collection.delete(ids=[id])
    
    def update(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """更新向量"""
        self.collection.update(
            ids=[id],
            embeddings=[vector],
            metadatas=[metadata]
        )


class SimpleVectorStore(VectorStore):
    """简单的文件系统向量存储(用于测试)"""
    
    def __init__(self, persist_dir: str):
        """初始化简单存储"""
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.persist_dir / "index.json"
        self.data: Dict[str, Dict] = {}
        self._load()
    
    def _load(self) -> None:
        """加载数据"""
        if self.index_file.exists():
            with open(self.index_file, 'r') as f:
                self.data = json.load(f)
    
    def _save(self) -> None:
        """保存数据"""
        with open(self.index_file, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def add(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """添加向量"""
        self.data[id] = {
            'vector': vector,
            'metadata': metadata
        }
        self._save()
    
    def search(self, query_vector: List[float], top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        """搜索相似向量(使用余弦相似度)"""
        import numpy as np
        
        results = []
        query_vec = np.array(query_vector)
        
        for id, data in self.data.items():
            # 应用过滤器
            if filter:
                match = all(data['metadata'].get(k) == v for k, v in filter.items())
                if not match:
                    continue
            
            # 计算余弦相似度
            vec = np.array(data['vector'])
            similarity = np.dot(query_vec, vec) / (np.linalg.norm(query_vec) * np.linalg.norm(vec))
            
            results.append({
                'id': id,
                'metadata': data['metadata'],
                'distance': 1 - similarity
            })
        
        # 排序并返回 top_k
        results.sort(key=lambda x: x['distance'])
        return results[:top_k]
    
    def delete(self, id: str) -> None:
        """删除向量"""
        if id in self.data:
            del self.data[id]
            self._save()
    
    def update(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """更新向量"""
        self.add(id, vector, metadata)


def get_vector_store() -> VectorStore:
    """获取向量存储实例"""
    store_type = settings.vector_store_type.lower()
    
    if store_type == "chromadb":
        try:
            return ChromaVectorStore(settings.chroma_persist_dir)
        except ImportError:
            logger.warning("ChromaDB 不可用,使用简单存储")
            return SimpleVectorStore(settings.chroma_persist_dir)
    else:
        return SimpleVectorStore(settings.chroma_persist_dir)
"""向量存储接口和实现"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import json
from pathlib import Path

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class VectorStore(ABC):
    """向量存储抽象基类"""
    
    @abstractmethod
    def add(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """添加向量"""
        pass
    
    @abstractmethod
    def search(self, query_vector: List[float], top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        """搜索相似向量"""
        pass
    
    @abstractmethod
    def delete(self, id: str) -> None:
        """删除向量"""
        pass
    
    @abstractmethod
    def update(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """更新向量"""
        pass


class ChromaVectorStore(VectorStore):
    """基于 ChromaDB 的向量存储"""
    
    def __init__(self, persist_dir: str):
        """初始化 ChromaDB 存储"""
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            import chromadb
            self.client = chromadb.PersistentClient(path=str(self.persist_dir))
            self.collection = self.client.get_or_create_collection(name="code_blocks")
            logger.info(f"ChromaDB 初始化成功: {persist_dir}")
        except ImportError:
            logger.error("ChromaDB 未安装,请运行: pip install chromadb")
            raise
    
    def add(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """添加向量到 ChromaDB"""
        self.collection.add(
            ids=[id],
            embeddings=[vector],
            metadatas=[metadata]
        )
    
    def search(self, query_vector: List[float], top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        """搜索相似向量"""
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
            where=filter
        )
        
        # 格式化结果
        formatted_results = []
        if results['ids']:
            for i, id in enumerate(results['ids'][0]):
                formatted_results.append({
                    'id': id,
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else 0,
                })
        
        return formatted_results
    
    def delete(self, id: str) -> None:
        """删除向量"""
        self.collection.delete(ids=[id])
    
    def update(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """更新向量"""
        self.collection.update(
            ids=[id],
            embeddings=[vector],
            metadatas=[metadata]
        )


class SimpleVectorStore(VectorStore):
    """简单的文件系统向量存储(用于测试)"""
    
    def __init__(self, persist_dir: str):
        """初始化简单存储"""
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.persist_dir / "index.json"
        self.data: Dict[str, Dict] = {}
        self._load()
    
    def _load(self) -> None:
        """加载数据"""
        if self.index_file.exists():
            with open(self.index_file, 'r') as f:
                self.data = json.load(f)
    
    def _save(self) -> None:
        """保存数据"""
        with open(self.index_file, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def add(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """添加向量"""
        self.data[id] = {
            'vector': vector,
            'metadata': metadata
        }
        self._save()
    
    def search(self, query_vector: List[float], top_k: int = 5, filter: Optional[Dict] = None) -> List[Dict]:
        """搜索相似向量(使用余弦相似度)"""
        import numpy as np
        
        results = []
        query_vec = np.array(query_vector)
        
        for id, data in self.data.items():
            # 应用过滤器
            if filter:
                match = all(data['metadata'].get(k) == v for k, v in filter.items())
                if not match:
                    continue
            
            # 计算余弦相似度
            vec = np.array(data['vector'])
            similarity = np.dot(query_vec, vec) / (np.linalg.norm(query_vec) * np.linalg.norm(vec))
            
            results.append({
                'id': id,
                'metadata': data['metadata'],
                'distance': 1 - similarity
            })
        
        # 排序并返回 top_k
        results.sort(key=lambda x: x['distance'])
        return results[:top_k]
    
    def delete(self, id: str) -> None:
        """删除向量"""
        if id in self.data:
            del self.data[id]
            self._save()
    
    def update(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """更新向量"""
        self.add(id, vector, metadata)


def get_vector_store() -> VectorStore:
    """获取向量存储实例"""
    store_type = settings.vector_store_type.lower()
    
    if store_type == "chromadb":
        try:
            return ChromaVectorStore(settings.chroma_persist_dir)
        except ImportError:
            logger.warning("ChromaDB 不可用,使用简单存储")
            return SimpleVectorStore(settings.chroma_persist_dir)
    else:
        return SimpleVectorStore(settings.chroma_persist_dir)

"""LLM Provider 抽象基类

定义所有 LLM Provider 的统一接口。
"""

from abc import ABC, abstractmethod
from typing import List, Optional
import time
import logging

logger = logging.getLogger(__name__)


class LLMProviderError(Exception):
    """LLM Provider 异常基类"""
    pass


class RateLimitError(LLMProviderError):
    """API 限流异常"""
    pass


class AuthenticationError(LLMProviderError):
    """认证失败异常"""
    pass


class TimeoutError(LLMProviderError):
    """请求超时异常"""
    pass


class ModelNotFoundError(LLMProviderError):
    """模型不存在异常"""
    pass


class BaseLLMProvider(ABC):
    """LLM Provider 抽象基类"""
    
    def __init__(self, api_key: str, api_base: str, model: str, embedding_model: str):
        """
        初始化 Provider
        
        Args:
            api_key: API 密钥
            api_base: API 基础地址
            model: 文本生成模型名称
            embedding_model: 向量化模型名称
        """
        self.api_key = api_key
        self.api_base = api_base
        self.model = model
        self.embedding_model = embedding_model
        self._retry_config = {
            'max_retries': 3,
            'initial_delay': 1.0,
            'backoff_factor': 2.0,
        }
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 用户提示
            system_message: 系统消息
            temperature: 温度参数 (0.0-2.0)
            max_tokens: 最大 token 数
            
        Returns:
            生成的文本
            
        Raises:
            LLMProviderError: API 调用失败
        """
        pass
    
    @abstractmethod
    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本的向量表示
        
        Args:
            text: 输入文本
            
        Returns:
            向量列表（通常是1536维）
            
        Raises:
            LLMProviderError: API 调用失败
        """
        pass
    
    def batch_generate(
        self,
        prompts: List[str],
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> List[str]:
        """
        批量生成文本
        
        Args:
            prompts: 提示列表
            system_message: 系统消息
            temperature: 温度参数
            max_tokens: 最大 token 数
            
        Returns:
            生成的文本列表
        """
        results = []
        for prompt in prompts:
            try:
                result = self.generate(prompt, system_message, temperature, max_tokens)
                results.append(result)
            except Exception as e:
                logger.error(f"批量生成失败: {e}")
                results.append(f"[生成失败: {str(e)}]")
        return results
    
    def is_available(self) -> bool:
        """
        检查 Provider 是否可用
        
        Returns:
            是否可用
        """
        try:
            # 尝试一个简单的 API 调用
            self.generate("test", max_tokens=10)
            return True
        except Exception as e:
            logger.warning(f"Provider 不可用: {e}")
            return False
    
    def _retry_with_backoff(self, func, *args, **kwargs):
        """
        使用指数退避重试
        
        Args:
            func: 要重试的函数
            *args: 函数参数
            **kwargs: 函数关键字参数
            
        Returns:
            函数返回值
            
        Raises:
            最后一次异常
        """
        max_retries = self._retry_config['max_retries']
        delay = self._retry_config['initial_delay']
        backoff = self._retry_config['backoff_factor']
        
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except RateLimitError as e:
                last_exception = e
                if attempt < max_retries - 1:
                    logger.warning(f"API 限流，{delay}秒后重试（尝试 {attempt + 1}/{max_retries}）")
                    time.sleep(delay)
                    delay *= backoff
                else:
                    raise
            except TimeoutError as e:
                last_exception = e
                if attempt < max_retries - 1:
                    logger.warning(f"请求超时，{delay}秒后重试（尝试 {attempt + 1}/{max_retries}）")
                    time.sleep(delay)
                else:
                    raise
            except (AuthenticationError, ModelNotFoundError):
                # 这些错误不应重试
                raise
            except Exception as e:
                last_exception = e
                if attempt < max_retries - 1:
                    logger.warning(f"请求失败: {e}，{delay}秒后重试")
                    time.sleep(delay)
                    delay *= backoff
                else:
                    raise
        
        raise last_exception

"""LLM Provider 工厂类

根据配置创建相应的 Provider 实例。
"""

import logging

from repowiki.llm.base_provider import BaseLLMProvider
from repowiki.llm.openai_provider import OpenAIProvider
from repowiki.llm.qwen_provider import QwenProvider
from repowiki.llm.glm_provider import GLMProvider

logger = logging.getLogger(__name__)


class LLMProviderFactory:
    """LLM Provider 工厂"""
    
    # Provider 实例缓存
    _instances: dict = {}
    
    @classmethod
    def create_provider(
        cls,
        provider_type: str,
        api_key: str,
        api_base: str,
        model: str,
        embedding_model: str,
        force_new: bool = False
    ) -> BaseLLMProvider:
        """
        创建 Provider 实例
        
        Args:
            provider_type: Provider 类型 ('openai', 'qwen' 或 'glm')
            api_key: API 密钥
            api_base: API 基础地址
            model: 模型名称
            embedding_model: Embedding 模型名称
            force_new: 是否强制创建新实例
            
        Returns:
            Provider 实例
            
        Raises:
            ValueError: 不支持的 Provider 类型
        """
        # 生成缓存键
        cache_key = f"{provider_type}:{api_key}:{model}"
        
        # 检查缓存
        if not force_new and cache_key in cls._instances:
            logger.debug(f"使用缓存的 {provider_type} Provider")
            return cls._instances[cache_key]
        
        # 创建新实例
        provider_type = provider_type.lower()
        
        if provider_type == 'openai':
            provider = OpenAIProvider(
                api_key=api_key,
                api_base=api_base,
                model=model,
                embedding_model=embedding_model
            )
        elif provider_type == 'qwen':
            provider = QwenProvider(
                api_key=api_key,
                api_base=api_base,
                model=model,
                embedding_model=embedding_model
            )
        elif provider_type == 'glm':
            provider = GLMProvider(
                api_key=api_key,
                api_base=api_base,
                model=model,
                embedding_model=embedding_model
            )
        else:
            raise ValueError(f"不支持的 Provider 类型: {provider_type}")
        
        # 缓存实例
        cls._instances[cache_key] = provider
        logger.info(f"创建新的 {provider_type} Provider: model={model}")
        
        return provider
    
    @classmethod
    def clear_cache(cls):
        """清空 Provider 缓存"""
        cls._instances.clear()
        logger.info("清空 Provider 缓存")

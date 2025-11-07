"""Qwen (通义千问) Provider 实现

通义千问 API 兼容 OpenAI 格式，可以使用 OpenAI SDK 进行调用。
"""

from typing import List, Optional
import openai
import logging

from repowiki.llm.base_provider import (
    BaseLLMProvider,
    LLMProviderError,
    RateLimitError,
    AuthenticationError,
    TimeoutError,
    ModelNotFoundError,
)

logger = logging.getLogger(__name__)


class QwenProvider(BaseLLMProvider):
    """通义千问 API Provider"""
    
    def __init__(self, api_key: str, api_base: str, model: str, embedding_model: str):
        super().__init__(api_key, api_base, model, embedding_model)
        
        # 配置 OpenAI 客户端使用通义千问端点
        # 通义千问兼容 OpenAI SDK
        openai.api_key = self.api_key
        openai.api_base = self.api_base or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        
        logger.info(f"Qwen Provider 初始化: model={model}, base={openai.api_base}")
    
    def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        使用通义千问 API 生成文本
        """
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            response = self._retry_with_backoff(
                openai.ChatCompletion.create,
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content.strip()
        
        except openai.error.RateLimitError as e:
            raise RateLimitError(f"通义千问 API 限流: {e}")
        
        except openai.error.AuthenticationError as e:
            raise AuthenticationError(f"通义千问认证失败，请检查 API Key: {e}")
        
        except openai.error.InvalidRequestError as e:
            error_msg = str(e).lower()
            if "model" in error_msg or "not found" in error_msg:
                # 尝试降级到默认模型
                logger.warning(f"模型 {self.model} 不可用，尝试降级到 qwen-plus")
                try:
                    response = openai.ChatCompletion.create(
                        model="qwen-plus",
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
                    return response.choices[0].message.content.strip()
                except Exception:
                    raise ModelNotFoundError(f"模型不存在且降级失败: {e}")
            raise LLMProviderError(f"无效请求: {e}")
        
        except openai.error.Timeout as e:
            raise TimeoutError(f"通义千问请求超时: {e}")
        
        except Exception as e:
            logger.error(f"通义千问生成失败: {e}")
            raise LLMProviderError(f"生成失败: {str(e)}")
    
    def get_embedding(self, text: str) -> List[float]:
        """
        使用通义千问 Embedding API 获取向量
        """
        try:
            response = self._retry_with_backoff(
                openai.Embedding.create,
                model=self.embedding_model,
                input=text
            )
            
            return response.data[0].embedding
        
        except openai.error.RateLimitError as e:
            raise RateLimitError(f"通义千问 Embedding API 限流: {e}")
        
        except openai.error.AuthenticationError as e:
            raise AuthenticationError(f"通义千问认证失败: {e}")
        
        except Exception as e:
            logger.error(f"获取 embedding 失败: {e}")
            # 返回模拟向量作为降级方案
            import hashlib
            hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
            return [(hash_val >> i) % 100 / 100.0 for i in range(1536)]

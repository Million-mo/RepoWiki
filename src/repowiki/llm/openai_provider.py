"""OpenAI Provider 实现"""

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


class OpenAIProvider(BaseLLMProvider):
    """OpenAI API Provider"""
    
    def __init__(self, api_key: str, api_base: str, model: str, embedding_model: str):
        super().__init__(api_key, api_base, model, embedding_model)
        
        # 配置 OpenAI 客户端
        openai.api_key = self.api_key
        if self.api_base:
            openai.api_base = self.api_base
        
        logger.info(f"OpenAI Provider 初始化: model={model}, base={api_base}")
    
    def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        使用 OpenAI API 生成文本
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
            raise RateLimitError(f"OpenAI API 限流: {e}")
        
        except openai.error.AuthenticationError as e:
            raise AuthenticationError(f"OpenAI 认证失败，请检查 API Key: {e}")
        
        except openai.error.InvalidRequestError as e:
            if "model" in str(e).lower():
                raise ModelNotFoundError(f"模型不存在: {e}")
            raise LLMProviderError(f"无效请求: {e}")
        
        except openai.error.Timeout as e:
            raise TimeoutError(f"OpenAI 请求超时: {e}")
        
        except Exception as e:
            logger.error(f"OpenAI 生成失败: {e}")
            raise LLMProviderError(f"生成失败: {str(e)}")
    
    def get_embedding(self, text: str) -> List[float]:
        """
        使用 OpenAI Embedding API 获取向量
        """
        try:
            response = self._retry_with_backoff(
                openai.Embedding.create,
                model=self.embedding_model,
                input=text
            )
            
            return response.data[0].embedding
        
        except openai.error.RateLimitError as e:
            raise RateLimitError(f"OpenAI Embedding API 限流: {e}")
        
        except openai.error.AuthenticationError as e:
            raise AuthenticationError(f"OpenAI 认证失败: {e}")
        
        except Exception as e:
            logger.error(f"获取 embedding 失败: {e}")
            # 返回模拟向量作为降级方案
            import hashlib
            hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
            return [(hash_val >> i) % 100 / 100.0 for i in range(1536)]

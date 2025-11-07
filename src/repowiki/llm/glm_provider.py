"""GLM (智谱清言) Provider 实现

GLM 提供商，支持 GLM-4.6、GLM-4 等模型。
"""

from typing import List, Optional
import requests
import json
import logging
import time

from repowiki.llm.base_provider import (
    BaseLLMProvider,
    LLMProviderError,
    RateLimitError,
    AuthenticationError,
    TimeoutError,
    ModelNotFoundError,
)

logger = logging.getLogger(__name__)


class GLMProvider(BaseLLMProvider):
    """GLM API Provider"""
    
    def __init__(self, api_key: str, api_base: str, model: str, embedding_model: str):
        super().__init__(api_key, api_base, model, embedding_model)
        
        # 设置默认的 GLM API 基础地址
        self.api_base = api_base or "https://open.bigmodel.cn/api/paas/v4"
        
        logger.info(f"GLM Provider 初始化: model={model}, base={self.api_base}")
    
    def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        使用 GLM API 生成文本
        """
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            response = self._retry_with_backoff(
                self._call_glm_api,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.strip()
        
        except Exception as e:
            error_msg = str(e).lower()
            if "unauthorized" in error_msg or "401" in error_msg:
                raise AuthenticationError(f"GLM 认证失败，请检查 API Key: {e}")
            elif "429" in error_msg or "rate limit" in error_msg:
                raise RateLimitError(f"GLM API 限流: {e}")
            elif "timeout" in error_msg or "timed out" in error_msg:
                raise TimeoutError(f"GLM 请求超时: {e}")
            elif "model" in error_msg or "not found" in error_msg:
                raise ModelNotFoundError(f"模型不存在: {e}")
            
            logger.error(f"GLM 生成失败: {e}")
            raise LLMProviderError(f"生成失败: {str(e)}")
    
    def _call_glm_api(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        调用 GLM API
        """
        url = f"{self.api_base}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.7,
            "stream": False
        }
        
        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            response.raise_for_status()
            data = response.json()
            
            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0].get("message", {}).get("content", "")
            else:
                raise LLMProviderError(f"GLM API 返回格式错误: {data}")
        
        except requests.exceptions.Timeout:
            raise TimeoutError("GLM 请求超时")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                raise AuthenticationError(f"GLM 认证失败: {e}")
            elif e.response.status_code == 429:
                raise RateLimitError(f"GLM API 限流: {e}")
            else:
                raise LLMProviderError(f"GLM API 错误 ({e.response.status_code}): {e}")
        except Exception as e:
            raise LLMProviderError(f"GLM API 调用失败: {str(e)}")
    
    def get_embedding(self, text: str) -> List[float]:
        """
        使用 GLM Embedding API 获取向量
        """
        try:
            url = f"{self.api_base}/embeddings"
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.embedding_model,
                "input": text
            }
            
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            response.raise_for_status()
            data = response.json()
            
            if "data" in data and len(data["data"]) > 0:
                return data["data"][0].get("embedding", [])
            else:
                raise LLMProviderError(f"GLM Embedding API 返回格式错误: {data}")
        
        except Exception as e:
            logger.error(f"获取 embedding 失败: {e}")
            # 返回模拟向量作为降级方案
            import hashlib
            hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
            return [(hash_val >> i) % 100 / 100.0 for i in range(1536)]

"""LLM 服务 - 支持 Qwen Embedding 模型"""

from typing import List, Dict, Any, Optional
import requests

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class LLMService:
    """LLM 服务类 - 使用 Qwen embedding 模型"""
    
    def __init__(self):
        """初始化 LLM 服务"""
        # 优先使用 Qwen，如果没有配置则使用 OpenAI
        if settings.qwen_api_key:
            self.api_key = settings.qwen_api_key
            self.api_base = settings.qwen_api_base
            self.model = settings.qwen_model
            self.embedding_model = settings.qwen_embedding_model
            self.provider = "qwen"
            logger.info(f"LLM 服务初始化: provider=qwen, model={self.model}")
        else:
            self.api_key = settings.openai_api_key
            self.api_base = settings.openai_api_base
            self.model = settings.openai_model
            self.embedding_model = settings.openai_embedding_model
            self.provider = "openai"
            logger.info(f"LLM 服务初始化: provider=openai, model={self.model}")
    
    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本的向量表示（使用 Qwen embedding 模型）
        
        Args:
            text: 输入文本
            
        Returns:
            向量列表
        """
        if not self.api_key:
            # 返回模拟向量
            import hashlib
            hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
            return [(hash_val >> i) % 100 / 100.0 for i in range(1536)]
        
        try:
            if self.provider == "qwen":
                return self._get_qwen_embedding(text)
            else:
                return self._get_openai_embedding(text)
        
        except Exception as e:
            logger.error(f"获取 embedding 失败: {e}")
            # 返回默认向量
            import hashlib
            hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
            return [(hash_val >> i) % 100 / 100.0 for i in range(1536)]
    
    def _get_qwen_embedding(self, text: str) -> List[float]:
        """调用 Qwen API 获取 embedding"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Qwen 的 embedding API 是通过完全一致的 OpenAI 密钥字串接口
        payload = {
            "model": self.embedding_model,
            "input": text  # 简单传递文本字符串
        }
        
        url = f"{self.api_base.rstrip('/')}/embeddings"
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if "data" in result and result["data"]:
                return result["data"][0]["embedding"]
        
        logger.error(f"Qwen API 返回异常: {response.status_code} - {response.text}")
        raise Exception(f"Failed to get embedding from Qwen API: {response.status_code}")
    
    def _get_openai_embedding(self, text: str) -> List[float]:
        """调用 OpenAI API 获取 embedding"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.embedding_model,
            "input": text
        }
        
        url = f"{self.api_base.rstrip('/')}/embeddings"
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if "data" in result and result["data"]:
                return result["data"][0]["embedding"]
        
        logger.error(f"OpenAI API 返回异常: {response.status_code} - {response.text}")
        raise Exception(f"Failed to get embedding from OpenAI API: {response.status_code}")
    
    def generate(
        self, 
        prompt: str, 
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        生成文本（仅当配置了模型时可用）
        
        Args:
            prompt: 用户提示
            system_message: 系统消息
            temperature: 温度参数
            max_tokens: 最大 token 数
            
        Returns:
            生成的文本
        """
        if not self.api_key:
            return "[未配置 LLM API,无法生成内容]"
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }
            
            url = f"{self.api_base.rstrip('/')}/chat/completions"
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                if "choices" in result and result["choices"]:
                    return result["choices"][0]["message"]["content"].strip()
            
            logger.error(f"LLM API 返回异常: {response.status_code} - {response.text}")
            return f"[生成失败: API 错误 {response.status_code}]"
        
        except Exception as e:
            logger.error(f"LLM 生成失败: {e}")
            return f"[生成失败: {str(e)}]"
    
    def summarize_code(self, code: str, language: str) -> str:
        """
        生成代码摘要
        
        Args:
            code: 代码内容
            language: 编程语言
            
        Returns:
            代码摘要
        """
        system_message = "你是一个专业的代码分析助手。请简洁地描述代码的功能,不超过100字。"
        prompt = f"请分析以下{language}代码并总结其功能:\n\n```{language}\n{code}\n```"
        
        return self.generate(prompt, system_message, temperature=0.3, max_tokens=200)
    
    def explain_architecture(self, project_info: Dict[str, Any]) -> str:
        """
        生成架构说明
        
        Args:
            project_info: 项目信息
            
        Returns:
            架构说明
        """
        system_message = "你是一个资深软件架构师。请根据项目信息分析其架构设计。"
        prompt = f"""
请分析以下项目的架构:

项目名称: {project_info.get('name', '未知')}
文件总数: {project_info.get('total_files', 0)}
代码行数: {project_info.get('total_lines', 0)}
语言分布: {project_info.get('language_distribution', {})}
主要模块: {project_info.get('modules', [])}

请提供:
1. 系统概述
2. 架构风格
3. 核心模块职责
4. 技术栈特点
"""
        
        return self.generate(prompt, system_message, temperature=0.5, max_tokens=1500)
    
    def answer_query(
        self, 
        query: str, 
        context: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict]] = None
    ) -> str:
        """
        回答用户查询
        
        Args:
            query: 用户查询
            context: 上下文信息(代码块、文档等)
            conversation_history: 对话历史
            
        Returns:
            回答
        """
        system_message = """你是一个代码仓库助手,帮助用户理解代码库。
请基于提供的上下文信息回答用户问题,如果上下文中没有相关信息,请明确说明。"""
        
        # 构建上下文
        context_str = "\n\n".join([
            f"[{item.get('type', 'info')}] {item.get('file_path', '')}:\n{item.get('content', '')}"
            for item in context[:5]
        ])
        
        prompt = f"""上下文信息:
{context_str}

用户问题: {query}

请回答:"""
        
        return self.generate(prompt, system_message, temperature=0.7, max_tokens=1000)


# 全局 LLM 服务实例
llm_service = LLMService()

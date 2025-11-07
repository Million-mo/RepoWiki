"""LLM 服务 - 集成 LLM API 和向量化服务"""

from typing import List, Dict, Any, Optional
import openai

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class LLMService:
    """LLM 服务类"""
    
    def __init__(self):
        """初始化 LLM 服务"""
        self.api_key = settings.openai_api_key
        self.api_base = settings.openai_api_base
        self.model = settings.openai_model
        self.embedding_model = settings.openai_embedding_model
        
        if self.api_key:
            openai.api_key = self.api_key
            openai.api_base = self.api_base
            logger.info(f"LLM 服务初始化: model={self.model}")
        else:
            logger.warning("未配置 OpenAI API Key")
    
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
            temperature: 温度参数
            max_tokens: 最大 token 数
            
        Returns:
            生成的文本
        """
        if not self.api_key:
            return "[未配置 LLM API,无法生成内容]"
        
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            logger.error(f"LLM 生成失败: {e}")
            return f"[生成失败: {str(e)}]"
    
    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本的向量表示
        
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
            response = openai.Embedding.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        
        except Exception as e:
            logger.error(f"获取 embedding 失败: {e}")
            return [0.0] * 1536
    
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
"""LLM 服务 - 集成 LLM API 和向量化服务"""

from typing import List, Dict, Any, Optional
import openai

from repowiki.core.config import settings
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class LLMService:
    """LLM 服务类"""
    
    def __init__(self):
        """初始化 LLM 服务"""
        self.api_key = settings.openai_api_key
        self.api_base = settings.openai_api_base
        self.model = settings.openai_model
        self.embedding_model = settings.openai_embedding_model
        
        if self.api_key:
            openai.api_key = self.api_key
            openai.api_base = self.api_base
            logger.info(f"LLM 服务初始化: model={self.model}")
        else:
            logger.warning("未配置 OpenAI API Key")
    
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
            temperature: 温度参数
            max_tokens: 最大 token 数
            
        Returns:
            生成的文本
        """
        if not self.api_key:
            return "[未配置 LLM API,无法生成内容]"
        
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            logger.error(f"LLM 生成失败: {e}")
            return f"[生成失败: {str(e)}]"
    
    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本的向量表示
        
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
            response = openai.Embedding.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        
        except Exception as e:
            logger.error(f"获取 embedding 失败: {e}")
            return [0.0] * 1536
    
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

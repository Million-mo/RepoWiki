"""配置管理模块"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # LLM Service - OpenAI
    openai_api_key: str = ""
    openai_api_base: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4-turbo-preview"
    openai_embedding_model: str = "text-embedding-3-small"
    
    # LLM Service - Qwen
    qwen_api_key: str = "sk-82d016a8f808468894626e0ec54a0d2a"
    qwen_api_base: str = ""
    qwen_model: str = ""
    qwen_embedding_model: str = ""
    
    # LLM Service - GLM
    glm_api_key: str = "84ce0a29f28aac17680ac6a72afec6d5.9TvbVrxkTynpnhY5"
    glm_api_base: str = "https://open.bigmodel.cn/api/paas/v4"
    glm_model: str = "glm-4-flash"
    glm_embedding_model: str = "embedding-2"
    
    # Vector Store
    vector_store_type: str = "simple"
    chroma_persist_dir: str = "./data/chroma"
    
    # Graph Store
    graph_store_type: str = "networkx"
    graph_persist_dir: str = "./data/graph"
    
    # Metadata Store
    metadata_store_type: str = "sqlite"
    sqlite_db_path: str = "./data/repowiki.db"
    
    # Cache
    cache_enabled: bool = True
    cache_dir: str = "./data/cache"
    
    # Application
    log_level: str = "INFO"
    max_workers: int = 4
    chunk_size: int = 1000


# 全局配置实例
settings = Settings()

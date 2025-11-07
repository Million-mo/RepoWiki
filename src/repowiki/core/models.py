"""核心数据模型定义"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FileType(str, Enum):
    """文件类型枚举"""
    SOURCE = "source"
    CONFIG = "config"
    DOCUMENT = "document"
    TEST = "test"
    BUILD = "build"
    OTHER = "other"


class BlockType(str, Enum):
    """代码块类型枚举"""
    FUNCTION = "function"
    CLASS = "class"
    METHOD = "method"
    INTERFACE = "interface"
    MODULE = "module"


class DependencyScope(str, Enum):
    """依赖范围枚举"""
    PRODUCTION = "production"
    DEVELOPMENT = "development"
    TEST = "test"


class FileMetadata(BaseModel):
    """文件元数据模型"""
    file_id: str = Field(..., description="文件唯一标识")
    project_id: str = Field(..., description="所属项目ID")
    file_path: str = Field(..., description="文件相对路径")
    file_type: FileType = Field(..., description="文件类型")
    language: Optional[str] = Field(None, description="编程语言")
    size: int = Field(..., description="文件大小(字节)")
    lines_of_code: int = Field(0, description="代码行数")
    last_modified: datetime = Field(..., description="最后修改时间")
    content_hash: str = Field(..., description="文件内容哈希值")
    parent_directory: str = Field(..., description="父目录路径")
    functions: List[str] = Field(default_factory=list, description="包含的函数列表")
    classes: List[str] = Field(default_factory=list, description="包含的类列表")
    imports: List[str] = Field(default_factory=list, description="导入的模块")


class ProjectMetadata(BaseModel):
    """项目元数据模型"""
    project_id: str = Field(..., description="项目唯一标识")
    project_name: str = Field(..., description="项目名称")
    project_path: str = Field(..., description="项目路径")
    language_distribution: Dict[str, int] = Field(
        default_factory=dict, 
        description="语言分布统计 {language: line_count}"
    )
    total_files: int = Field(0, description="文件总数")
    total_lines: int = Field(0, description="代码总行数")
    last_analyzed: Optional[datetime] = Field(None, description="最后分析时间")
    analysis_version: str = Field("0.1.0", description="分析器版本")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")


class CodeBlock(BaseModel):
    """代码块索引模型"""
    block_id: str = Field(..., description="代码块唯一标识")
    project_id: str = Field(..., description="所属项目ID")
    file_path: str = Field(..., description="文件路径")
    block_type: BlockType = Field(..., description="代码块类型")
    name: str = Field(..., description="函数/类名称")
    line_range: Dict[str, int] = Field(..., description="行号范围 {start, end}")
    code_content: str = Field(..., description="代码内容")
    summary: Optional[str] = Field(None, description="LLM 生成的摘要")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加元数据")


class FunctionNode(BaseModel):
    """函数节点模型"""
    function_name: str = Field(..., description="函数名称")
    file_path: str = Field(..., description="文件路径")
    start_line: int = Field(..., description="起始行号")
    end_line: int = Field(..., description="结束行号")
    parameters: List[str] = Field(default_factory=list, description="参数列表")
    return_type: Optional[str] = Field(None, description="返回类型")
    docstring: Optional[str] = Field(None, description="文档字符串")


class ClassNode(BaseModel):
    """类节点模型"""
    class_name: str = Field(..., description="类名称")
    file_path: str = Field(..., description="文件路径")
    start_line: int = Field(..., description="起始行号")
    end_line: int = Field(..., description="结束行号")
    methods: List[str] = Field(default_factory=list, description="方法列表")
    properties: List[str] = Field(default_factory=list, description="属性列表")
    parent_classes: List[str] = Field(default_factory=list, description="父类列表")
    docstring: Optional[str] = Field(None, description="文档字符串")


class DependencyEdge(BaseModel):
    """依赖边模型"""
    source: str = Field(..., description="源文件/模块")
    target: str = Field(..., description="目标文件/模块")
    imported_symbols: List[str] = Field(default_factory=list, description="导入的符号")
    import_type: str = Field("static", description="导入类型(static/dynamic)")


class CallEdge(BaseModel):
    """调用边模型"""
    caller: str = Field(..., description="调用者")
    callee: str = Field(..., description="被调用者")
    call_site_line: int = Field(..., description="调用位置行号")
    call_type: str = Field("direct", description="调用类型(direct/indirect)")


class QueryType(str, Enum):
    """查询类型枚举"""
    CODE_SEARCH = "code_search"
    CALL_CHAIN = "call_chain"
    ARCHITECTURE = "architecture"
    DEPENDENCY = "dependency"
    DATA_FLOW = "data_flow"
    CODE_EXPLAIN = "code_explain"


class ExecutionStep(BaseModel):
    """执行步骤模型"""
    step_id: str = Field(..., description="步骤标识")
    tool_name: str = Field(..., description="工具名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="工具参数")
    dependencies: List[str] = Field(default_factory=list, description="依赖的前置步骤")
    output_key: str = Field(..., description="结果存储键")


class QueryPlan(BaseModel):
    """查询执行计划模型"""
    query_type: QueryType = Field(..., description="查询类型")
    steps: List[ExecutionStep] = Field(default_factory=list, description="执行步骤列表")
    tools_required: List[str] = Field(default_factory=list, description="需要的工具列表")
    estimated_complexity: str = Field("medium", description="预估复杂度(low/medium/high)")


class ConversationMessage(BaseModel):
    """对话消息模型"""
    role: str = Field(..., description="角色(user/assistant/system)")
    content: str = Field(..., description="消息内容")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加信息")


class SessionContext(BaseModel):
    """会话上下文模型"""
    session_id: str = Field(..., description="会话唯一标识")
    project_id: str = Field(..., description="关联项目ID")
    user_id: Optional[str] = Field(None, description="用户标识")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    last_activity: datetime = Field(default_factory=datetime.now, description="最后活动时间")
    conversation_history: List[ConversationMessage] = Field(
        default_factory=list, 
        description="对话历史"
    )
    context_variables: Dict[str, Any] = Field(default_factory=dict, description="上下文变量")


class QueryResult(BaseModel):
    """查询结果模型"""
    type: str = Field(..., description="结果类型(code_block/document/explanation)")
    content: str = Field(..., description="内容或代码")
    file_path: Optional[str] = Field(None, description="文件路径")
    line_range: Optional[Dict[str, int]] = Field(None, description="行号范围")
    relevance_score: float = Field(0.0, description="相关度分数(0-1)")
    summary: Optional[str] = Field(None, description="结果摘要")


class QueryResponse(BaseModel):
    """查询响应模型"""
    session_id: str = Field(..., description="会话标识符")
    query: str = Field(..., description="用户查询")
    understanding: str = Field(..., description="对查询的理解说明")
    results: List[QueryResult] = Field(default_factory=list, description="查询结果列表")
    related_docs: List[str] = Field(default_factory=list, description="相关文档链接")
"""核心数据模型定义"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FileType(str, Enum):
    """文件类型枚举"""
    SOURCE = "source"
    CONFIG = "config"
    DOCUMENT = "document"
    TEST = "test"
    BUILD = "build"
    OTHER = "other"


class BlockType(str, Enum):
    """代码块类型枚举"""
    FUNCTION = "function"
    CLASS = "class"
    METHOD = "method"
    INTERFACE = "interface"
    MODULE = "module"


class DependencyScope(str, Enum):
    """依赖范围枚举"""
    PRODUCTION = "production"
    DEVELOPMENT = "development"
    TEST = "test"


class FileMetadata(BaseModel):
    """文件元数据模型"""
    file_id: str = Field(..., description="文件唯一标识")
    project_id: str = Field(..., description="所属项目ID")
    file_path: str = Field(..., description="文件相对路径")
    file_type: FileType = Field(..., description="文件类型")
    language: Optional[str] = Field(None, description="编程语言")
    size: int = Field(..., description="文件大小(字节)")
    lines_of_code: int = Field(0, description="代码行数")
    last_modified: datetime = Field(..., description="最后修改时间")
    content_hash: str = Field(..., description="文件内容哈希值")
    parent_directory: str = Field(..., description="父目录路径")
    functions: List[str] = Field(default_factory=list, description="包含的函数列表")
    classes: List[str] = Field(default_factory=list, description="包含的类列表")
    imports: List[str] = Field(default_factory=list, description="导入的模块")


class ProjectMetadata(BaseModel):
    """项目元数据模型"""
    project_id: str = Field(..., description="项目唯一标识")
    project_name: str = Field(..., description="项目名称")
    project_path: str = Field(..., description="项目路径")
    language_distribution: Dict[str, int] = Field(
        default_factory=dict, 
        description="语言分布统计 {language: line_count}"
    )
    total_files: int = Field(0, description="文件总数")
    total_lines: int = Field(0, description="代码总行数")
    last_analyzed: Optional[datetime] = Field(None, description="最后分析时间")
    analysis_version: str = Field("0.1.0", description="分析器版本")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")


class CodeBlock(BaseModel):
    """代码块索引模型"""
    block_id: str = Field(..., description="代码块唯一标识")
    project_id: str = Field(..., description="所属项目ID")
    file_path: str = Field(..., description="文件路径")
    block_type: BlockType = Field(..., description="代码块类型")
    name: str = Field(..., description="函数/类名称")
    line_range: Dict[str, int] = Field(..., description="行号范围 {start, end}")
    code_content: str = Field(..., description="代码内容")
    summary: Optional[str] = Field(None, description="LLM 生成的摘要")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加元数据")


class FunctionNode(BaseModel):
    """函数节点模型"""
    function_name: str = Field(..., description="函数名称")
    file_path: str = Field(..., description="文件路径")
    start_line: int = Field(..., description="起始行号")
    end_line: int = Field(..., description="结束行号")
    parameters: List[str] = Field(default_factory=list, description="参数列表")
    return_type: Optional[str] = Field(None, description="返回类型")
    docstring: Optional[str] = Field(None, description="文档字符串")


class ClassNode(BaseModel):
    """类节点模型"""
    class_name: str = Field(..., description="类名称")
    file_path: str = Field(..., description="文件路径")
    start_line: int = Field(..., description="起始行号")
    end_line: int = Field(..., description="结束行号")
    methods: List[str] = Field(default_factory=list, description="方法列表")
    properties: List[str] = Field(default_factory=list, description="属性列表")
    parent_classes: List[str] = Field(default_factory=list, description="父类列表")
    docstring: Optional[str] = Field(None, description="文档字符串")


class DependencyEdge(BaseModel):
    """依赖边模型"""
    source: str = Field(..., description="源文件/模块")
    target: str = Field(..., description="目标文件/模块")
    imported_symbols: List[str] = Field(default_factory=list, description="导入的符号")
    import_type: str = Field("static", description="导入类型(static/dynamic)")


class CallEdge(BaseModel):
    """调用边模型"""
    caller: str = Field(..., description="调用者")
    callee: str = Field(..., description="被调用者")
    call_site_line: int = Field(..., description="调用位置行号")
    call_type: str = Field("direct", description="调用类型(direct/indirect)")


class QueryType(str, Enum):
    """查询类型枚举"""
    CODE_SEARCH = "code_search"
    CALL_CHAIN = "call_chain"
    ARCHITECTURE = "architecture"
    DEPENDENCY = "dependency"
    DATA_FLOW = "data_flow"
    CODE_EXPLAIN = "code_explain"


class ExecutionStep(BaseModel):
    """执行步骤模型"""
    step_id: str = Field(..., description="步骤标识")
    tool_name: str = Field(..., description="工具名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="工具参数")
    dependencies: List[str] = Field(default_factory=list, description="依赖的前置步骤")
    output_key: str = Field(..., description="结果存储键")


class QueryPlan(BaseModel):
    """查询执行计划模型"""
    query_type: QueryType = Field(..., description="查询类型")
    steps: List[ExecutionStep] = Field(default_factory=list, description="执行步骤列表")
    tools_required: List[str] = Field(default_factory=list, description="需要的工具列表")
    estimated_complexity: str = Field("medium", description="预估复杂度(low/medium/high)")


class ConversationMessage(BaseModel):
    """对话消息模型"""
    role: str = Field(..., description="角色(user/assistant/system)")
    content: str = Field(..., description="消息内容")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="附加信息")


class SessionContext(BaseModel):
    """会话上下文模型"""
    session_id: str = Field(..., description="会话唯一标识")
    project_id: str = Field(..., description="关联项目ID")
    user_id: Optional[str] = Field(None, description="用户标识")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    last_activity: datetime = Field(default_factory=datetime.now, description="最后活动时间")
    conversation_history: List[ConversationMessage] = Field(
        default_factory=list, 
        description="对话历史"
    )
    context_variables: Dict[str, Any] = Field(default_factory=dict, description="上下文变量")


class QueryResult(BaseModel):
    """查询结果模型"""
    type: str = Field(..., description="结果类型(code_block/document/explanation)")
    content: str = Field(..., description="内容或代码")
    file_path: Optional[str] = Field(None, description="文件路径")
    line_range: Optional[Dict[str, int]] = Field(None, description="行号范围")
    relevance_score: float = Field(0.0, description="相关度分数(0-1)")
    summary: Optional[str] = Field(None, description="结果摘要")


class QueryResponse(BaseModel):
    """查询响应模型"""
    session_id: str = Field(..., description="会话标识符")
    query: str = Field(..., description="用户查询")
    understanding: str = Field(..., description="对查询的理解说明")
    results: List[QueryResult] = Field(default_factory=list, description="查询结果列表")
    related_docs: List[str] = Field(default_factory=list, description="相关文档链接")

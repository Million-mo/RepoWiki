# RepoWiki 代码仓库分析与文档生成系统设计

## 一、系统概述

### 1.1 设计目标

构建一个智能代码仓库分析和文档生成系统 RepoWiki,能够自动读取代码项目,进行深度分析,生成包含架构设计、模块说明、接口文档等内容的 Wiki 文档,并提供基于 Agentic RAG 的智能检索引擎,支持用户自然语言查询并返回理解说明和相关代码块索引。

### 1.2 核心能力

- **语言无关的代码分析**: 通过通用方式解析项目结构,不依赖特定编程语言的解析器
- **深度静态分析**: 识别文件结构、函数/类定义、依赖关系、调用链、数据流
- **智能文档生成**: 自动生成 Markdown 格式的 Wiki 文档,包含架构设计、模块说明、接口文档
- **Agentic RAG 检索**: 具备完整 Agent 能力的检索引擎,支持任务分解、工具调用、多轮对话
- **多端部署**: 支持本地命令行工具和 Web 服务两种部署方式

### 1.3 系统边界

**系统负责:**
- 代码仓库的扫描和结构解析
- 依赖关系和调用链的静态分析
- Wiki 文档的自动生成和更新
- 代码块的向量化索引
- 用户查询的智能理解和响应生成

**系统不负责:**
- 代码的动态执行和运行时分析
- 代码质量评分和漏洞扫描
- 代码的自动重构或修改建议

## 二、架构设计

### 2.1 系统架构

系统采用分层架构,由以下核心模块组成:

```mermaid
graph TB
    subgraph "用户接口层"
        CLI[命令行工具]
        WebUI[Web 前端]
        API[REST API]
    end
    
    subgraph "应用服务层"
        AgentOrchestrator[Agent 编排器]
        QueryPlanner[查询规划器]
        DocGenerator[文档生成器]
        TaskDecomposer[任务分解器]
    end
    
    subgraph "核心分析层"
        RepoScanner[仓库扫描器]
        DependencyAnalyzer[依赖分析器]
        CallChainAnalyzer[调用链分析器]
        DataFlowAnalyzer[数据流分析器]
    end
    
    subgraph "知识管理层"
        VectorStore[向量存储]
        GraphStore[图数据库]
        DocStore[文档存储]
        MetadataStore[元数据存储]
    end
    
    subgraph "基础设施层"
        LLMService[LLM 服务]
        EmbeddingService[向量化服务]
        CacheService[缓存服务]
    end
    
    CLI --> AgentOrchestrator
    WebUI --> API
    API --> AgentOrchestrator
    
    AgentOrchestrator --> QueryPlanner
    AgentOrchestrator --> DocGenerator
    AgentOrchestrator --> TaskDecomposer
    
    QueryPlanner --> RepoScanner
    QueryPlanner --> DependencyAnalyzer
    DocGenerator --> RepoScanner
    DocGenerator --> DependencyAnalyzer
    
    RepoScanner --> CallChainAnalyzer
    RepoScanner --> DataFlowAnalyzer
    DependencyAnalyzer --> CallChainAnalyzer
    
    CallChainAnalyzer --> GraphStore
    DataFlowAnalyzer --> GraphStore
    DocGenerator --> DocStore
    RepoScanner --> MetadataStore
    
    QueryPlanner --> VectorStore
    QueryPlanner --> LLMService
    DocGenerator --> LLMService
    TaskDecomposer --> LLMService
    
    VectorStore --> EmbeddingService
    AgentOrchestrator --> CacheService
```

### 2.2 数据流设计

#### 2.2.1 文档生成流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant CLI as CLI/API
    participant DocGen as 文档生成器
    participant Scanner as 仓库扫描器
    participant Analyzer as 分析器组件
    participant LLM as LLM 服务
    participant Store as 存储层
    
    User->>CLI: 指定项目路径
    CLI->>DocGen: 启动文档生成任务
    DocGen->>Scanner: 扫描项目结构
    Scanner->>Store: 保存文件元数据
    Scanner-->>DocGen: 返回项目结构树
    
    DocGen->>Analyzer: 分析依赖关系
    Analyzer->>Store: 保存依赖图
    Analyzer-->>DocGen: 返回依赖关系
    
    DocGen->>Analyzer: 分析调用链
    Analyzer->>Store: 保存调用图
    Analyzer-->>DocGen: 返回调用链
    
    DocGen->>LLM: 请求架构理解
    LLM-->>DocGen: 返回架构说明
    
    DocGen->>Store: 生成并保存 Markdown 文档
    DocGen->>Store: 创建代码块向量索引
    DocGen-->>CLI: 返回生成结果
    CLI-->>User: 显示文档路径
```

#### 2.2.2 智能检索流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Agent as Agent 编排器
    participant Planner as 查询规划器
    participant Tools as 工具集
    participant Vector as 向量存储
    participant Graph as 图数据库
    participant LLM as LLM 服务
    
    User->>Agent: 输入自然语言查询
    Agent->>LLM: 理解用户意图
    LLM-->>Agent: 返回意图分析
    
    Agent->>Planner: 制定查询计划
    Planner->>Planner: 任务分解
    Planner-->>Agent: 返回执行步骤
    
    loop 执行每个步骤
        Agent->>Tools: 调用相应工具
        alt 语义搜索
            Tools->>Vector: 向量相似度检索
            Vector-->>Tools: 返回相关代码块
        else 关系查询
            Tools->>Graph: 图查询调用链
            Graph-->>Tools: 返回关系路径
        end
        Tools-->>Agent: 返回工具结果
    end
    
    Agent->>LLM: 综合结果生成回答
    LLM-->>Agent: 返回自然语言响应
    Agent-->>User: 展示理解说明和代码索引
```

## 三、核心模块设计

### 3.1 仓库扫描器 (RepoScanner)

#### 3.1.1 职责
- 遍历项目目录结构
- 识别代码文件和配置文件
- 提取文件基本信息(路径、大小、修改时间等)
- 过滤忽略文件(根据 .gitignore 等规则)

#### 3.1.2 扫描策略

| 文件类型 | 识别规则 | 优先级 |
|---------|---------|--------|
| 源代码文件 | 常见代码文件扩展名(.py, .java, .js, .go, .cpp 等) | 高 |
| 配置文件 | package.json, pom.xml, requirements.txt, go.mod 等 | 高 |
| 文档文件 | README.md, CHANGELOG.md, docs/ 目录 | 中 |
| 构建脚本 | Makefile, build.sh, Dockerfile 等 | 中 |
| 测试文件 | test/, __tests__/, *_test.*, *Test.* 等 | 低 |

#### 3.1.3 输出数据模型

| 字段名 | 类型 | 说明 |
|-------|------|------|
| file_path | 字符串 | 文件相对路径 |
| file_type | 枚举 | 文件类型(源码/配置/文档/测试) |
| size | 整数 | 文件大小(字节) |
| language | 字符串 | 推测的编程语言 |
| last_modified | 时间戳 | 最后修改时间 |
| content_hash | 字符串 | 文件内容哈希值 |
| parent_directory | 字符串 | 父目录路径 |

### 3.2 依赖分析器 (DependencyAnalyzer)

#### 3.2.1 职责
- 解析文件间的导入/引用关系
- 构建模块依赖图
- 识别循环依赖
- 计算模块耦合度

#### 3.2.2 分析维度

**文件级依赖:**
- 通过 import/require/include 语句识别直接依赖
- 区分内部依赖和外部依赖
- 记录依赖的具体符号(类、函数、变量)

**模块级依赖:**
- 按目录结构聚合文件依赖
- 识别模块边界
- 计算模块间的依赖强度

**外部依赖:**
- 从配置文件提取第三方库依赖
- 记录依赖版本信息
- 识别依赖的用途范围(生产/开发/测试)

#### 3.2.3 依赖图数据模型

| 节点类型 | 属性 |
|---------|------|
| 文件节点 | file_path, language, lines_of_code |
| 模块节点 | module_name, directory_path, file_count |
| 外部库节点 | package_name, version, source |

| 边类型 | 属性 |
|--------|------|
| 文件依赖边 | imported_symbols, import_type(static/dynamic) |
| 模块依赖边 | dependency_count, coupling_score |
| 外部依赖边 | dependency_scope(production/dev/test) |

### 3.3 调用链分析器 (CallChainAnalyzer)

#### 3.3.1 职责
- 识别函数/方法的定义位置
- 分析函数调用关系
- 构建调用图
- 追踪数据在调用链中的传递

#### 3.3.2 分析方法

**通用模式识别:**
- 使用正则表达式识别函数定义模式(def, function, func, void, public 等关键字)
- 识别函数调用模式(标识符后跟括号)
- 识别类/结构体定义和方法

**作用域分析:**
- 追踪变量和函数的作用域
- 区分局部调用和跨文件调用
- 识别对象方法调用和静态调用

**调用链构建:**
- 从入口点(main, handler 等)开始深度遍历
- 记录调用层级和路径
- 识别递归调用和循环调用

#### 3.3.3 调用图数据模型

| 节点类型 | 属性 |
|---------|------|
| 函数节点 | function_name, file_path, start_line, end_line, parameters, return_type |
| 类节点 | class_name, file_path, methods, properties |

| 边类型 | 属性 |
|--------|------|
| 调用边 | caller, callee, call_site_line, call_type(direct/indirect) |
| 继承边 | parent_class, child_class |
| 实现边 | interface, implementation |

### 3.4 数据流分析器 (DataFlowAnalyzer)

#### 3.4.1 职责
- 追踪变量的定义和使用
- 分析数据在函数间的传递
- 识别数据转换和处理流程
- 发现关键数据结构

#### 3.4.2 分析策略

**变量追踪:**
- 识别变量声明和赋值
- 追踪变量在作用域内的使用
- 识别变量的数据类型(通过类型标注或推断)

**参数传递:**
- 分析函数参数和返回值
- 追踪参数在调用链中的传递
- 识别数据的转换点

**数据结构识别:**
- 提取类、结构体、接口定义
- 识别常用的数据模型(DTO, Entity 等)
- 分析数据结构之间的关系

### 3.5 文档生成器 (DocGenerator)

#### 3.5.1 职责
- 基于分析结果生成 Markdown 文档
- 调用 LLM 生成架构说明和模块描述
- 组织文档结构和章节
- 生成目录和索引

#### 3.5.2 文档结构设计

```mermaid
graph LR
    Index[首页 index.md]
    Arch[架构设计 architecture.md]
    Modules[模块说明 modules/]
    APIs[接口文档 apis/]
    DataModels[数据模型 data-models.md]
    Dependencies[依赖关系 dependencies.md]
    
    Index --> Arch
    Index --> Modules
    Index --> APIs
    Index --> DataModels
    Index --> Dependencies
    
    Modules --> ModuleA[模块A.md]
    Modules --> ModuleB[模块B.md]
    
    APIs --> API1[服务1 APIs.md]
    APIs --> API2[服务2 APIs.md]
```

#### 3.5.3 文档内容模板

**架构设计文档包含:**
- 系统概述和设计目标
- 整体架构图(基于模块依赖关系生成)
- 核心模块说明(通过 LLM 理解模块职责)
- 技术栈和外部依赖
- 数据流和交互流程

**模块说明文档包含:**
- 模块名称和路径
- 模块职责(LLM 生成)
- 包含的文件列表
- 对外提供的接口
- 依赖的其他模块
- 关键函数和类说明

**接口文档包含:**
- API 端点路径(从路由配置提取)
- 请求参数和响应格式
- 相关代码位置索引
- 调用该接口的代码示例引用

**数据模型文档包含:**
- 数据结构定义
- 字段说明和类型
- 数据关系图
- 使用该模型的代码位置

### 3.6 Agent 编排器 (AgentOrchestrator)

#### 3.6.1 职责
- 接收用户查询并理解意图
- 编排多个工具和服务协同工作
- 管理对话上下文和状态
- 生成最终响应

#### 3.6.2 Agent 工作流程

```mermaid
stateDiagram-v2
    [*] --> 接收查询
    接收查询 --> 意图理解
    意图理解 --> 任务分解
    任务分解 --> 工具选择
    工具选择 --> 工具执行
    工具执行 --> 结果聚合
    结果聚合 --> 判断是否完成
    判断是否完成 --> 工具选择: 未完成,需要更多信息
    判断是否完成 --> 生成响应: 完成
    生成响应 --> [*]
```

#### 3.6.3 Agent 能力设计

**规划能力:**
- 将复杂查询分解为多个子任务
- 确定任务执行顺序和依赖关系
- 动态调整执行计划

**工具调用能力:**
- 根据任务类型选择合适的工具
- 传递正确的参数给工具
- 处理工具返回结果

**记忆能力:**
- 维护对话历史
- 记录中间结果
- 支持上下文关联查询

**反思能力:**
- 评估当前结果是否满足用户需求
- 识别需要补充的信息
- 决定是否需要进一步操作

### 3.7 查询规划器 (QueryPlanner)

#### 3.7.1 职责
- 分析用户查询类型
- 制定查询执行计划
- 选择合适的检索策略
- 优化查询性能

#### 3.7.2 查询类型分类

| 查询类型 | 示例 | 检索策略 |
|---------|------|---------|
| 代码搜索 | "找到处理用户登录的代码" | 向量检索 + 关键词过滤 |
| 调用链查询 | "哪些地方调用了这个函数?" | 图数据库查询 |
| 架构理解 | "系统的认证流程是怎样的?" | 文档检索 + LLM 综合 |
| 依赖分析 | "这个模块依赖哪些外部库?" | 依赖图查询 |
| 数据流追踪 | "用户数据是如何被处理的?" | 数据流图遍历 + LLM 解释 |
| 代码解释 | "这段代码做了什么?" | 代码片段提取 + LLM 分析 |

#### 3.7.3 执行计划结构

| 字段 | 类型 | 说明 |
|------|------|------|
| query_type | 枚举 | 查询类型 |
| steps | 数组 | 执行步骤列表 |
| tools_required | 数组 | 需要的工具列表 |
| estimated_complexity | 枚举 | 预估复杂度(低/中/高) |

**单个步骤结构:**

| 字段 | 类型 | 说明 |
|------|------|------|
| step_id | 字符串 | 步骤标识 |
| tool_name | 字符串 | 工具名称 |
| parameters | 对象 | 工具参数 |
| dependencies | 数组 | 依赖的前置步骤 |
| output_key | 字符串 | 结果存储键 |

### 3.8 工具集设计

#### 3.8.1 可用工具清单

| 工具名称 | 功能描述 | 输入 | 输出 |
|---------|---------|------|------|
| semantic_search | 语义搜索代码块 | 查询文本、top_k | 相关代码片段列表 |
| keyword_search | 关键词搜索 | 关键词、文件类型过滤 | 匹配的文件和行号 |
| find_callers | 查找调用者 | 函数名、文件路径 | 调用位置列表 |
| find_callees | 查找被调用函数 | 函数名、文件路径 | 被调用函数列表 |
| get_dependencies | 获取依赖关系 | 模块名/文件路径 | 依赖列表 |
| trace_data_flow | 追踪数据流 | 变量名、起始位置 | 数据流路径 |
| get_file_content | 获取文件内容 | 文件路径、行号范围 | 代码内容 |
| get_module_info | 获取模块信息 | 模块名 | 模块说明文档 |
| explain_code | 代码解释 | 代码片段 | LLM 生成的解释 |

#### 3.8.2 工具接口规范

每个工具需要提供统一的接口:
- 工具名称和描述
- 输入参数定义(名称、类型、是否必需、说明)
- 输出格式定义
- 错误处理规范
- 执行超时时间

### 3.9 向量存储 (VectorStore)

#### 3.9.1 职责
- 存储代码块的向量表示
- 提供高效的向量相似度检索
- 管理向量索引的更新

#### 3.9.2 向量化策略

**代码块分割:**
- 按函数/方法为单位分割
- 保留完整的类定义
- 包含必要的上下文(注释、文档字符串)

**向量化内容:**
- 代码本身
- 代码注释和文档
- 函数/类名称
- LLM 生成的代码功能描述

**元数据附加:**

| 元数据字段 | 说明 |
|-----------|------|
| file_path | 代码所在文件 |
| start_line | 起始行号 |
| end_line | 结束行号 |
| function_name | 函数/方法名 |
| class_name | 所属类名 |
| language | 编程语言 |
| summary | 功能摘要 |

#### 3.9.3 检索策略

- 使用余弦相似度计算向量距离
- 支持混合检索(向量 + 关键词)
- 支持过滤条件(文件路径、语言、模块等)
- 返回 top-k 结果,默认 k=5

### 3.10 图数据库 (GraphStore)

#### 3.10.1 职责
- 存储代码关系图(依赖图、调用图)
- 提供图遍历和路径查询
- 支持复杂的关系查询

#### 3.10.2 图模式设计

**节点类型:**
- File: 文件节点
- Function: 函数节点
- Class: 类节点
- Module: 模块节点
- Package: 外部包节点

**关系类型:**
- DEPENDS_ON: 依赖关系
- CALLS: 调用关系
- INHERITS: 继承关系
- IMPLEMENTS: 实现关系
- CONTAINS: 包含关系(文件包含函数,模块包含文件)

#### 3.10.3 常见查询模式

| 查询目的 | 图查询描述 |
|---------|-----------|
| 查找调用者 | 查找所有指向目标函数的 CALLS 边的起始节点 |
| 查找被调用函数 | 查找所有从目标函数出发的 CALLS 边的目标节点 |
| 调用链路径 | 查找从函数 A 到函数 B 的所有路径 |
| 模块依赖深度 | 计算从模块 A 出发通过 DEPENDS_ON 边能到达的所有节点 |
| 循环依赖检测 | 查找依赖图中的环 |

## 四、接口设计

### 4.1 命令行接口 (CLI)

#### 4.1.1 文档生成命令

**命令格式:**
```
repowiki generate <project_path> [options]
```

**参数说明:**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| project_path | 字符串 | 是 | 项目根目录路径 |
| --output | 字符串 | 否 | 文档输出目录,默认为 ./wiki |
| --exclude | 字符串 | 否 | 排除的目录或文件模式 |
| --depth | 整数 | 否 | 分析深度,默认为深度分析 |
| --incremental | 布尔 | 否 | 增量更新模式 |

**输出示例:**
- 扫描进度显示
- 分析阶段提示
- 生成的文档列表
- 索引创建状态

#### 4.1.2 交互式查询命令

**命令格式:**
```
repowiki query <project_path> [options]
```

**参数说明:**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| project_path | 字符串 | 是 | 项目根目录路径 |
| --interactive | 布尔 | 否 | 进入交互模式 |
| --query | 字符串 | 否 | 直接查询语句 |

**交互模式行为:**
- 显示欢迎信息和可用命令
- 支持多轮对话
- 显示查询结果和代码位置
- 支持查看代码详情
- 输入 exit 退出

### 4.2 Web API 接口

#### 4.2.1 文档生成 API

**端点:** POST /api/v1/projects/analyze

**请求体:**

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| project_path | 字符串 | 是 | 项目路径或 Git 仓库 URL |
| options | 对象 | 否 | 分析选项配置 |

**响应:**

| 字段 | 类型 | 说明 |
|------|------|------|
| task_id | 字符串 | 任务标识符 |
| status | 枚举 | 任务状态(pending/running/completed/failed) |
| message | 字符串 | 状态说明 |

#### 4.2.2 任务状态查询 API

**端点:** GET /api/v1/projects/analyze/{task_id}

**响应:**

| 字段 | 类型 | 说明 |
|------|------|------|
| task_id | 字符串 | 任务标识符 |
| status | 枚举 | 任务状态 |
| progress | 整数 | 进度百分比(0-100) |
| current_stage | 字符串 | 当前阶段说明 |
| result | 对象 | 任务完成后的结果 |

#### 4.2.3 智能查询 API

**端点:** POST /api/v1/query

**请求体:**

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| project_id | 字符串 | 是 | 项目标识符 |
| query | 字符串 | 是 | 用户查询语句 |
| session_id | 字符串 | 否 | 会话标识,用于多轮对话 |
| options | 对象 | 否 | 查询选项(如 top_k) |

**响应:**

| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | 字符串 | 会话标识符 |
| query | 字符串 | 用户查询 |
| understanding | 字符串 | 对查询的理解说明 |
| results | 数组 | 查询结果列表 |
| related_docs | 数组 | 相关文档链接 |

**结果项结构:**

| 字段 | 类型 | 说明 |
|------|------|------|
| type | 枚举 | 结果类型(code_block/document/explanation) |
| content | 字符串 | 内容或代码 |
| file_path | 字符串 | 文件路径 |
| line_range | 对象 | 行号范围 {start, end} |
| relevance_score | 浮点数 | 相关度分数(0-1) |
| summary | 字符串 | 结果摘要 |

#### 4.2.4 文档获取 API

**端点:** GET /api/v1/projects/{project_id}/docs

**查询参数:**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| path | 字符串 | 否 | 文档路径,不传则返回目录 |

**响应:**

| 字段 | 类型 | 说明 |
|------|------|------|
| path | 字符串 | 文档路径 |
| content | 字符串 | Markdown 内容 |
| last_updated | 时间戳 | 最后更新时间 |

#### 4.2.5 代码文件获取 API

**端点:** GET /api/v1/projects/{project_id}/files

**查询参数:**

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| file_path | 字符串 | 是 | 文件路径 |
| start_line | 整数 | 否 | 起始行号 |
| end_line | 整数 | 否 | 结束行号 |

**响应:**

| 字段 | 类型 | 说明 |
|------|------|------|
| file_path | 字符串 | 文件路径 |
| language | 字符串 | 编程语言 |
| content | 字符串 | 代码内容 |
| line_range | 对象 | 实际返回的行号范围 |

## 五、数据模型设计

### 5.1 项目元数据模型

| 字段 | 类型 | 说明 |
|------|------|------|
| project_id | 字符串 | 项目唯一标识 |
| project_name | 字符串 | 项目名称 |
| project_path | 字符串 | 项目路径 |
| language_distribution | 对象 | 语言分布统计 {language: line_count} |
| total_files | 整数 | 文件总数 |
| total_lines | 整数 | 代码总行数 |
| last_analyzed | 时间戳 | 最后分析时间 |
| analysis_version | 字符串 | 分析器版本 |

### 5.2 文件元数据模型

| 字段 | 类型 | 说明 |
|------|------|------|
| file_id | 字符串 | 文件唯一标识 |
| project_id | 字符串 | 所属项目 |
| file_path | 字符串 | 文件相对路径 |
| file_type | 枚举 | 文件类型 |
| language | 字符串 | 编程语言 |
| lines_of_code | 整数 | 代码行数 |
| functions | 数组 | 包含的函数列表 |
| classes | 数组 | 包含的类列表 |
| imports | 数组 | 导入的模块 |
| content_hash | 字符串 | 内容哈希 |

### 5.3 代码块索引模型

| 字段 | 类型 | 说明 |
|------|------|------|
| block_id | 字符串 | 代码块唯一标识 |
| project_id | 字符串 | 所属项目 |
| file_path | 字符串 | 文件路径 |
| block_type | 枚举 | 类型(function/class/method) |
| name | 字符串 | 函数/类名称 |
| line_range | 对象 | 行号范围 |
| code_content | 字符串 | 代码内容 |
| embedding | 数组 | 向量表示 |
| summary | 字符串 | LLM 生成的摘要 |
| metadata | 对象 | 附加元数据 |

### 5.4 会话上下文模型

| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | 字符串 | 会话唯一标识 |
| project_id | 字符串 | 关联项目 |
| user_id | 字符串 | 用户标识 |
| created_at | 时间戳 | 创建时间 |
| last_activity | 时间戳 | 最后活动时间 |
| conversation_history | 数组 | 对话历史 |
| context_variables | 对象 | 上下文变量 |

**对话历史项结构:**

| 字段 | 类型 | 说明 |
|------|------|------|
| role | 枚举 | 角色(user/assistant/system) |
| content | 字符串 | 消息内容 |
| timestamp | 时间戳 | 时间戳 |
| metadata | 对象 | 附加信息(如工具调用记录) |

## 六、技术选型建议

### 6.1 核心技术栈

| 组件 | 技术选项 | 选型理由 |
|------|---------|---------|
| 向量数据库 | Milvus / Qdrant / Weaviate | 高性能向量检索,支持大规模数据 |
| 图数据库 | Neo4j / ArangoDB | 成熟的图查询能力,丰富的算法库 |
| 文档存储 | 文件系统 + Git | Markdown 文件易于版本管理和协作 |
| 元数据存储 | PostgreSQL / SQLite | 结构化数据,支持复杂查询 |
| LLM 服务 | OpenAI API / 本地 LLM (Ollama) | 灵活的集成方式,支持多种模型 |
| Embedding 服务 | OpenAI Embeddings / Sentence Transformers | 代码语义理解效果好 |
| Web 框架 | FastAPI / Flask | Python 生态丰富,快速开发 |
| 前端框架 | React / Vue.js | 现代化 UI,组件化开发 |
| 缓存服务 | Redis | 高性能,支持多种数据结构 |

### 6.2 代码分析工具

| 功能 | 工具选项 | 用途 |
|------|---------|------|
| 抽象语法树解析 | Tree-sitter | 多语言支持,高性能 |
| 通用文本分析 | 正则表达式 + 启发式规则 | 轻量级,语言无关 |
| 依赖提取 | 语言特定工具(pip-tools, npm, go mod) | 准确的依赖信息 |

### 6.3 部署架构建议

**本地 CLI 部署:**
- 单机运行,轻量级依赖
- 使用 SQLite 存储元数据
- 可选使用本地 LLM 模型
- 向量索引存储在本地文件

**Web 服务部署:**
- 前后端分离架构
- 后端 API 服务支持水平扩展
- 向量数据库和图数据库独立部署
- 使用消息队列处理异步分析任务
- 容器化部署(Docker/Kubernetes)

## 七、关键流程说明

### 7.1 增量更新流程

当项目代码发生变化时,系统支持增量更新而非全量重新分析:

**变更检测:**
- 通过 Git 提交历史识别变更文件
- 计算文件内容哈希值比对
- 识别新增、修改、删除的文件

**影响分析:**
- 查找依赖变更文件的其他文件
- 识别需要重新分析调用链的范围
- 确定需要更新的文档页面

**增量处理:**
- 仅重新分析受影响的文件
- 更新相关的依赖图和调用图
- 重新生成变更部分的向量索引
- 更新相关的文档章节

### 7.2 大型项目处理策略

对于大型项目(数万文件,数百万行代码),需要特殊处理:

**分批处理:**
- 按模块或目录分批扫描和分析
- 设置单批次文件数量上限
- 显示批次进度

**优先级策略:**
- 优先分析核心模块(如 src/, lib/)
- 延后处理测试代码和文档
- 根据文件修改时间确定优先级

**资源控制:**
- 限制并发分析任务数
- 控制 LLM 调用频率(避免超出限额)
- 分段提交向量索引

**结果缓存:**
- 缓存 LLM 生成的描述和摘要
- 缓存向量化结果
- 缓存图查询的常见模式结果

### 7.3 多轮对话上下文管理

Agent 需要维护对话上下文以支持连续查询:

**上下文内容:**
- 对话历史(最近 N 轮)
- 用户关注的代码文件和函数
- 中间查询结果
- 用户的意图和偏好

**上下文更新:**
- 每轮对话后更新历史
- 提取关键实体(文件名、函数名)加入上下文
- 自动清理过期或不相关的上下文

**上下文使用:**
- 指代消解(如"这个函数"指代上文提到的函数)
- 关联查询(基于上下文扩展查询范围)
- 个性化响应(根据用户偏好调整结果排序)

## 八、质量保障

### 8.1 准确性保障

**多源验证:**
- 结合静态分析和 LLM 理解
- 关键信息通过多种方法交叉验证
- 对不确定的结果标注置信度

**人工审核机制:**
- 生成的文档支持人工编辑
- 保留编辑历史和版本
- 人工修正可作为反馈优化模型

### 8.2 性能优化

**分析阶段:**
- 使用多线程并行扫描文件
- 缓存中间结果避免重复计算
- 跳过不必要的深度分析(如配置文件的数据流分析)

**检索阶段:**
- 向量索引优化(如使用 HNSW 算法)
- 查询结果缓存
- 预计算常见查询模式

**LLM 调用优化:**
- 批量处理相似请求
- 使用较小模型处理简单任务
- 设置合理的超时和重试策略

### 8.3 可扩展性设计

**插件机制:**
- 支持自定义分析器插件
- 支持自定义工具插件
- 支持自定义文档模板

**配置化:**
- 分析规则可配置
- 文档生成模板可定制
- LLM prompt 可调整

## 九、安全与隐私

### 9.1 数据安全

- 本地部署模式下,代码不离开用户环境
- Web 服务模式下,提供私有化部署选项
- 支持使用本地 LLM 模型,避免代码发送到第三方服务

### 9.2 访问控制

- Web 服务支持用户认证和授权
- 项目级别的访问权限控制
- API 密钥管理

### 9.3 敏感信息处理

- 分析过程中自动检测敏感信息(密钥、密码等)
- 在文档和向量索引中脱敏处理
- 提供敏感信息扫描报告

## 十、未来扩展方向

### 10.1 协作功能

- 支持团队成员协作编辑文档
- 文档评论和讨论功能
- 知识积累和分享

### 10.2 智能推荐

- 基于代码变更推荐需要更新的文档
- 推荐相关代码阅读路径
- 识别潜在的架构问题并提供建议

### 10.3 多项目支持

- 跨项目的依赖分析
- 微服务架构的整体视图
- 项目间知识迁移和复用

### 10.4 可视化增强

- 交互式架构图
- 动态调用链可视化
- 数据流动画演示

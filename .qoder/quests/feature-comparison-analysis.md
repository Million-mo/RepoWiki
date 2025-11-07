# DeepWiki vs RepoWiki 功能对标与增强设计

## 设计目标

对标 DeepWiki 的核心优势，重点提升 RepoWiki 在智能文档生成方面的能力，通过 Mermaid 可视化图表和 Qwen 模型支持，实现文档质量和生成效果的显著提升，使生成的 Wiki 文档在可读性、直观性和专业度上接近或达到 DeepWiki 水平。

## 功能对标矩阵

### 现状分析

| 功能类别 | DeepWiki | RepoWiki 现状 | 差距评估 | 优先级 |
|---------|----------|--------------|---------|--------|
| 智能文档生成 | 结构化 Wiki + Mermaid 图表 | Markdown 文档（无图表） | 高 - 缺少核心可视化能力 | P0 |
| 架构图生成 | 自动生成 Mermaid 架构图、数据流图 | 无 | 高 - 核心竞争力缺失 | P0 |
| 多模型支持 | 多家 LLM 厂商 | 仅 OpenAI（已有 Qwen 配置） | 中等 - 需完善 Qwen 集成 | P0 |
| AI 驱动问答 | RAG 增强智能问答 | 基础语义搜索 + 简单问答 | 低 - 功能已有基础 | 暂缓 |
| 深度研究功能 | 多轮 AI 研究分析 | 无 | 低 - 非核心需求 | 暂缓 |
| Web 前端 | React/Vue 完整 UI | 无（仅 API） | 低 - 非当前重点 | 暂缓 |
| 私有仓库支持 | Token 认证访问 | 本地文件系统分析 | 低 - 非核心需求 | 暂缓 |
| 国际化支持 | 10+ 种语言 | 无 | 低 - 非核心需求 | 暂缓 |
| 交互式 Wiki | 代码导航、交叉引用 | 静态 Markdown | 低 - 非核心需求 | 暂缓 |

### 优势保持

RepoWiki 已有的差异化优势：
- 深度代码分析能力（依赖、调用链、数据流）
- 灵活的存储架构（向量、图、元数据多层存储）
- 成熟的 CLI 和 API 接口
- 语言无关的分析框架

## 核心实施规划

聚焦两大核心能力提升，确保生成的 Wiki 文档质量对标 DeepWiki：

### 阶段一：Mermaid 可视化图表生成（核心优先级 P0）

**目标**：自动生成高质量的 Mermaid 可视化图表，使文档直观易懂，达到 DeepWiki 的可视化水平

**核心能力设计**

| 图表类型 | 输入数据源 | 生成策略 | 应用场景 |
|---------|----------|---------|---------|
| 项目架构图 | 目录结构 + 模块分析 | 展示模块分层和关系 | 项目概览 |
| 依赖关系图 | 依赖分析结果 | 文件间依赖可视化 | 依赖文档 |
| 调用链图 | 调用链分析结果 | 函数调用流程 | 代码理解 |
| 数据流图 | 数据流分析结果 | 数据传递路径 | 业务逻辑 |
| 类图 | 类定义和继承关系 | UML 类结构 | 数据模型文档 |

**功能设计**

新增 `DiagramGenerator` 服务组件，职责包括：
- 解析分析结果并转换为 Mermaid 语法
- 支持多种图表类型的自动生成
- 提供图表定制配置（布局、样式、深度）
- 智能简化复杂图表（节点过多时自动聚合）

**集成点**
- 在 `DocGenerator` 中调用图表生成服务
- 图表嵌入到对应的 Markdown 文档中
- CLI 支持独立的图表生成命令
- API 提供图表生成端点

### 阶段二：Qwen 模型集成与优化（核心优先级 P0）

**目标**：完善 Qwen 系列模型支持，作为 OpenAI 的国产化替代方案

**现状分析**

项目已有 Qwen 配置基础（config.py 和 .env.example），但 llm_service.py 仍然硬编码使用 OpenAI API，需要重构为支持多 Provider 的架构。

**架构重构设计**

统一 LLM 接口抽象层：

| 组件 | 职责 | 接口方法 |
|------|---------|---------|
| BaseLLMProvider | 抽象基类，定义标准接口 | generate(), get_embedding(), batch_generate() |
| OpenAIProvider | OpenAI API 封装 | 兼容 OpenAI 格式的模型（GPT 系列） |
| QwenProvider | 通义千问 API 封装 | 支持 Qwen 系列模型（qwen-max、qwen-plus、qwen-turbo）|
| LLMProviderFactory | Provider 工厂类 | 根据配置创建对应的 Provider 实例 |

**Qwen API 适配要点**

通义千问 API 兼容 OpenAI 格式，但有以下差异需要处理：

| 差异项 | OpenAI | Qwen | 适配方案 |
|-------|--------|------|----------|
| API Base | api.openai.com | dashscope.aliyuncs.com | 配置化切换 |
| 认证方式 | Bearer Token | API-Key header | 统一封装 |
| 模型名称 | gpt-4-turbo | qwen-max/qwen-plus | 配置映射 |
| Embedding 模型 | text-embedding-3-small | text-embedding-v2 | 独立配置 |
| 错误响应格式 | 标准格式 | 可能有差异 | 统一错误处理 |

**配置增强**

现有配置已包含 Qwen 参数，需要添加：
- LLM Provider 选择逻辑（llm_provider 参数）
- Provider 切换机制（运行时可切换）
- 失败重试和降级策略

**LLMService 重构要点**

保持现有接口不变，内部实现调整：
- 根据 settings.llm_provider 动态选择 Provider
- OpenAI 和 Qwen 共享相同的接口方法
- 统一的异常处理和日志记录
- 向后兼容现有调用代码

### 阶段三：文档生成质量提升

**目标**：将 Mermaid 图表集成到文档生成流程，优化 LLM 提示词，提升文档专业度

**文档生成增强策略**

| 文档类型 | 增强内容 | Mermaid 图表类型 | LLM 优化点 |
|---------|---------|----------------|------------|
| 项目首页 | 添加项目架构总览图 | flowchart TB | 项目概述描述优化 |
| 架构文档 | 添加分层架构图 | graph TD | 架构风格和模块职责说明 |
| 依赖文档 | 添加依赖关系图 | graph LR | 依赖影响分析 |
| 模块文档 | 添加模块内部结构图 | classDiagram | 模块功能详细说明 |
| 调用链文档 | 添加函数调用流程图 | sequenceDiagram | 调用逻辑解释 |

**API 端点扩展（可选）**

为支持图表查询，可添加以下端点：

| 端点路径 | 方法 | 功能说明 | 返回内容 |
|---------|------|---------|---------|
| `/api/v1/diagrams/generate` | POST | 根据项目数据生成指定类型图表 | Mermaid 代码 |
| `/api/v1/projects/{id}/architecture-diagram` | GET | 获取项目架构图 | Mermaid 代码 |
| `/api/v1/projects/{id}/dependency-diagram` | GET | 获取依赖关系图 | Mermaid 代码 |

## 详细技术实现方案

### 一、Mermaid 图表生成模块

#### 模块结构设计

新增 `src/repowiki/diagrams/` 模块：

| 文件 | 职责 | 核心方法 |
|------|------|---------|
| diagram_generator.py | 图表生成器基类 | generate_diagram() |
| mermaid_builder.py | Mermaid 语法构建 | build_flowchart(), build_class_diagram() |
| architecture_diagram.py | 架构图生成器 | 分析项目结构生成架构图 |
| dependency_diagram.py | 依赖图生成器 | 基于依赖分析生成依赖图 |
| call_chain_diagram.py | 调用链图生成器 | 基于调用链分析生成序列图 |
| diagram_utils.py | 工具函数 | 节点简化、布局优化等 |

#### 图表生成策略

**架构图生成算法**

输入：项目目录结构 + 模块分析结果

生成步骤：
1. 识别顶层目录作为主要模块
2. 分析模块间的依赖关系
3. 确定架构分层（如：接口层、服务层、数据层）
4. 生成 Mermaid flowchart 代码
5. 添加样式和注释

复杂度控制：
- 当模块数 > 15 时，只展示主要模块
- 合并同类子模块（如多个工具模块合并为工具层）
- 提供展开/折叠机制（通过注释标记）

**依赖关系图生成算法**

输入：文件依赖分析结果（DependencyAnalyzer 输出）

生成步骤：
1. 构建依赖图数据结构
2. 按模块聚合文件级依赖
3. 过滤低权重依赖（导入次数 < 阈值）
4. 检测循环依赖并高亮标记
5. 生成 Mermaid graph 代码

布局优化：
- 使用 LR（左右）或 TB（上下）布局
- 核心模块居中，外围模块环绕
- 依赖线条粗细表示依赖强度

**调用链图生成算法**

输入：函数调用链分析结果

生成步骤：
1. 选择入口函数（通常是 main、handler 等）
2. 递归追踪调用关系（限制深度 ≤ 5）
3. 提取关键调用路径
4. 生成 Mermaid sequenceDiagram 代码
5. 添加条件分支和循环标注

**类图生成算法**

输入：类定义和继承关系

生成步骤：
1. 提取类名、属性、方法
2. 识别继承和组合关系
3. 生成 Mermaid classDiagram 代码
4. 按模块分组展示

#### Mermaid 语法生成示例

**架构图示例输出**

```
graph TB
    subgraph "接口层"
        CLI[CLI 命令行]
        API[Web API]
    end
    
    subgraph "服务层"
        DOC[文档生成服务]
        LLM[LLM 服务]
        DIAG[图表生成服务]
    end
    
    subgraph "分析层"
        SCAN[仓库扫描]
        DEP[依赖分析]
        CALL[调用链分析]
    end
    
    subgraph "存储层"
        VEC[向量存储]
        GRAPH[图存储]
        META[元数据存储]
    end
    
    CLI --> DOC
    API --> DOC
    DOC --> LLM
    DOC --> DIAG
    DOC --> SCAN
    SCAN --> DEP
    SCAN --> CALL
    DEP --> GRAPH
    CALL --> GRAPH
    LLM --> VEC
```

### 二、Qwen 模型集成实现

#### Provider 抽象接口设计

**BaseLLMProvider 接口定义**

核心方法：

| 方法名 | 参数 | 返回值 | 用途 |
|-------|------|--------|------|
| generate | prompt, system_message, temperature, max_tokens | str | 文本生成 |
| get_embedding | text | List[float] | 向量化 |
| batch_generate | prompts, temperature, max_tokens | List[str] | 批量生成 |
| is_available | 无 | bool | 健康检查 |

异常处理：
- 定义统一的 LLMProviderError 异常类
- API 限流异常、认证失败异常、超时异常
- 自动重试机制（指数退避）

#### QwenProvider 实现要点

**API 调用适配**

通义千问兼容 OpenAI SDK，但需要注意：

1. 初始化配置差异
   - API Key 通过环境变量或参数传入
   - base_url 指向阿里云 DashScope

2. 模型名称映射
   - qwen-max：最强模型，对标 GPT-4
   - qwen-plus：高性能模型
   - qwen-turbo：快速响应模型

3. 参数兼容性
   - temperature：0.0-2.0（与 OpenAI 一致）
   - max_tokens：最大输出长度
   - top_p：核采样参数

4. Embedding 模型
   - text-embedding-v2：1536 维向量
   - 需要单独的 API 调用

**错误处理特殊逻辑**

| 错误类型 | 识别方式 | 处理策略 |
|---------|---------|---------|
| API 限流 | 响应码 429 | 指数退避重试（最多 3 次） |
| 认证失败 | 响应码 401/403 | 抛出异常，提示检查 API Key |
| 模型不存在 | 错误信息包含 model not found | 降级到默认模型 |
| 超时 | 请求超时 | 重试 1 次，失败则抛出异常 |
| 内容过滤 | 响应包含敏感词提示 | 记录日志，返回提示信息 |

#### LLMService 重构实现

**工厂模式创建 Provider**

根据配置选择 Provider：
- 读取 settings.llm_provider 配置
- 通过 LLMProviderFactory 创建对应实例
- 缓存 Provider 实例避免重复创建

**向后兼容保证**

现有调用代码无需修改：
- LLMService 保持现有接口不变
- 内部通过 Provider 代理实现
- 默认使用 OpenAI（保持原有行为）

**配置切换机制**

支持运行时切换 Provider：
- 提供 `switch_provider(provider_name)` 方法
- 支持环境变量动态切换
- CLI 参数指定使用的模型

### 三、文档生成流程改造

#### DocGenerator 集成图表生成

**改造要点**

| 文档生成方法 | 原有逻辑 | 增强逻辑 |
|------------|---------|---------|

| generate_index | 生成项目首页 | 添加项目架构总览图 |
| generate_architecture | 生成架构文档 | 添加分层架构图和模块关系图 |
| generate_dependencies | 生成依赖文档 | 添加依赖关系可视化图 |
| generate_module_docs | 生成模块文档 | 添加模块内部结构图（类图） |

**图表嵌入格式**

Markdown 中嵌入 Mermaid 图表：

```markdown
## 项目架构

以下是项目的整体架构设计：

```mermaid
graph TB
    ...
```
```

#### LLM 提示词优化

**架构说明生成提示词增强**

原有提示词：简单描述项目信息

优化后提示词：
- 提供更详细的上下文（目录结构、模块职责）
- 要求结构化输出（系统概述、架构风格、核心模块、技术栈）
- 添加示例引导（参考优秀项目的架构说明风格）
- 明确输出格式要求（段落分明、要点清晰）

**代码摘要生成提示词优化**

增加上下文信息：
- 文件所属模块
- 依赖的其他模块
- 在整个项目中的角色

要求输出格式：
- 一句话功能概述
- 核心类/函数说明
- 关键依赖说明

## 技术实现细节

### 依赖库新增

pyproject.toml 新增：

```toml
[tool.poetry.dependencies]
dashscope = "^1.14.0"  # 通义千问 SDK
openai = "^1.0.0"      # OpenAI SDK（已有）
```

说明：
- Mermaid 图表生成：无需额外依赖（生成纯文本）
- Qwen 支持：使用 DashScope SDK 或直接 HTTP 调用

### 模块结构调整

```
src/repowiki/
├── diagrams/              # 图表生成（新增）
│   ├── __init__.py
│   ├── base_generator.py      # 图表生成器基类
│   ├── mermaid_builder.py     # Mermaid 语法构建器
│   ├── architecture_diagram.py # 架构图生成
│   ├── dependency_diagram.py   # 依赖图生成
│   ├── call_chain_diagram.py   # 调用链图生成
│   └── diagram_utils.py       # 工具函数
├── llm/                   # LLM 抽象层（重构）
│   ├── __init__.py
│   ├── base_provider.py       # 抽象基类
│   ├── openai_provider.py     # OpenAI 实现
│   ├── qwen_provider.py       # Qwen 实现
│   └── provider_factory.py    # Provider 工厂
└── services/              # 服务层（调整）
    ├── llm_service.py         # 重构为使用 Provider
    └── doc_generator.py       # 集成图表生成
```

### 配置模型扩展

在 core/config.py 中保持现有配置不变，增加：

```python
# Diagram Configuration
diagram_max_nodes: int = 20  # 图表最大节点数
diagram_layout: str = "TB"   # 默认布局方向
diagram_theme: str = "default"  # Mermaid 主题
```

### CLI 命令增强

在 cli/main.py 中添加选项：

```
--llm-provider  选择 LLM Provider (openai/qwen)
--enable-diagrams  启用图表生成（默认启用）
--diagram-layout  指定图表布局 (TB/LR)
```

## 实施优先级与里程碑

### 开发里程碑

**第 1 周：Mermaid 基础能力**
- 实现 MermaidBuilder 核心类
- 实现架构图和依赖图生成
- 单元测试覆盖

**第 2 周：Qwen 集成**
- 实现 BaseLLMProvider 抽象层
- 实现 QwenProvider
- 重构 LLMService
- 配置和测试

**第 3 周：文档生成增强**
- DocGenerator 集成图表生成
- 优化 LLM 提示词
- 生成样例文档验证效果

**第 4 周：测试与优化**
- 端到端测试
- 性能优化
- 文档和示例完善

### 验收标准

**Mermaid 图表生成**
- 能够生成至少 3 种类型的图表（架构图、依赖图、类图）
- 图表节点数控制在合理范围（< 20 个）
- 生成的 Mermaid 代码语法正确，可在 Mermaid Live 中渲染
- 图表自动嵌入到对应的文档中

**Qwen 模型支持**
- 支持通过配置切换 OpenAI 和 Qwen
- Qwen API 调用成功率 > 95%
- 生成质量与 OpenAI 相当（主观评估）
- 错误处理完善，失败有明确提示

**文档质量提升**
- 生成的文档包含可视化图表
- 文档结构清晰，章节完整
- LLM 生成的说明文字专业、准确
- 文档可读性显著提升（对比旧版本）

## 风险评估与应对

### 技术风险

| 风险项 | 影响程度 | 应对策略 |
|-------|---------|---------|
| Qwen API 兼容性问题 | 中 | 参考官方文档，充分测试各种场景 |
| 图表生成复杂度控制 | 中 | 实现节点简化算法，设置阈值 |
| Mermaid 语法错误 | 低 | 模板化生成，单元测试覆盖 |
| LLM 生成质量不稳定 | 中 | 优化提示词，增加示例引导 |
| 大项目图表过大 | 中 | 分层展示，支持模块级别图表 |

### 质量风险

| 风险项 | 影响程度 | 应对策略 |
|-------|---------|---------|
| 图表可读性不佳 | 中 | 多次迭代优化布局和样式 |
| Qwen 生成质量差异 | 中 | 对比测试，调整提示词 |
| 文档生成时间过长 | 低 | 异步生成，显示进度 |
| 兼容性问题 | 低 | 充分测试，保持向后兼容 |

## 成功度量指标

### 功能完整性

- Mermaid 图表类型：至少支持 3 种（架构图、依赖图、类图）
- LLM Provider：支持 OpenAI + Qwen
- 文档完整性：所有核心文档包含图表

### 质量指标

- 图表生成成功率 > 95%
- Qwen API 调用成功率 > 95%
- 文档生成时间 < 5 分钟（中型项目）
- Mermaid 语法错误率 < 1%

### 对标 DeepWiki 指标

- 文档可读性：接近 DeepWiki 水平（主观评估）
- 图表覆盖率：核心文档都有配图
- 架构清晰度：能够清晰展示项目结构
- 专业度：LLM 生成的说明准确、专业

## 时间估算

**总工期：4 周**

- 第 1 周：Mermaid 图表生成（5 天）
- 第 2 周：Qwen 集成与重构（5 天）
- 第 3 周：文档生成增强（5 天）
- 第 4 周：测试与优化（5 天）

## 下一步行动

### 立即启动

1. 创建 `src/repowiki/diagrams/` 模块
2. 实现 MermaidBuilder 基础类
3. 创建 `src/repowiki/llm/` 模块
4. 实现 BaseLLMProvider 抽象接口

### 前置准备

1. 获取通义千问 API Key（访问阿里云 DashScope）
2. 准备测试项目（小、中、大不同规模）
3. 安装 Mermaid Live Editor 用于图表验证
4. 准备 DeepWiki 生成的文档作为参考标准

### 开发顺序

**第一步：实现基础图表生成**
- 先实现简单的架构图生成
- 验证 Mermaid 语法正确性
- 测试嵌入到 Markdown 文档

**第二步：实现 Qwen 集成**
- 实现 QwenProvider
- 重构 LLMService
- 测试 API 调用

**第三步：集成到文档生成**
- DocGenerator 调用图表生成
- 优化 LLM 提示词
- 生成完整文档验证

**第四步：优化与测试**
- 对比 DeepWiki 效果
- 调整图表布局和样式
- 性能测试和优化

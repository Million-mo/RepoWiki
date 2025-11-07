# RepoWiki - 智能代码仓库分析与文档生成系统

> 基于 Agentic RAG 的代码仓库分析和智能文档生成工具

## 功能特性

- 🔍 **语言无关的代码分析** - 支持 Python、JavaScript、Java、Go 等多种语言
- 📊 **深度静态分析** - 分析文件依赖、调用链、数据流
- 📝 **智能文档生成** - 自动生成 Markdown 格式的 Wiki 文档
- 🤖 **Agentic RAG 检索** - 基于向量搜索的智能代码查询
- 💻 **多端部署** - 支持 CLI 命令行和 Web API 两种方式

## 快速开始

### 安装

```bash
# 克隆项目
git clone <repository-url>
cd RepoWiki

# 安装依赖 (使用 poetry)
poetry install

# 或使用 pip
pip install -e .
```

### 配置

复制环境变量模板并配置:

```bash
cp .env.example .env
```

编辑 `.env` 文件,配置 OpenAI API Key (可选):

```bash
OPENAI_API_KEY=your_api_key_here
```

### 使用 CLI

#### 生成项目文档

```bash
# 分析项目并生成 Wiki 文档
repowiki generate /path/to/your/project

# 指定输出目录
repowiki generate /path/to/your/project --output ./docs

# 排除特定目录
repowiki generate /path/to/your/project --exclude node_modules --exclude dist
```

#### 智能查询

```bash
# 直接查询
repowiki query /path/to/your/project --query "找到用户认证相关的代码"

# 进入交互模式
repowiki query /path/to/your/project --interactive
```

### 使用 Web API

启动 API 服务器:

```bash
uvicorn repowiki.api.server:app --reload
```

访问 API 文档: http://localhost:8000/docs

#### API 示例

**分析项目:**

```bash
curl -X POST "http://localhost:8000/api/v1/projects/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "project_path": "/path/to/project",
    "options": {"output_dir": "./wiki"}
  }'
```

**查询任务状态:**

```bash
curl "http://localhost:8000/api/v1/projects/analyze/{task_id}"
```

**智能查询:**

```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "project_xxx",
    "query": "如何处理用户登录?"
  }'
```

## 系统架构

```
RepoWiki/
├── src/repowiki/
│   ├── analyzers/          # 代码分析器
│   │   ├── repo_scanner.py     # 仓库扫描
│   │   ├── dependency_analyzer.py  # 依赖分析
│   │   ├── call_chain_analyzer.py  # 调用链分析
│   │   └── data_flow_analyzer.py   # 数据流分析
│   ├── storage/            # 存储层
│   │   ├── vector_store.py    # 向量存储
│   │   ├── graph_store.py     # 图数据库
│   │   └── metadata_store.py  # 元数据存储
│   ├── services/           # 服务层
│   │   ├── llm_service.py     # LLM 服务
│   │   └── doc_generator.py   # 文档生成
│   ├── api/                # Web API
│   │   └── server.py
│   ├── cli/                # 命令行接口
│   │   └── main.py
│   └── core/               # 核心模块
│       ├── models.py          # 数据模型
│       └── config.py          # 配置管理
└── pyproject.toml
```

## 核心功能

### 1. 代码扫描与分析

- 递归扫描项目目录
- 识别文件类型和编程语言
- 提取文件元数据(大小、行数、修改时间等)
- 遵循 .gitignore 规则

### 2. 依赖关系分析

- 解析 import/require 语句
- 构建文件依赖图
- 区分内部依赖和外部依赖
- 检测循环依赖

### 3. 调用链分析

- 识别函数和类定义
- 分析函数调用关系
- 构建调用图
- 支持多种编程语言

### 4. 智能文档生成

- 自动生成项目概览
- 架构设计文档
- 模块说明文档
- 依赖关系可视化

### 5. 向量检索

- 代码块向量化索引
- 语义相似度搜索
- 支持 ChromaDB 或简单文件存储

## 技术栈

- **语言**: Python 3.10+
- **CLI 框架**: Click
- **Web 框架**: FastAPI
- **向量存储**: ChromaDB
- **图存储**: NetworkX
- **元数据存储**: SQLite
- **LLM**: OpenAI API

## 开发

### 运行测试

```bash
pytest tests/
```

### 代码格式化

```bash
black src/
ruff check src/
```

## 路线图

- [x] 基础代码扫描和分析
- [x] 文档自动生成
- [x] 向量检索和智能查询
- [x] CLI 和 Web API
- [ ] 完整的 Agent 编排器
- [ ] 支持更多编程语言
- [ ] Web 前端界面
- [ ] 增量更新支持
- [ ] 多项目关联分析

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request!

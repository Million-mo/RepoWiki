#!/bin/bash

# RepoWiki 快速启动脚本

echo "🚀 RepoWiki 快速启动"
echo "===================="

# 检查 Python 版本
echo "📌 检查 Python 版本..."
python --version

# 创建虚拟环境
echo "📦 创建虚拟环境..."
python -m venv venv

# 激活虚拟环境
echo "✅ 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖..."
pip install -q click fastapi uvicorn pydantic pydantic-settings httpx \
    networkx gitpython aiofiles jinja2 python-multipart pathspec openai tiktoken

# 可选:安装 ChromaDB
echo "🎨 安装 ChromaDB (可选)..."
pip install -q chromadb 2>/dev/null || echo "ChromaDB 安装跳过,将使用简单存储"

# 创建配置文件
echo "⚙️  创建配置文件..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "请编辑 .env 文件配置 OpenAI API Key"
fi

# 安装项目
echo "🔧 安装 RepoWiki..."
pip install -e .

echo ""
echo "✅ 安装完成!"
echo ""
echo "📖 快速使用:"
echo "  repowiki generate /path/to/project"
echo "  repowiki query /path/to/project --interactive"
echo "  uvicorn repowiki.api.server:app --reload"
echo ""
echo "📚 查看文档:"
echo "  cat README.md"
#!/bin/bash

# RepoWiki 快速启动脚本

echo "🚀 RepoWiki 快速启动"
echo "===================="

# 检查 Python 版本
echo "📌 检查 Python 版本..."
python --version

# 创建虚拟环境
echo "📦 创建虚拟环境..."
python -m venv venv

# 激活虚拟环境
echo "✅ 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖..."
pip install -q click fastapi uvicorn pydantic pydantic-settings httpx \
    networkx gitpython aiofiles jinja2 python-multipart pathspec openai tiktoken

# 可选:安装 ChromaDB
echo "🎨 安装 ChromaDB (可选)..."
pip install -q chromadb 2>/dev/null || echo "ChromaDB 安装跳过,将使用简单存储"

# 创建配置文件
echo "⚙️  创建配置文件..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "请编辑 .env 文件配置 OpenAI API Key"
fi

# 安装项目
echo "🔧 安装 RepoWiki..."
pip install -e .

echo ""
echo "✅ 安装完成!"
echo ""
echo "📖 快速使用:"
echo "  repowiki generate /path/to/project"
echo "  repowiki query /path/to/project --interactive"
echo "  uvicorn repowiki.api.server:app --reload"
echo ""
echo "📚 查看文档:"
echo "  cat README.md"

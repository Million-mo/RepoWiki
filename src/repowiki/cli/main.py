"""命令行接口 - generate 和 query 命令"""

import click
from pathlib import Path
from typing import Optional

from repowiki.analyzers.repo_scanner import RepoScanner
from repowiki.analyzers.dependency_analyzer import DependencyAnalyzer
from repowiki.analyzers.call_chain_analyzer import CallChainAnalyzer
from repowiki.services.doc_generator import DocGenerator
from repowiki.storage.metadata_store import get_metadata_store
from repowiki.storage.vector_store import get_vector_store
from repowiki.storage.graph_store import get_graph_store
from repowiki.services.llm_service import llm_service
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """RepoWiki - 智能代码仓库分析与文档生成系统"""
    pass


@cli.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--output', '-o', default='./wiki', help='文档输出目录')
@click.option('--exclude', '-e', multiple=True, help='排除的目录或文件模式')
@click.option('--no-llm', is_flag=True, help='不使用 LLM 生成描述')
def generate(project_path: str, output: str, exclude: tuple, no_llm: bool):
    """
    生成项目 Wiki 文档
    
    \b
    示例:
        repowiki generate /path/to/project
        repowiki generate /path/to/project --output ./docs
        repowiki generate /path/to/project --exclude node_modules --exclude dist
    """
    click.echo(f"🔍 开始分析项目: {project_path}")
    
    # 1. 扫描项目
    click.echo("📁 扫描项目文件...")
    scanner = RepoScanner(project_path, exclude_patterns=list(exclude))
    project_metadata = scanner.scan()
    
    click.echo(f"   发现 {project_metadata.total_files} 个文件, {project_metadata.total_lines} 行代码")
    
    # 2. 依赖分析
    click.echo("🔗 分析依赖关系...")
    dep_analyzer = DependencyAnalyzer(project_path)
    files = project_metadata.metadata.get('files', [])
    
    # 转换为 FileMetadata 对象
    from repowiki.core.models import FileMetadata
    file_objects = [FileMetadata(**f) for f in files]
    
    dependencies = dep_analyzer.analyze_project(file_objects)
    click.echo(f"   发现 {len(dependencies)} 个文件有依赖关系")
    
    # 3. 调用链分析
    click.echo("🔄 分析调用链...")
    call_analyzer = CallChainAnalyzer(project_path)
    call_results = call_analyzer.analyze_project(file_objects)
    click.echo(f"   发现 {len(call_results.get('functions', {}))} 个文件包含函数定义")
    
    # 4. 组织分析结果
    analysis_results = {
        'dependencies': dependencies,
        'functions': call_results.get('functions', {}),
        'classes': call_results.get('classes', {}),
        'calls': call_results.get('calls', []),
        'modules': _organize_modules(file_objects, call_results)
    }
    
    # 5. 生成文档
    click.echo(f"📝 生成 Wiki 文档到: {output}")
    doc_gen = DocGenerator(output)
    
    project_info = {
        'name': project_metadata.project_name,
        'path': project_metadata.project_path,
        'total_files': project_metadata.total_files,
        'total_lines': project_metadata.total_lines,
        'language_distribution': project_metadata.language_distribution,
        'last_analyzed': str(project_metadata.last_analyzed)
    }
    
    generated_docs = doc_gen.generate_all(project_info, analysis_results)
    click.echo(f"   生成了 {len(generated_docs)} 个文档文件")
    
    # 6. 保存元数据
    click.echo("💾 保存元数据...")
    metadata_store = get_metadata_store()
    metadata_store.save_project(project_metadata.dict())
    
    for file_obj in file_objects[:100]:  # 限制保存数量
        metadata_store.save_file(file_obj.dict())
    
    # 7. 创建向量索引
    if not no_llm:
        click.echo("🧮 创建代码块向量索引...")
        vector_store = get_vector_store()
        
        indexed_count = 0
        for file_path, functions in call_results.get('functions', {}).items():
            for func in functions[:5]:  # 每个文件最多5个函数
                code = f"def {func.function_name}({', '.join(func.parameters)})"
                embedding = llm_service.get_embedding(code)
                
                vector_store.add(
                    id=f"{file_path}::{func.function_name}",
                    vector=embedding,
                    metadata={
                        'file_path': file_path,
                        'function_name': func.function_name,
                        'start_line': func.start_line,
                        'end_line': func.end_line
                    }
                )
                indexed_count += 1
        
        click.echo(f"   索引了 {indexed_count} 个代码块")
    
    click.echo("\n✅ 分析完成!")
    click.echo(f"📖 查看文档: {output}/index.md")


@cli.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--interactive', '-i', is_flag=True, help='进入交互模式')
@click.option('--query', '-q', help='直接查询语句')
def query(project_path: str, interactive: bool, query: Optional[str]):
    """
    查询项目代码
    
    \b
    示例:
        repowiki query /path/to/project --query "找到用户认证相关的代码"
        repowiki query /path/to/project --interactive
    """
    click.echo(f"🔍 查询项目: {project_path}")
    
    # 加载元数据和向量存储
    vector_store = get_vector_store()
    
    if interactive:
        click.echo("进入交互模式 (输入 'exit' 退出)\n")
        
        while True:
            user_query = click.prompt("🤔 您的问题", type=str)
            
            if user_query.lower() in ['exit', 'quit', 'q']:
                click.echo("👋 再见!")
                break
            
            _process_query(user_query, vector_store)
    
    elif query:
        _process_query(query, vector_store)
    
    else:
        click.echo("请使用 --query 指定查询或 --interactive 进入交互模式")


def _process_query(query_text: str, vector_store):
    """处理查询"""
    click.echo(f"\n💭 正在思考: {query_text}")
    
    # 向量化查询
    query_embedding = llm_service.get_embedding(query_text)
    
    # 搜索相关代码
    results = vector_store.search(query_embedding, top_k=5)
    
    if not results:
        click.echo("❌ 未找到相关代码")
        return
    
    click.echo(f"\n📋 找到 {len(results)} 个相关结果:\n")
    
    for i, result in enumerate(results, 1):
        metadata = result.get('metadata', {})
        click.echo(f"{i}. 📄 {metadata.get('file_path', '未知文件')}")
        click.echo(f"   函数: {metadata.get('function_name', '未知')}")
        click.echo(f"   位置: 第 {metadata.get('start_line', '?')}-{metadata.get('end_line', '?')} 行")
        click.echo(f"   相似度: {1 - result.get('distance', 1):.2%}\n")
    
    # 生成回答
    context = [
        {
            'type': 'function',
            'file_path': r.get('metadata', {}).get('file_path', ''),
            'content': f"Function: {r.get('metadata', {}).get('function_name', '')}"
        }
        for r in results
    ]
    
    answer = llm_service.answer_query(query_text, context)
    click.echo(f"💡 理解:\n{answer}\n")


def _organize_modules(files, call_results):
    """组织模块信息"""
    from collections import defaultdict
    
    modules = defaultdict(lambda: {
        'path': '',
        'files': [],
        'functions': [],
        'classes': []
    })
    
    for file_obj in files:
        module_name = Path(file_obj.file_path).parts[0] if Path(file_obj.file_path).parts else 'root'
        modules[module_name]['files'].append(file_obj.file_path)
        modules[module_name]['path'] = module_name
    
    # 添加函数和类信息
    for file_path, funcs in call_results.get('functions', {}).items():
        module_name = Path(file_path).parts[0] if Path(file_path).parts else 'root'
        for func in funcs:
            modules[module_name]['functions'].append({
                'name': func.function_name,
                'file': file_path,
                'line': func.start_line
            })
    
    for file_path, classes in call_results.get('classes', {}).items():
        module_name = Path(file_path).parts[0] if Path(file_path).parts else 'root'
        for cls in classes:
            modules[module_name]['classes'].append({
                'name': cls.class_name,
                'file': file_path,
                'line': cls.start_line
            })
    
    return dict(modules)


if __name__ == '__main__':
    cli()
"""命令行接口 - generate 和 query 命令"""

import click
from pathlib import Path
from typing import Optional

from repowiki.analyzers.repo_scanner import RepoScanner
from repowiki.analyzers.dependency_analyzer import DependencyAnalyzer
from repowiki.analyzers.call_chain_analyzer import CallChainAnalyzer
from repowiki.services.doc_generator import DocGenerator
from repowiki.storage.metadata_store import get_metadata_store
from repowiki.storage.vector_store import get_vector_store
from repowiki.storage.graph_store import get_graph_store
from repowiki.services.llm_service import llm_service
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """RepoWiki - 智能代码仓库分析与文档生成系统"""
    pass


@cli.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--output', '-o', default='./wiki', help='文档输出目录')
@click.option('--exclude', '-e', multiple=True, help='排除的目录或文件模式')
@click.option('--no-llm', is_flag=True, help='不使用 LLM 生成描述')
def generate(project_path: str, output: str, exclude: tuple, no_llm: bool):
    """
    生成项目 Wiki 文档
    
    \b
    示例:
        repowiki generate /path/to/project
        repowiki generate /path/to/project --output ./docs
        repowiki generate /path/to/project --exclude node_modules --exclude dist
    """
    click.echo(f"🔍 开始分析项目: {project_path}")
    
    # 1. 扫描项目
    click.echo("📁 扫描项目文件...")
    scanner = RepoScanner(project_path, exclude_patterns=list(exclude))
    project_metadata = scanner.scan()
    
    click.echo(f"   发现 {project_metadata.total_files} 个文件, {project_metadata.total_lines} 行代码")
    
    # 2. 依赖分析
    click.echo("🔗 分析依赖关系...")
    dep_analyzer = DependencyAnalyzer(project_path)
    files = project_metadata.metadata.get('files', [])
    
    # 转换为 FileMetadata 对象
    from repowiki.core.models import FileMetadata
    file_objects = [FileMetadata(**f) for f in files]
    
    dependencies = dep_analyzer.analyze_project(file_objects)
    click.echo(f"   发现 {len(dependencies)} 个文件有依赖关系")
    
    # 3. 调用链分析
    click.echo("🔄 分析调用链...")
    call_analyzer = CallChainAnalyzer(project_path)
    call_results = call_analyzer.analyze_project(file_objects)
    click.echo(f"   发现 {len(call_results.get('functions', {}))} 个文件包含函数定义")
    
    # 4. 组织分析结果
    analysis_results = {
        'dependencies': dependencies,
        'functions': call_results.get('functions', {}),
        'classes': call_results.get('classes', {}),
        'calls': call_results.get('calls', []),
        'modules': _organize_modules(file_objects, call_results)
    }
    
    # 5. 生成文档
    click.echo(f"📝 生成 Wiki 文档到: {output}")
    doc_gen = DocGenerator(output)
    
    project_info = {
        'name': project_metadata.project_name,
        'path': project_metadata.project_path,
        'total_files': project_metadata.total_files,
        'total_lines': project_metadata.total_lines,
        'language_distribution': project_metadata.language_distribution,
        'last_analyzed': str(project_metadata.last_analyzed)
    }
    
    generated_docs = doc_gen.generate_all(project_info, analysis_results)
    click.echo(f"   生成了 {len(generated_docs)} 个文档文件")
    
    # 6. 保存元数据
    click.echo("💾 保存元数据...")
    metadata_store = get_metadata_store()
    metadata_store.save_project(project_metadata.dict())
    
    for file_obj in file_objects[:100]:  # 限制保存数量
        metadata_store.save_file(file_obj.dict())
    
    # 7. 创建向量索引
    if not no_llm:
        click.echo("🧮 创建代码块向量索引...")
        vector_store = get_vector_store()
        
        indexed_count = 0
        for file_path, functions in call_results.get('functions', {}).items():
            for func in functions[:5]:  # 每个文件最多5个函数
                code = f"def {func.function_name}({', '.join(func.parameters)})"
                embedding = llm_service.get_embedding(code)
                
                vector_store.add(
                    id=f"{file_path}::{func.function_name}",
                    vector=embedding,
                    metadata={
                        'file_path': file_path,
                        'function_name': func.function_name,
                        'start_line': func.start_line,
                        'end_line': func.end_line
                    }
                )
                indexed_count += 1
        
        click.echo(f"   索引了 {indexed_count} 个代码块")
    
    click.echo("\n✅ 分析完成!")
    click.echo(f"📖 查看文档: {output}/index.md")


@cli.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--interactive', '-i', is_flag=True, help='进入交互模式')
@click.option('--query', '-q', help='直接查询语句')
def query(project_path: str, interactive: bool, query: Optional[str]):
    """
    查询项目代码
    
    \b
    示例:
        repowiki query /path/to/project --query "找到用户认证相关的代码"
        repowiki query /path/to/project --interactive
    """
    click.echo(f"🔍 查询项目: {project_path}")
    
    # 加载元数据和向量存储
    vector_store = get_vector_store()
    
    if interactive:
        click.echo("进入交互模式 (输入 'exit' 退出)\n")
        
        while True:
            user_query = click.prompt("🤔 您的问题", type=str)
            
            if user_query.lower() in ['exit', 'quit', 'q']:
                click.echo("👋 再见!")
                break
            
            _process_query(user_query, vector_store)
    
    elif query:
        _process_query(query, vector_store)
    
    else:
        click.echo("请使用 --query 指定查询或 --interactive 进入交互模式")


def _process_query(query_text: str, vector_store):
    """处理查询"""
    click.echo(f"\n💭 正在思考: {query_text}")
    
    # 向量化查询
    query_embedding = llm_service.get_embedding(query_text)
    
    # 搜索相关代码
    results = vector_store.search(query_embedding, top_k=5)
    
    if not results:
        click.echo("❌ 未找到相关代码")
        return
    
    click.echo(f"\n📋 找到 {len(results)} 个相关结果:\n")
    
    for i, result in enumerate(results, 1):
        metadata = result.get('metadata', {})
        click.echo(f"{i}. 📄 {metadata.get('file_path', '未知文件')}")
        click.echo(f"   函数: {metadata.get('function_name', '未知')}")
        click.echo(f"   位置: 第 {metadata.get('start_line', '?')}-{metadata.get('end_line', '?')} 行")
        click.echo(f"   相似度: {1 - result.get('distance', 1):.2%}\n")
    
    # 生成回答
    context = [
        {
            'type': 'function',
            'file_path': r.get('metadata', {}).get('file_path', ''),
            'content': f"Function: {r.get('metadata', {}).get('function_name', '')}"
        }
        for r in results
    ]
    
    answer = llm_service.answer_query(query_text, context)
    click.echo(f"💡 理解:\n{answer}\n")


def _organize_modules(files, call_results):
    """组织模块信息"""
    from collections import defaultdict
    
    modules = defaultdict(lambda: {
        'path': '',
        'files': [],
        'functions': [],
        'classes': []
    })
    
    for file_obj in files:
        module_name = Path(file_obj.file_path).parts[0] if Path(file_obj.file_path).parts else 'root'
        modules[module_name]['files'].append(file_obj.file_path)
        modules[module_name]['path'] = module_name
    
    # 添加函数和类信息
    for file_path, funcs in call_results.get('functions', {}).items():
        module_name = Path(file_path).parts[0] if Path(file_path).parts else 'root'
        for func in funcs:
            modules[module_name]['functions'].append({
                'name': func.function_name,
                'file': file_path,
                'line': func.start_line
            })
    
    for file_path, classes in call_results.get('classes', {}).items():
        module_name = Path(file_path).parts[0] if Path(file_path).parts else 'root'
        for cls in classes:
            modules[module_name]['classes'].append({
                'name': cls.class_name,
                'file': file_path,
                'line': cls.start_line
            })
    
    return dict(modules)


if __name__ == '__main__':
    cli()

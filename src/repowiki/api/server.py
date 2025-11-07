"""Web API 端点"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import uuid

from repowiki.analyzers.repo_scanner import RepoScanner
from repowiki.analyzers.dependency_analyzer import DependencyAnalyzer
from repowiki.services.doc_generator import DocGenerator
from repowiki.storage.vector_store import get_vector_store
from repowiki.services.llm_service import llm_service
from repowiki.core.models import QueryResponse, QueryResult


app = FastAPI(
    title="RepoWiki API",
    description="智能代码仓库分析与文档生成 API",
    version="0.1.0"
)


# 任务状态存储(生产环境应使用数据库)
tasks: Dict[str, Dict] = {}


class AnalyzeRequest(BaseModel):
    """分析请求"""
    project_path: str
    options: Optional[Dict[str, Any]] = {}


class QueryRequest(BaseModel):
    """查询请求"""
    project_id: str
    query: str
    session_id: Optional[str] = None
    options: Optional[Dict[str, Any]] = {}


@app.get("/")
async def root():
    """API 根路径"""
    return {
        "message": "RepoWiki API",
        "version": "0.1.0",
        "endpoints": {
            "analyze": "/api/v1/projects/analyze",
            "query": "/api/v1/query",
            "docs": "/docs"
        }
    }


@app.post("/api/v1/projects/analyze")
async def analyze_project(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    """
    分析项目并生成文档
    
    Args:
        request: 分析请求
        background_tasks: 后台任务
        
    Returns:
        任务ID和状态
    """
    task_id = str(uuid.uuid4())
    
    # 初始化任务状态
    tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "progress": 0,
        "message": "任务已创建",
        "result": None
    }
    
    # 添加后台任务
    background_tasks.add_task(
        _analyze_project_task,
        task_id,
        request.project_path,
        request.options
    )
    
    return {
        "task_id": task_id,
        "status": "pending",
        "message": "分析任务已启动"
    }


async def _analyze_project_task(task_id: str, project_path: str, options: Dict):
    """后台分析任务"""
    try:
        tasks[task_id]["status"] = "running"
        tasks[task_id]["message"] = "正在扫描项目..."
        
        # 扫描项目
        scanner = RepoScanner(project_path)
        project_metadata = scanner.scan()
        tasks[task_id]["progress"] = 30
        
        # 分析依赖
        tasks[task_id]["message"] = "正在分析依赖关系..."
        dep_analyzer = DependencyAnalyzer(project_path)
        
        from repowiki.core.models import FileMetadata
        files = project_metadata.metadata.get('files', [])
        file_objects = [FileMetadata(**f) for f in files]
        
        dependencies = dep_analyzer.analyze_project(file_objects)
        tasks[task_id]["progress"] = 60
        
        # 生成文档
        tasks[task_id]["message"] = "正在生成文档..."
        output_dir = options.get('output_dir', f'./wiki/{project_metadata.project_id}')
        doc_gen = DocGenerator(output_dir)
        
        project_info = {
            'name': project_metadata.project_name,
            'path': project_metadata.project_path,
            'total_files': project_metadata.total_files,
            'total_lines': project_metadata.total_lines,
            'language_distribution': project_metadata.language_distribution,
            'last_analyzed': str(project_metadata.last_analyzed)
        }
        
        analysis_results = {
            'dependencies': dependencies,
            'modules': {}
        }
        
        generated_docs = doc_gen.generate_all(project_info, analysis_results)
        tasks[task_id]["progress"] = 100
        
        # 完成
        tasks[task_id]["status"] = "completed"
        tasks[task_id]["message"] = "分析完成"
        tasks[task_id]["result"] = {
            "project_id": project_metadata.project_id,
            "docs_path": output_dir,
            "files_count": project_metadata.total_files,
            "docs_count": len(generated_docs)
        }
        
    except Exception as e:
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["message"] = f"分析失败: {str(e)}"


@app.get("/api/v1/projects/analyze/{task_id}")
async def get_task_status(task_id: str):
    """
    获取任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        任务状态信息
    """
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return tasks[task_id]


@app.post("/api/v1/query")
async def query_code(request: QueryRequest):
    """
    智能查询代码
    
    Args:
        request: 查询请求
        
    Returns:
        查询结果
    """
    try:
        # 向量化查询
        query_embedding = llm_service.get_embedding(request.query)
        
        # 搜索向量存储
        vector_store = get_vector_store()
        results = vector_store.search(
            query_embedding,
            top_k=request.options.get('top_k', 5)
        )
        
        # 格式化结果
        query_results = []
        context = []
        
        for result in results:
            metadata = result.get('metadata', {})
            
            query_result = QueryResult(
                type="code_block",
                content=f"Function: {metadata.get('function_name', '')}",
                file_path=metadata.get('file_path'),
                line_range={
                    'start': metadata.get('start_line'),
                    'end': metadata.get('end_line')
                },
                relevance_score=1 - result.get('distance', 1),
                summary=f"位于 {metadata.get('file_path', '未知')} 的函数"
            )
            query_results.append(query_result)
            
            context.append({
                'type': 'function',
                'file_path': metadata.get('file_path', ''),
                'content': f"Function: {metadata.get('function_name', '')}"
            })
        
        # 生成理解说明
        understanding = llm_service.answer_query(request.query, context)
        
        # 构建响应
        response = QueryResponse(
            session_id=request.session_id or str(uuid.uuid4()),
            query=request.query,
            understanding=understanding,
            results=query_results,
            related_docs=[]
        )
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
"""Web API 端点"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import uuid

from repowiki.analyzers.repo_scanner import RepoScanner
from repowiki.analyzers.dependency_analyzer import DependencyAnalyzer
from repowiki.services.doc_generator import DocGenerator
from repowiki.storage.vector_store import get_vector_store
from repowiki.services.llm_service import llm_service
from repowiki.core.models import QueryResponse, QueryResult


app = FastAPI(
    title="RepoWiki API",
    description="智能代码仓库分析与文档生成 API",
    version="0.1.0"
)


# 任务状态存储(生产环境应使用数据库)
tasks: Dict[str, Dict] = {}


class AnalyzeRequest(BaseModel):
    """分析请求"""
    project_path: str
    options: Optional[Dict[str, Any]] = {}


class QueryRequest(BaseModel):
    """查询请求"""
    project_id: str
    query: str
    session_id: Optional[str] = None
    options: Optional[Dict[str, Any]] = {}


@app.get("/")
async def root():
    """API 根路径"""
    return {
        "message": "RepoWiki API",
        "version": "0.1.0",
        "endpoints": {
            "analyze": "/api/v1/projects/analyze",
            "query": "/api/v1/query",
            "docs": "/docs"
        }
    }


@app.post("/api/v1/projects/analyze")
async def analyze_project(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    """
    分析项目并生成文档
    
    Args:
        request: 分析请求
        background_tasks: 后台任务
        
    Returns:
        任务ID和状态
    """
    task_id = str(uuid.uuid4())
    
    # 初始化任务状态
    tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "progress": 0,
        "message": "任务已创建",
        "result": None
    }
    
    # 添加后台任务
    background_tasks.add_task(
        _analyze_project_task,
        task_id,
        request.project_path,
        request.options
    )
    
    return {
        "task_id": task_id,
        "status": "pending",
        "message": "分析任务已启动"
    }


async def _analyze_project_task(task_id: str, project_path: str, options: Dict):
    """后台分析任务"""
    try:
        tasks[task_id]["status"] = "running"
        tasks[task_id]["message"] = "正在扫描项目..."
        
        # 扫描项目
        scanner = RepoScanner(project_path)
        project_metadata = scanner.scan()
        tasks[task_id]["progress"] = 30
        
        # 分析依赖
        tasks[task_id]["message"] = "正在分析依赖关系..."
        dep_analyzer = DependencyAnalyzer(project_path)
        
        from repowiki.core.models import FileMetadata
        files = project_metadata.metadata.get('files', [])
        file_objects = [FileMetadata(**f) for f in files]
        
        dependencies = dep_analyzer.analyze_project(file_objects)
        tasks[task_id]["progress"] = 60
        
        # 生成文档
        tasks[task_id]["message"] = "正在生成文档..."
        output_dir = options.get('output_dir', f'./wiki/{project_metadata.project_id}')
        doc_gen = DocGenerator(output_dir)
        
        project_info = {
            'name': project_metadata.project_name,
            'path': project_metadata.project_path,
            'total_files': project_metadata.total_files,
            'total_lines': project_metadata.total_lines,
            'language_distribution': project_metadata.language_distribution,
            'last_analyzed': str(project_metadata.last_analyzed)
        }
        
        analysis_results = {
            'dependencies': dependencies,
            'modules': {}
        }
        
        generated_docs = doc_gen.generate_all(project_info, analysis_results)
        tasks[task_id]["progress"] = 100
        
        # 完成
        tasks[task_id]["status"] = "completed"
        tasks[task_id]["message"] = "分析完成"
        tasks[task_id]["result"] = {
            "project_id": project_metadata.project_id,
            "docs_path": output_dir,
            "files_count": project_metadata.total_files,
            "docs_count": len(generated_docs)
        }
        
    except Exception as e:
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["message"] = f"分析失败: {str(e)}"


@app.get("/api/v1/projects/analyze/{task_id}")
async def get_task_status(task_id: str):
    """
    获取任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        任务状态信息
    """
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return tasks[task_id]


@app.post("/api/v1/query")
async def query_code(request: QueryRequest):
    """
    智能查询代码
    
    Args:
        request: 查询请求
        
    Returns:
        查询结果
    """
    try:
        # 向量化查询
        query_embedding = llm_service.get_embedding(request.query)
        
        # 搜索向量存储
        vector_store = get_vector_store()
        results = vector_store.search(
            query_embedding,
            top_k=request.options.get('top_k', 5)
        )
        
        # 格式化结果
        query_results = []
        context = []
        
        for result in results:
            metadata = result.get('metadata', {})
            
            query_result = QueryResult(
                type="code_block",
                content=f"Function: {metadata.get('function_name', '')}",
                file_path=metadata.get('file_path'),
                line_range={
                    'start': metadata.get('start_line'),
                    'end': metadata.get('end_line')
                },
                relevance_score=1 - result.get('distance', 1),
                summary=f"位于 {metadata.get('file_path', '未知')} 的函数"
            )
            query_results.append(query_result)
            
            context.append({
                'type': 'function',
                'file_path': metadata.get('file_path', ''),
                'content': f"Function: {metadata.get('function_name', '')}"
            })
        
        # 生成理解说明
        understanding = llm_service.answer_query(request.query, context)
        
        # 构建响应
        response = QueryResponse(
            session_id=request.session_id or str(uuid.uuid4()),
            query=request.query,
            understanding=understanding,
            results=query_results,
            related_docs=[]
        )
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

"""文档生成器 - 生成 Wiki Markdown 文档"""

from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

from repowiki.services.llm_service import llm_service
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class DocGenerator:
    """文档生成器类"""
    
    def __init__(self, output_dir: str = "./wiki"):
        """
        初始化文档生成器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"文档生成器初始化: {output_dir}")
    
    def generate_index(self, project_info: Dict[str, Any]) -> str:
        """
        生成首页文档
        
        Args:
            project_info: 项目信息
            
        Returns:
            文档路径
        """
        content = f"""# {project_info.get('name', '项目')} Wiki

> 自动生成于: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 项目概览

- **项目路径**: `{project_info.get('path', '')}`
- **文件总数**: {project_info.get('total_files', 0)}
- **代码行数**: {project_info.get('total_lines', 0)}
- **最后分析**: {project_info.get('last_analyzed', '')}

## 语言分布

"""
        
        for lang, lines in project_info.get('language_distribution', {}).items():
            percentage = (lines / project_info.get('total_lines', 1)) * 100
            content += f"- **{lang}**: {lines} 行 ({percentage:.1f}%)\n"
        
        content += """

## 文档导航

- [架构设计](architecture.md) - 系统架构和设计说明
- [模块说明](modules/) - 各模块的详细文档
- [依赖关系](dependencies.md) - 项目依赖分析
- [数据模型](data-models.md) - 数据结构和模型定义

## 快速开始

请参考各个模块的文档了解项目详情。
"""
        
        index_path = self.output_dir / "index.md"
        index_path.write_text(content, encoding='utf-8')
        logger.info(f"生成首页: {index_path}")
        
        return str(index_path)
    
    def generate_architecture(self, project_info: Dict[str, Any], analysis_results: Dict) -> str:
        """
        生成架构设计文档
        
        Args:
            project_info: 项目信息
            analysis_results: 分析结果
            
        Returns:
            文档路径
        """
        # 使用 LLM 生成架构说明
        arch_description = llm_service.explain_architecture({
            'name': project_info.get('name', ''),
            'total_files': project_info.get('total_files', 0),
            'total_lines': project_info.get('total_lines', 0),
            'language_distribution': project_info.get('language_distribution', {}),
            'modules': list(analysis_results.get('modules', {}).keys())
        })
        
        content = f"""# 架构设计

## 系统概述

{arch_description}

## 模块结构

"""
        
        # 添加模块列表
        for module_name in analysis_results.get('modules', {}).keys():
            content += f"- [{module_name}](modules/{module_name}.md)\n"
        
        content += """

## 依赖关系图

项目的模块依赖关系详见 [依赖关系文档](dependencies.md)。

## 技术栈

"""
        
        for lang in project_info.get('language_distribution', {}).keys():
            content += f"- {lang}\n"
        
        arch_path = self.output_dir / "architecture.md"
        arch_path.write_text(content, encoding='utf-8')
        logger.info(f"生成架构文档: {arch_path}")
        
        return str(arch_path)
    
    def generate_dependencies(self, dependencies: Dict[str, List]) -> str:
        """
        生成依赖关系文档
        
        Args:
            dependencies: 依赖关系数据
            
        Returns:
            文档路径
        """
        content = """# 依赖关系

## 文件依赖

以下是项目中各文件之间的依赖关系:

"""
        
        for source_file, edges in dependencies.items():
            if edges:
                content += f"\n### {source_file}\n\n"
                content += "依赖:\n"
                for edge in edges:
                    content += f"- `{edge.target}`"
                    if hasattr(edge, 'imported_symbols') and edge.imported_symbols:
                        content += f" (导入: {', '.join(edge.imported_symbols[:5])})"
                    content += "\n"
        
        content += """

## 外部依赖

项目使用的第三方库和框架,请查看项目配置文件(如 `package.json`, `requirements.txt` 等)。
"""
        
        dep_path = self.output_dir / "dependencies.md"
        dep_path.write_text(content, encoding='utf-8')
        logger.info(f"生成依赖文档: {dep_path}")
        
        return str(dep_path)
    
    def generate_module_docs(self, module_name: str, module_data: Dict[str, Any]) -> str:
        """
        生成单个模块的文档
        
        Args:
            module_name: 模块名称
            module_data: 模块数据
            
        Returns:
            文档路径
        """
        modules_dir = self.output_dir / "modules"
        modules_dir.mkdir(exist_ok=True)
        
        content = f"""# {module_name} 模块

## 模块路径

`{module_data.get('path', '')}`

## 包含文件

"""
        
        for file_path in module_data.get('files', []):
            content += f"- `{file_path}`\n"
        
        content += """

## 主要功能

"""
        
        # 列出主要的类和函数
        if module_data.get('classes'):
            content += "\n### 类\n\n"
            for cls in module_data.get('classes', [])[:10]:
                content += f"- **{cls.get('name', '')}** (定义于 `{cls.get('file', '')}:{cls.get('line', '')}`)\n"
        
        if module_data.get('functions'):
            content += "\n### 函数\n\n"
            for func in module_data.get('functions', [])[:10]:
                content += f"- **{func.get('name', '')}** (定义于 `{func.get('file', '')}:{func.get('line', '')}`)\n"
        
        module_path = modules_dir / f"{module_name}.md"
        module_path.write_text(content, encoding='utf-8')
        logger.info(f"生成模块文档: {module_path}")
        
        return str(module_path)
    
    def generate_all(
        self, 
        project_info: Dict[str, Any],
        analysis_results: Dict[str, Any]
    ) -> List[str]:
        """
        生成所有文档
        
        Args:
            project_info: 项目信息
            analysis_results: 分析结果
            
        Returns:
            生成的文档路径列表
        """
        logger.info("开始生成 Wiki 文档")
        
        generated_docs = []
        
        # 生成首页
        generated_docs.append(self.generate_index(project_info))
        
        # 生成架构文档
        generated_docs.append(self.generate_architecture(project_info, analysis_results))
        
        # 生成依赖文档
        if analysis_results.get('dependencies'):
            generated_docs.append(
                self.generate_dependencies(analysis_results['dependencies'])
            )
        
        # 生成模块文档
        for module_name, module_data in analysis_results.get('modules', {}).items():
            generated_docs.append(self.generate_module_docs(module_name, module_data))
        
        logger.info(f"文档生成完成: 共 {len(generated_docs)} 个文件")
        
        return generated_docs
"""文档生成器 - 生成 Wiki Markdown 文档"""

from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

from repowiki.services.llm_service import llm_service
from repowiki.utils.helpers import setup_logger


logger = setup_logger(__name__)


class DocGenerator:
    """文档生成器类"""
    
    def __init__(self, output_dir: str = "./wiki"):
        """
        初始化文档生成器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"文档生成器初始化: {output_dir}")
    
    def generate_index(self, project_info: Dict[str, Any]) -> str:
        """
        生成首页文档
        
        Args:
            project_info: 项目信息
            
        Returns:
            文档路径
        """
        content = f"""# {project_info.get('name', '项目')} Wiki

> 自动生成于: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 项目概览

- **项目路径**: `{project_info.get('path', '')}`
- **文件总数**: {project_info.get('total_files', 0)}
- **代码行数**: {project_info.get('total_lines', 0)}
- **最后分析**: {project_info.get('last_analyzed', '')}

## 语言分布

"""
        
        for lang, lines in project_info.get('language_distribution', {}).items():
            percentage = (lines / project_info.get('total_lines', 1)) * 100
            content += f"- **{lang}**: {lines} 行 ({percentage:.1f}%)\n"
        
        content += """

## 文档导航

- [架构设计](architecture.md) - 系统架构和设计说明
- [模块说明](modules/) - 各模块的详细文档
- [依赖关系](dependencies.md) - 项目依赖分析
- [数据模型](data-models.md) - 数据结构和模型定义

## 快速开始

请参考各个模块的文档了解项目详情。
"""
        
        index_path = self.output_dir / "index.md"
        index_path.write_text(content, encoding='utf-8')
        logger.info(f"生成首页: {index_path}")
        
        return str(index_path)
    
    def generate_architecture(self, project_info: Dict[str, Any], analysis_results: Dict) -> str:
        """
        生成架构设计文档
        
        Args:
            project_info: 项目信息
            analysis_results: 分析结果
            
        Returns:
            文档路径
        """
        # 使用 LLM 生成架构说明
        arch_description = llm_service.explain_architecture({
            'name': project_info.get('name', ''),
            'total_files': project_info.get('total_files', 0),
            'total_lines': project_info.get('total_lines', 0),
            'language_distribution': project_info.get('language_distribution', {}),
            'modules': list(analysis_results.get('modules', {}).keys())
        })
        
        content = f"""# 架构设计

## 系统概述

{arch_description}

## 模块结构

"""
        
        # 添加模块列表
        for module_name in analysis_results.get('modules', {}).keys():
            content += f"- [{module_name}](modules/{module_name}.md)\n"
        
        content += """

## 依赖关系图

项目的模块依赖关系详见 [依赖关系文档](dependencies.md)。

## 技术栈

"""
        
        for lang in project_info.get('language_distribution', {}).keys():
            content += f"- {lang}\n"
        
        arch_path = self.output_dir / "architecture.md"
        arch_path.write_text(content, encoding='utf-8')
        logger.info(f"生成架构文档: {arch_path}")
        
        return str(arch_path)
    
    def generate_dependencies(self, dependencies: Dict[str, List]) -> str:
        """
        生成依赖关系文档
        
        Args:
            dependencies: 依赖关系数据
            
        Returns:
            文档路径
        """
        content = """# 依赖关系

## 文件依赖

以下是项目中各文件之间的依赖关系:

"""
        
        for source_file, edges in dependencies.items():
            if edges:
                content += f"\n### {source_file}\n\n"
                content += "依赖:\n"
                for edge in edges:
                    content += f"- `{edge.target}`"
                    if hasattr(edge, 'imported_symbols') and edge.imported_symbols:
                        content += f" (导入: {', '.join(edge.imported_symbols[:5])})"
                    content += "\n"
        
        content += """

## 外部依赖

项目使用的第三方库和框架,请查看项目配置文件(如 `package.json`, `requirements.txt` 等)。
"""
        
        dep_path = self.output_dir / "dependencies.md"
        dep_path.write_text(content, encoding='utf-8')
        logger.info(f"生成依赖文档: {dep_path}")
        
        return str(dep_path)
    
    def generate_module_docs(self, module_name: str, module_data: Dict[str, Any]) -> str:
        """
        生成单个模块的文档
        
        Args:
            module_name: 模块名称
            module_data: 模块数据
            
        Returns:
            文档路径
        """
        modules_dir = self.output_dir / "modules"
        modules_dir.mkdir(exist_ok=True)
        
        content = f"""# {module_name} 模块

## 模块路径

`{module_data.get('path', '')}`

## 包含文件

"""
        
        for file_path in module_data.get('files', []):
            content += f"- `{file_path}`\n"
        
        content += """

## 主要功能

"""
        
        # 列出主要的类和函数
        if module_data.get('classes'):
            content += "\n### 类\n\n"
            for cls in module_data.get('classes', [])[:10]:
                content += f"- **{cls.get('name', '')}** (定义于 `{cls.get('file', '')}:{cls.get('line', '')}`)\n"
        
        if module_data.get('functions'):
            content += "\n### 函数\n\n"
            for func in module_data.get('functions', [])[:10]:
                content += f"- **{func.get('name', '')}** (定义于 `{func.get('file', '')}:{func.get('line', '')}`)\n"
        
        module_path = modules_dir / f"{module_name}.md"
        module_path.write_text(content, encoding='utf-8')
        logger.info(f"生成模块文档: {module_path}")
        
        return str(module_path)
    
    def generate_all(
        self, 
        project_info: Dict[str, Any],
        analysis_results: Dict[str, Any]
    ) -> List[str]:
        """
        生成所有文档
        
        Args:
            project_info: 项目信息
            analysis_results: 分析结果
            
        Returns:
            生成的文档路径列表
        """
        logger.info("开始生成 Wiki 文档")
        
        generated_docs = []
        
        # 生成首页
        generated_docs.append(self.generate_index(project_info))
        
        # 生成架构文档
        generated_docs.append(self.generate_architecture(project_info, analysis_results))
        
        # 生成依赖文档
        if analysis_results.get('dependencies'):
            generated_docs.append(
                self.generate_dependencies(analysis_results['dependencies'])
            )
        
        # 生成模块文档
        for module_name, module_data in analysis_results.get('modules', {}).items():
            generated_docs.append(self.generate_module_docs(module_name, module_data))
        
        logger.info(f"文档生成完成: 共 {len(generated_docs)} 个文件")
        
        return generated_docs
